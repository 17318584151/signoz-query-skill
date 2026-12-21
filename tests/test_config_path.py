import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skill/signoz-query/scripts"))

from signoz_cli.config import ConfigStore  # noqa: E402


class ConfigPathTest(unittest.TestCase):
    def test_default_path_in_skill_root(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            self.assertEqual(ConfigStore(Path("/skill")).path, Path("/skill/config/config.json"))

    def test_env_override(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "nested/signoz.json"
            with mock.patch.dict(os.environ, {"SIGNOZ_QUERY_CONFIG": str(target)}):
                store = ConfigStore(Path("/skill"))
                self.assertEqual(store.path, target)
                store.update("work", {"url": "https://signoz.test", "apiKey": "k"})
                self.assertEqual(store.select("work")[1]["url"], "https://signoz.test")
            self.assertTrue(target.exists())


if __name__ == "__main__":
    unittest.main()
