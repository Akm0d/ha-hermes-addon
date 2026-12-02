from pathlib import Path
import unittest
import yaml

ROOT = Path(__file__).parents[1]

class WebappMigrationTest(unittest.TestCase):
    def test_native_initialization(self):
        hook = (ROOT / "hermes_agent/04-webapp-migration").read_text()
        for setting in ("webapp.enabled true", "webapp.host 127.0.0.1", "webapp.port 9120"):
            self.assertIn(setting, hook)
        self.assertIn("hermes config set", hook)
        self.assertNotIn("deployment-token", hook)

    def test_manifest_and_image_contract(self):
        manifest = yaml.safe_load((ROOT / "hermes_agent/config.yaml").read_text())
        self.assertEqual(manifest["environment"]["HERMES_DASHBOARD"], "0")
        self.assertEqual(manifest["ingress_port"], 9119)
        self.assertNotIn("HERMES_DASHBOARD_SESSION_TOKEN", manifest["environment"])
        self.assertEqual(manifest["environment"]["HERMES_DASHBOARD_PORT"], "9120")
        dockerfile = (ROOT / "hermes_agent/Dockerfile").read_text()
        self.assertIn("/etc/cont-init.d/04-webapp-migration", dockerfile)
        self.assertIn("RUN test -s /opt/hermes/apps/desktop/dist-webapp/index.html", dockerfile)
