"""Configure the private gateway webapp before the add-on starts."""
import os
from pathlib import Path
import tempfile

import yaml


def migrate(path: Path) -> bool:
    original = path.read_text(encoding="utf-8")
    config = yaml.safe_load(original)
    if not isinstance(config, dict):
        raise ValueError("Expected Hermes configuration mapping")
    webapp = config.setdefault("webapp", {})
    if not isinstance(webapp, dict):
        raise ValueError("Expected webapp configuration mapping")
    desired = {"enabled": True, "host": "127.0.0.1", "port": 9120}
    if all(webapp.get(key) == value for key, value in desired.items()):
        return False
    webapp.update(desired)
    mode = path.stat().st_mode & 0o777
    with tempfile.NamedTemporaryFile("w", dir=path.parent, delete=False, encoding="utf-8") as stream:
        temporary = Path(stream.name)
        try:
            os.fchmod(stream.fileno(), mode)
            yaml.safe_dump(config, stream, sort_keys=False)
            stream.flush()
            os.fsync(stream.fileno())
            temporary.replace(path)
        finally:
            temporary.unlink(missing_ok=True)
    return True


if __name__ == "__main__":
    migrate(Path("/opt/data/config.yaml"))
