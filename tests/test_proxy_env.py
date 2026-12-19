"""NO_PROXY 方括号 IPv6 规范化的单元测试（标准库 unittest，无额外依赖）。"""

import os
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skill/signoz-query/scripts"))

from signoz_cli.proxy_env import normalize_no_proxy, normalized_proxy_env


class NormalizeNoProxyTest(unittest.TestCase):
    def test_bracketed_ipv6_becomes_all_scheme(self):
        self.assertEqual(normalize_no_proxy("[::1]"), "all://[::1]")

    def test_bracketed_ipv6_with_port_keeps_port(self):
        self.assertEqual(normalize_no_proxy("[::1]:8080"), "all://[::1]:8080")

    def test_mixed_entries_only_bracketed_ipv6_changes(self):
        value = "localhost,127.0.0.1,::1,[::1],*.corp.example.com,[fd8b::1]:443"
        self.assertEqual(
            normalize_no_proxy(value),
            "localhost,127.0.0.1,::1,all://[::1],*.corp.example.com,all://[fd8b::1]:443",
        )

    def test_non_ipv6_brackets_unchanged(self):
        self.assertEqual(normalize_no_proxy("[foo]"), "[foo]")

    def test_plain_value_unchanged(self):
        value = "localhost,127.0.0.1,*.internal"
        self.assertEqual(normalize_no_proxy(value), value)


class NormalizedProxyEnvTest(unittest.TestCase):
    def test_env_restored_after_exit(self):
        env = {"NO_PROXY": "[::1]", "no_proxy": "localhost,[::1]:8080"}
        with mock.patch.dict(os.environ, env, clear=False):
            with normalized_proxy_env():
                self.assertEqual(os.environ["NO_PROXY"], "all://[::1]")
                self.assertEqual(os.environ["no_proxy"], "localhost,all://[::1]:8080")
            self.assertEqual(os.environ["NO_PROXY"], "[::1]")
            self.assertEqual(os.environ["no_proxy"], "localhost,[::1]:8080")

    def test_httpx_client_accepts_bracketed_ipv6_no_proxy(self):
        import httpx

        env = {"NO_PROXY": "localhost,[::1]", "no_proxy": "localhost,[::1]"}
        with mock.patch.dict(os.environ, env, clear=False):
            with normalized_proxy_env():
                client = httpx.Client()
            client.close()


if __name__ == "__main__":
    unittest.main()
