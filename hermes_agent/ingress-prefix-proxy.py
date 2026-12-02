#!/usr/bin/env python3
"""Translate Supervisor ingress path metadata for Hermes' native dashboard."""

from __future__ import annotations

import asyncio
import base64
import hashlib
import json
import os
import re
from pathlib import Path
from collections.abc import Iterable

from aiohttp import ClientConnectionError, ClientSession, ClientTimeout, WSMsgType, web
from multidict import CIMultiDict


UPSTREAM_HOST = "127.0.0.1"
UPSTREAM_PORT = int(os.environ.get("HERMES_DASHBOARD_PORT", "9120"))
HOP_HEADERS = {"connection", "keep-alive", "proxy-authenticate", "proxy-authorization", "te", "trailers", "transfer-encoding", "upgrade"}
PROXY_CONTROL_HEADERS = {"host", "x-ingress-path", "x-forwarded-prefix", "cookie", "forwarded", "x-forwarded-for", "x-forwarded-host", "x-forwarded-proto", "x-real-ip"}
SUPERVISOR_PEER = "172.30.32.2"
TOKEN_FILE = Path("/opt/data/webapp/session-token")
WEBSOCKET_CLIENT_IDENTITY_HEADERS = {
    "origin",
    "forwarded",
    "x-forwarded-for",
    "x-forwarded-host",
    "x-forwarded-proto",
    "x-real-ip",
}
JAVASCRIPT_CONTENT_TYPES = {"application/javascript", "application/x-javascript", "text/javascript"}
STATIC_RESOURCE_LITERAL = re.compile(
    r"(?P<quote>['\"`])(?P<path>/?(?:assets|fonts)/[^'\"`\\\s]*|/?favicon\.ico)(?P=quote)"
)
TRANSFORMED_RESPONSE_HEADERS = {"content-encoding", "content-length", "content-md5", "etag", "last-modified"}


def ingress_prefix(headers: Iterable[tuple[str, str]]) -> str | None:
    for name, value in headers:
        if name.lower() == "x-ingress-path":
            if re.fullmatch(r"/api/hassio_ingress/[A-Za-z0-9_-]+/?", value):
                return value.rstrip("/")
            return None
    return None


def upstream_headers(request: web.Request, *, websocket: bool = False) -> dict[str, str]:
    # Supervisor supplies X-Ingress-Path. Hermes understands X-Forwarded-Prefix,
    # so consume the former rather than forwarding both prefix mechanisms.
    excluded = HOP_HEADERS | PROXY_CONTROL_HEADERS
    if websocket:
        # The outer Origin and client-address headers describe the Home
        # Assistant ingress request. Hermes validates WebSocket origins against
        # its loopback bind, so they must not reach the trusted local backend.
        excluded |= WEBSOCKET_CLIENT_IDENTITY_HEADERS
    headers = {name: value for name, value in request.headers.items() if name.lower() not in excluded}
    if prefix := ingress_prefix(request.headers.items()):
        headers["X-Forwarded-Prefix"] = prefix
    return headers


def upstream_url(request: web.Request) -> str:
    suffix = request.match_info.get("path", "")
    query = f"?{request.query_string}" if request.query_string else ""
    return f"http://{UPSTREAM_HOST}:{UPSTREAM_PORT}/{suffix}{query}"


def rewrite_html(body: bytes, prefix: str | None) -> bytes:
    """Keep login-page root-relative links beneath the Supervisor ingress path."""
    if not prefix:
        return body
    text = body.decode("utf-8")

    def has_prefix(path: str) -> bool:
        return path == prefix or path.startswith(prefix + "/")

    def add_prefix(match: re.Match[str]) -> str:
        quote, path = match.groups()
        return match.group(0) if has_prefix(path) else f"{quote}{prefix}{path}"

    text = re.sub(r"([\"'])(/(?!/)[^\"']*)", add_prefix, text)

    def add_css_prefix(match: re.Match[str]) -> str:
        quote, path = match.groups()
        return match.group(0) if has_prefix(path) else f"url({quote}{prefix}{path}"

    text = re.sub(r"url\((['\"]?)(/(?!/)[^)'\"]*)", add_css_prefix, text)
    return text.encode("utf-8")


def rewrite_javascript(body: bytes, prefix: str | None) -> bytes:
    """Prefix quoted dashboard static-resource URLs, including Vite dependency maps."""
    if not prefix:
        return body
    try:
        text = body.decode("utf-8")
    except UnicodeDecodeError:
        return body

    def add_prefix(match: re.Match[str]) -> str:
        path = match.group("path")
        # Vite/Rolldown dependency maps hold bare paths and prepend their own
        # slash at runtime. Keep those values relative to avoid a
        # protocol-relative //api/... browser URL. Literal root paths, on the
        # other hand, must retain their leading slash.
        rewritten_path = f"{prefix}{path}" if path.startswith("/") else f"{prefix.lstrip('/')}/{path}"
        return f"{match.group('quote')}{rewritten_path}{match.group('quote')}"

    return STATIC_RESOURCE_LITERAL.sub(add_prefix, text).encode("utf-8")


def transformed_response_headers(headers: CIMultiDict[str]) -> CIMultiDict[str]:
    """Discard upstream metadata that describes bytes changed by this adapter."""
    transformed = headers.copy()
    for name in TRANSFORMED_RESPONSE_HEADERS:
        transformed.popall(name, None)
    transformed["Cache-Control"] = "no-store"
    return transformed


async def websocket_proxy(request: web.Request) -> web.WebSocketResponse:
    protocols = [value.strip() for value in request.headers.get("Sec-WebSocket-Protocol", "").split(",") if value.strip()]
    downstream = web.WebSocketResponse(protocols=protocols, autoping=False, autoclose=False)
    async with ClientSession() as session, session.ws_connect(
        upstream_url(request), headers=upstream_headers(request, websocket=True), protocols=protocols, autoping=False, autoclose=False
    ) as upstream:
        await downstream.prepare(request)
        async def forward(source, destination) -> None:
            async for message in source:
                if message.type is WSMsgType.TEXT:
                    await destination.send_str(message.data)
                elif message.type is WSMsgType.BINARY:
                    await destination.send_bytes(message.data)
                elif message.type is WSMsgType.PING:
                    await destination.ping(message.data)
                elif message.type is WSMsgType.PONG:
                    await destination.pong(message.data)
                else:
                    await destination.close()
                    return

        await asyncio.wait(
            [asyncio.create_task(forward(downstream, upstream)), asyncio.create_task(forward(upstream, downstream))],
            return_when=asyncio.FIRST_COMPLETED,
        )
    return downstream


def bootstrap_html(body: bytes, prefix: str, headers: CIMultiDict[str]) -> bytes:
    # Use the native launch page; only the one-use ticket crosses this adapter.
    script = """(async()=>{const p=PREFIX;const k='hermes.webapp.session.v1:'+JSON.stringify([location.origin,p]);try{if(sessionStorage.getItem(k))return;const r=await fetch(p+'/ha-bootstrap',{method:'POST',credentials:'same-origin'});if(!r.ok)return;const {ticket}=await r.json();if(!/^[A-Za-z0-9_-]{43}$/.test(ticket))return;location.replace(p+'/webapp/launch#ticket='+ticket+'&query='+encodeURIComponent(location.search));}catch{}})();""".replace("PREFIX", json.dumps(prefix))
    digest = base64.b64encode(hashlib.sha256(script.encode()).digest()).decode()
    policies = headers.getall("Content-Security-Policy", [])
    if policies:
        headers.popall("Content-Security-Policy")
        for policy in policies:
            policy = re.sub(r"(^|;\s*)script-src(?=\s)", lambda m: m.group(0) + " 'sha256-" + digest + "'", policy)
            headers.add("Content-Security-Policy", policy)
    return body + ("<script>" + script + "</script>").encode()


async def bootstrap_ticket(request: web.Request) -> web.Response:
    if request.method != "POST" or request.headers.get("Sec-Fetch-Site") != "same-origin" or not request.headers.get("Origin"):
        raise web.HTTPForbidden()
    try:
        token = TOKEN_FILE.read_text().strip()
        if not re.fullmatch(r"[A-Za-z0-9_-]{43}", token):
            raise web.HTTPServiceUnavailable()
        async with ClientSession(timeout=ClientTimeout(total=5)) as session:
            async with session.post(
                f"http://{UPSTREAM_HOST}:{UPSTREAM_PORT}/api/webapp/window-ticket",
                headers={"X-Hermes-Session-Token": token}, allow_redirects=False,
            ) as upstream:
                if upstream.status != 200:
                    raise web.HTTPServiceUnavailable()
                ticket = (await upstream.json()).get("ticket", "")
                if not re.fullmatch(r"[A-Za-z0-9_-]{43}", ticket):
                    raise web.HTTPServiceUnavailable()
                return web.json_response({"ticket": ticket}, headers={"Cache-Control": "no-store"})
    except (OSError, ValueError, asyncio.TimeoutError):
        raise web.HTTPServiceUnavailable() from None


async def proxy(request: web.Request) -> web.StreamResponse:
    try:
        return await proxy_request(request)
    except (ClientConnectionError, asyncio.TimeoutError):
        raise web.HTTPServiceUnavailable(headers={"Retry-After": "3"}) from None


async def proxy_request(request: web.Request) -> web.StreamResponse:
    peer = request.transport.get_extra_info("peername") if request.transport else None
    if not peer or peer[0] != SUPERVISOR_PEER or not ingress_prefix(request.headers.items()):
        raise web.HTTPForbidden()
    if request.headers.get("Sec-Fetch-Site") in {"cross-site", "same-site"}:
        raise web.HTTPForbidden()
    if request.path == "/ha-bootstrap":
        return await bootstrap_ticket(request)
    if request.headers.get("Upgrade", "").lower() == "websocket":
        site = request.headers.get("Sec-Fetch-Site")
        protocols = {
            value.strip()
            for value in request.headers.get("Sec-WebSocket-Protocol", "").split(",")
        }
        # Supervisor's WebSocket relay can omit fetch-site metadata. Only
        # allow that omission for native gateway socket-ticket authentication.
        # A presented ticket is not proof of authorization: Hermes must
        # validate and redeem it before any RPC can be served.
        native_ticket = (
            request.path == "/api/ws"
            and request.query.get("native_dial") == "browser"
            and "hermes-gateway-v1" in protocols
            and any(
                value.startswith("hermes-gateway-ticket.")
                and len(value) > len("hermes-gateway-ticket.")
                for value in protocols
            )
        )
        if site != "same-origin" and not (site is None and native_ticket):
            raise web.HTTPForbidden()
        return await websocket_proxy(request)
    headers = upstream_headers(request)
    if request.path == "/webapp/window-session":
        if request.method != "POST" or request.headers.get("Sec-Fetch-Site") != "same-origin" or not request.headers.get("Origin"):
            raise web.HTTPForbidden()
        headers["Origin"] = f"http://{UPSTREAM_HOST}:{UPSTREAM_PORT}"
    # The response may be rewritten below, so do not accept an encoded body.
    headers["Accept-Encoding"] = "identity"
    async with ClientSession() as session, session.request(
        request.method, upstream_url(request), headers=headers, data=request.content.iter_any(), allow_redirects=False
    ) as upstream:
        headers = CIMultiDict((name, value) for name, value in upstream.headers.items() if name.lower() not in HOP_HEADERS)
        if upstream.content_type == "text/html":
            policies = headers.getall("Content-Security-Policy", [])
            if policies:
                headers.popall("Content-Security-Policy")
                for policy in policies:
                    headers.add("Content-Security-Policy", policy.replace("frame-ancestors 'none'", "frame-ancestors 'self'"))
            original_body = await upstream.read()
            body = rewrite_html(original_body, ingress_prefix(request.headers.items()))
            if request.path == "/" and upstream.status == 200:
                body = bootstrap_html(body, ingress_prefix(request.headers.items()), headers)
            if body != original_body:
                headers = transformed_response_headers(headers)
            return web.Response(status=upstream.status, headers=headers, body=body)
        if upstream.content_type in JAVASCRIPT_CONTENT_TYPES:
            original_body = await upstream.read()
            body = rewrite_javascript(original_body, ingress_prefix(request.headers.items()))
            if body != original_body:
                headers = transformed_response_headers(headers)
            return web.Response(status=upstream.status, headers=headers, body=body)
        response = web.StreamResponse(status=upstream.status, headers=headers)
        await response.prepare(request)
        async for chunk in upstream.content.iter_any():
            await response.write(chunk)
        await response.write_eof()
        return response


def create_app() -> web.Application:
    application = web.Application()
    application.router.add_route("*", "/{path:.*}", proxy)
    return application


app = create_app()

if __name__ == "__main__":
    web.run_app(app, host="0.0.0.0", port=9119, print=None, access_log=None)
