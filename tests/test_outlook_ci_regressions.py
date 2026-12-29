"""Regression tests for Outlook test harness cleanup and OL-05.02 subprocess error handling."""

from __future__ import annotations

import gc
import os
import subprocess
import sys
import tempfile
import unittest
import warnings
from pathlib import Path

from tests.fakes import outlook as fk
from tests.fixtures.outlook_cli_harness import outlook_backend

_SRC_ROOT = Path(__file__).resolve().parents[1] / "src"

_OL_05_02_ACCEPTED_OUTPUTS = frozenset(
    {
        "connected",
        "E_DEPENDENCY_MISSING",
        "E_CLIENT_UNSUPPORTED",
        "E_CLIENT_NOT_RUNNING",
        "E_PERMISSION",
        "E_CLIENT_BUSY",
        "dependency_missing",
        "client_unsupported",
        "client_not_running",
        "permission",
        "client_busy",
    }
)


class OutlookHarnessCleanupTests(unittest.TestCase):
    """Ensure outlook_backend temporary homes are cleaned deterministically without warnings."""

    def test_outlook_backend_close_cleans_temporary_home_without_resource_warning(self) -> None:
        fake = fk.FakeOutlook.store_matrix()
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always", ResourceWarning)
            backend = outlook_backend(fake)
            temp_dir = Path(backend._test_tempdir.name)
            self.assertTrue(temp_dir.is_dir())
            backend.close()
            self.assertFalse(temp_dir.exists())
            backend.close()
            del backend
            gc.collect()
        resource_warnings = [w for w in caught if issubclass(w.category, ResourceWarning)]
        self.assertEqual(resource_warnings, [])

    def test_outlook_backend_gc_without_close_cleans_temporary_home_without_resource_warning(self) -> None:
        fake = fk.FakeOutlook.store_matrix()
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always", ResourceWarning)
            backend = outlook_backend(fake)
            temp_dir = Path(backend._test_tempdir.name)
            self.assertTrue(temp_dir.is_dir())
            del backend
            gc.collect()
        self.assertFalse(temp_dir.exists())
        resource_warnings = [w for w in caught if issubclass(w.category, ResourceWarning)]
        self.assertEqual(resource_warnings, [])


class OutlookProbePluginErrorTests(unittest.TestCase):
    """Cross-platform regression coverage for the OL-05.02 subprocess probe."""

    def test_ol_05_02_subprocess_probe_handles_plugin_error_and_keeps_cache_inside_gen_py(self) -> None:
        """OL-05.02: subprocess probe catches PluginError reasons and writes nothing outside gen_py."""
        script = (
            "import sys\n"
            "from pathlib import Path\n"
            "from mailquery.errors import MailqueryError\n"
            "from mailquery.plugins import PluginContext, PluginError\n"
            "from mailquery_plugins.outlook import OutlookBackend\n"
            "home = Path(sys.argv[1])\n"
            "context = PluginContext(home=home, tmp_dir=home / 'tmp', driver='outlook')\n"
            "backend = OutlookBackend(context, tmp_root=home / 'tmp')\n"
            "try:\n"
            "    print('connected' if backend.describe().get('version') else 'no-version')\n"
            "except MailqueryError as exc:\n"
            "    print(exc.code)\n"
            "except PluginError as exc:\n"
            "    print(getattr(exc.reason, 'value', exc.reason))\n"
            "finally:\n"
            "    backend.close()\n"
        )
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            user, temp = root / "user", root / "temp"
            user.mkdir()
            temp.mkdir()
            home = user / ".mailquery"
            env = dict(os.environ)
            env.update(
                HOME=str(user),
                USERPROFILE=str(user),
                TEMP=str(temp),
                TMP=str(temp),
                PYTHONPATH=str(_SRC_ROOT),
                PYTHONDONTWRITEBYTECODE="1",
            )
            result = subprocess.run(
                [sys.executable, "-B", "-c", script, str(home)],
                capture_output=True,
                env=env,
                cwd=str(root),
                timeout=120,
                encoding="utf-8",
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn(result.stdout.strip(), _OL_05_02_ACCEPTED_OUTPUTS, result.stderr)
            gen_path = home / "tmp" / "gen_py"
            outside = [
                str(path)
                for path in root.rglob("*")
                if path.is_file() and not path.is_relative_to(gen_path)
            ]
            self.assertEqual(outside, [])


if __name__ == "__main__":
    unittest.main()
