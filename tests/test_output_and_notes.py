import io
import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skill/signoz-query/scripts"))

from signoz_cli.catalog import Catalog  # noqa: E402
from signoz_cli.commands import query  # noqa: E402
from signoz_cli.config import ConfigStore  # noqa: E402
from signoz_cli.errors import CliError  # noqa: E402
from signoz_cli.output import emit  # noqa: E402


class FakeClient:
    def request(self, method, path, **kwargs):
        return {"status": "success", "data": {"data": {"results": [{"rows": [{"data": {"body": "x"}}]}]}}}


class TtyBuffer(io.StringIO):
    def isatty(self):
        return True


class OutputTest(unittest.TestCase):
    def test_compact_when_not_tty(self):
        buffer = io.StringIO()
        with redirect_stdout(buffer):
            emit({"data": [1, 2], "meta": {}})
        self.assertEqual(buffer.getvalue(), '{"data":[1,2],"meta":{}}\n')

    def test_indented_on_tty(self):
        buffer = TtyBuffer()
        with redirect_stdout(buffer):
            emit({"data": [1]})
        self.assertIn('\n  "data"', buffer.getvalue())

    def test_output_file_stays_indented(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "out.json"
            with redirect_stdout(io.StringIO()):
                emit({"data": [1], "meta": {}}, str(target))
            self.assertIn('\n  "data"', target.read_text(encoding="utf-8"))


class SearchScopeNoteTest(unittest.TestCase):
    def run_search(self, supplied):
        catalog = Catalog()
        args = catalog.normalize(catalog.describe("logs.search"), supplied)
        return query.execute("logs.search", args, FakeClient(), "work")["notes"]

    def test_no_note_for_default_scope(self):
        self.assertFalse(any("searchScope" in note for note in self.run_search({})))

    def test_note_for_explicit_scope_without_text(self):
        self.assertTrue(any("searchScope" in note for note in self.run_search({"searchScope": "all"})))


class EmptyResultTest(unittest.TestCase):
    def run_search(self, rows):
        client = mock.Mock()
        client.request.return_value = {"status": "success", "data": {"data": {"results": [{"rows": rows}]}}}
        catalog = Catalog()
        args = catalog.normalize(catalog.describe("logs.search"), {})
        return query.execute("logs.search", args, client, "work")

    def test_null_rows_means_no_match(self):
        output = self.run_search(None)
        self.assertEqual(output["data"], [])
        self.assertEqual(output["meta"]["returned"], 0)

    def test_malformed_rows_still_fail(self):
        with self.assertRaises(CliError):
            self.run_search({})


class SymlinkConfigTest(unittest.TestCase):
    def test_update_keeps_symlink(self):
        with tempfile.TemporaryDirectory() as tmp:
            real = Path(tmp) / "real.json"
            real.write_text(json.dumps({"schemaVersion": 1, "environments": {}}), encoding="utf-8")
            link = Path(tmp) / "skill/config/config.json"
            link.parent.mkdir(parents=True)
            link.symlink_to(real)
            with mock.patch.dict(os.environ, {}, clear=True):
                ConfigStore(Path(tmp) / "skill").update("work", {"url": "https://signoz.test", "apiKey": "k"})
            self.assertTrue(link.is_symlink())
            self.assertIn("work", json.loads(real.read_text(encoding="utf-8"))["environments"])


if __name__ == "__main__":
    unittest.main()
