import importlib.util
from pathlib import Path
import tempfile
import unittest

import yaml

ROOT = Path(__file__).parents[1]
SPEC = importlib.util.spec_from_file_location("migration", ROOT / "hermes_agent/webapp_migration.py")
migration = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(migration)


class WebappMigrationTest(unittest.TestCase):
    def test_migration_preserves_settings_and_is_idempotent(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "config.yaml"
            path.write_text("model: example\nwebapp:\n  public_url: ''\n")
            path.chmod(0o640)
            self.assertTrue(migration.migrate(path))
            config = yaml.safe_load(path.read_text())
            self.assertEqual(config["model"], "example")
            self.assertEqual(config["webapp"], {"public_url": "", "enabled": True, "host": "127.0.0.1", "port": 9120})
            self.assertEqual(path.stat().st_mode & 0o777, 0o640)
            before = path.read_bytes()
            self.assertFalse(migration.migrate(path))
            self.assertEqual(path.read_bytes(), before)

    def test_manifest_and_image_contract(self):
        manifest = yaml.safe_load((ROOT / "hermes_agent/config.yaml").read_text())
        self.assertEqual(manifest["environment"]["HERMES_DASHBOARD"], "0")
        self.assertEqual(manifest["ingress_port"], 9119)
        self.assertEqual(manifest["environment"]["HERMES_DASHBOARD_PORT"], "9120")
        dockerfile = (ROOT / "hermes_agent/Dockerfile").read_text()
        self.assertIn("/etc/cont-init.d/04-webapp-migration", dockerfile)
        self.assertIn("RUN test -s /opt/hermes/apps/desktop/dist-webapp/index.html", dockerfile)
