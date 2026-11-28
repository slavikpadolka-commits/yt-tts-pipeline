"""Offline regression coverage; never opens a browser or contacts Google."""

import contextlib
import io
import json
import os
from pathlib import Path
import stat
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from scripts import get_refresh_token as helper


class RefreshTokenTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.output = Path(self.temporary.name) / "yt_creds.json"
        self.environment = patch.dict(
            os.environ,
            {
                "CLIENT_ID": "test-client.apps.googleusercontent.com",
                "CLIENT_SECRET": "test-client-secret",
            },
            clear=True,
        )
        self.environment.start()
        self.addCleanup(self.environment.stop)
        self.factory = patch.object(helper.InstalledAppFlow, "from_client_config")
        self.flow = self.factory.start()
        self.addCleanup(self.factory.stop)
        self.flow.return_value.run_local_server.return_value = SimpleNamespace(
            refresh_token="test-refresh-token", token="test-access-token"
        )

    def test_uses_supported_local_server_and_saves_expected_fields(self):
        helper.get_refresh_token(self.output)
        self.flow.return_value.run_local_server.assert_called_once_with(
            host="localhost", port=0, access_type="offline", prompt="consent"
        )
        config = self.flow.call_args.args[0]["installed"]
        self.assertEqual(config["client_id"], os.environ["CLIENT_ID"])
        self.assertEqual(config["client_secret"], os.environ["CLIENT_SECRET"])
        self.assertEqual(
            self.flow.call_args.kwargs["scopes"],
            [
                "https://www.googleapis.com/auth/youtube.upload",
                "https://www.googleapis.com/auth/youtube",
            ],
        )
        self.assertEqual(
            json.loads(self.output.read_text()),
            {
                "client_id": "test-client.apps.googleusercontent.com",
                "client_secret": "test-client-secret",
                "refresh_token": "test-refresh-token",
            },
        )

    def test_missing_or_placeholder_environment_fails_before_oauth(self):
        for name in ("CLIENT_ID", "CLIENT_SECRET"):
            for value in ("", "  ", "<YOUR_VALUE>"):
                with self.subTest(name=name, value=value):
                    with patch.dict(os.environ, {name: value}):
                        with self.assertRaisesRegex(helper.SetupError, "Set CLIENT_ID"):
                            helper.get_refresh_token(self.output)
        self.flow.assert_not_called()
        self.assertFalse(self.output.exists())

    def test_existing_credentials_are_not_overwritten(self):
        self.output.write_text("existing credentials")
        with self.assertRaisesRegex(helper.SetupError, "already exists"):
            helper.get_refresh_token(self.output)
        self.flow.assert_not_called()
        self.assertEqual(self.output.read_text(), "existing credentials")

    def test_missing_refresh_token_does_not_save_credentials(self):
        self.flow.return_value.run_local_server.return_value.refresh_token = None
        with self.assertRaisesRegex(helper.SetupError, "no refresh token"):
            helper.get_refresh_token(self.output)
        self.assertFalse(self.output.exists())

    @unittest.skipUnless(os.name == "posix", "POSIX file permissions")
    def test_credentials_file_is_owner_only(self):
        helper.get_refresh_token(self.output)
        self.assertEqual(stat.S_IMODE(self.output.stat().st_mode), 0o600)

    def test_credentials_are_not_printed(self):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            helper.get_refresh_token(self.output)
        self.assertIn("Saved yt_creds.json", output.getvalue())
        for value in ("test-client-secret", "test-refresh-token", "test-access-token"):
            self.assertNotIn(value, output.getvalue())

    def test_file_created_during_consent_is_not_overwritten(self):
        def consent(**kwargs):
            self.output.write_text("created during consent")
            return SimpleNamespace(refresh_token="test-refresh-token")

        self.flow.return_value.run_local_server.side_effect = consent
        with self.assertRaises(FileExistsError):
            helper.get_refresh_token(self.output)
        self.assertEqual(self.output.read_text(), "created during consent")

    @unittest.skipUnless(os.name == "posix", "POSIX symlinks")
    def test_dangling_symlink_is_not_followed(self):
        target = self.output.with_name("must-not-create.json")
        self.output.symlink_to(target)
        with self.assertRaises(FileExistsError):
            helper.get_refresh_token(self.output)
        self.assertFalse(target.exists())

    def test_main_reports_setup_error_and_exits_nonzero(self):
        with patch.dict(os.environ, {"CLIENT_ID": ""}):
            with contextlib.redirect_stderr(io.StringIO()) as errors:
                self.assertEqual(helper.main(), 1)
        self.assertIn("Set CLIENT_ID and CLIENT_SECRET", errors.getvalue())

    def test_main_reports_storage_error_without_exposing_details(self):
        with patch.object(
            helper, "get_refresh_token", side_effect=OSError("private data")
        ):
            with contextlib.redirect_stderr(io.StringIO()) as errors:
                self.assertEqual(helper.main(), 1)
        self.assertIn("Check output permissions", errors.getvalue())
        self.assertNotIn("private data", errors.getvalue())

    def test_main_success_returns_zero(self):
        with patch.object(helper, "get_refresh_token") as get_token:
            self.assertEqual(helper.main(), 0)
        get_token.assert_called_once_with()


if __name__ == "__main__":
    unittest.main()
