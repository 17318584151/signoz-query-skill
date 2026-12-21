import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skill/signoz-query/scripts"))

from signoz_cli.config import ConfigStore  # noqa: E402
from signoz_cli.errors import CliError  # noqa: E402

ENTRY = {"url": "https://signoz.test", "apiKey": "k"}


class SettingsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "config.json"
        self.env = mock.patch.dict(os.environ, {"SIGNOZ_QUERY_CONFIG": str(self.path)})
        self.env.start()

    def tearDown(self):
        self.env.stop()
        self.tmp.cleanup()

    def write(self, **extra):
        self.path.write_text(json.dumps({"schemaVersion": 1, "environments": {
            "work": ENTRY, "test": {**ENTRY, "url": "https://test.example"}}, **extra}), encoding="utf-8")

    def test_multiple_environments_require_choice_without_default(self):
        self.write()
        with self.assertRaises(CliError) as caught:
            ConfigStore().select()
        self.assertEqual(caught.exception.code, "ENVIRONMENT_REQUIRED")

    def test_default_environment_and_aliases(self):
        self.write(defaultEnvironment="work", aliases={"dev": "test"})
        self.assertEqual(ConfigStore().select()[0], "work")
        name, entry = ConfigStore().select("dev")
        self.assertEqual((name, entry["url"]), ("test", "https://test.example"))

    def test_timeout_passed_to_entry(self):
        self.write(timeoutSeconds=200)
        self.assertEqual(ConfigStore().select("work")[1]["timeoutSeconds"], 200)
        self.write()
        self.assertNotIn("timeoutSeconds", ConfigStore().select("work")[1])

    def test_invalid_settings(self):
        for extra in ({"timeoutSeconds": 0}, {"aliases": ["dev"]}, {"defaultEnvironment": 1}):
            self.write(**extra)
            with self.assertRaises(CliError) as caught:
                ConfigStore().settings()
            self.assertEqual(caught.exception.code, "CONFIG_INVALID")

    def test_local_notes(self):
        self.write()
        self.assertEqual(ConfigStore().local_notes(), "")
        self.path.with_name("notes.md").write_text("先带服务过滤\n", encoding="utf-8")
        self.assertEqual(ConfigStore().local_notes(), "先带服务过滤")


if __name__ == "__main__":
    unittest.main()
