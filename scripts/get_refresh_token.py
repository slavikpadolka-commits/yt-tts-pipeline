"""Obtain YouTube credentials locally; see README.md for setup instructions."""

import json
import os
from pathlib import Path
import sys

from google_auth_oauthlib.flow import InstalledAppFlow


class SetupError(Exception):
    """An actionable configuration or credential-storage problem."""


def get_refresh_token(output_path=Path("yt_creds.json")):
    client_id = os.environ.get("CLIENT_ID", "").strip()
    client_secret = os.environ.get("CLIENT_SECRET", "").strip()
    if (
        not client_id
        or not client_secret
        or any(value.startswith("<") for value in (client_id, client_secret))
    ):
        raise SetupError(
            "Set CLIENT_ID and CLIENT_SECRET for a Google Desktop OAuth client."
        )

    output_path = Path(output_path)
    if output_path.exists():
        raise SetupError(
            "yt_creds.json already exists; move it to a safe place before retrying."
        )

    client_config = {
        "installed": {
            "client_id": client_id,
            "client_secret": client_secret,
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
            "token_uri": "https://oauth2.googleapis.com/token",
        }
    }
    # Keep the existing scopes for compatibility with the intended uploader.
    scopes = [
        "https://www.googleapis.com/auth/youtube.upload",
        "https://www.googleapis.com/auth/youtube",
    ]
    flow = InstalledAppFlow.from_client_config(client_config, scopes=scopes)
    creds = flow.run_local_server(
        host="localhost", port=0, access_type="offline", prompt="consent"
    )
    if not creds.refresh_token:
        raise SetupError(
            "Google returned no refresh token; revoke the app grant and retry consent."
        )

    # Never truncate an existing file or follow a pre-existing symlink.
    descriptor = os.open(output_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(descriptor, "w") as credentials_file:
        json.dump(
            {
                "client_id": client_id,
                "client_secret": client_secret,
                "refresh_token": creds.refresh_token,
            },
            credentials_file,
        )
    print(
        "Saved yt_creds.json. Store its values in your secret manager; never commit or share it."
    )


def main():
    try:
        get_refresh_token()
    except SetupError as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    except OSError:
        print(
            "Error: could not save credentials. Check output permissions and existing files.",
            file=sys.stderr,
        )
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
