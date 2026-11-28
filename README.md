# yt-tts-pipeline

The repository currently contains a YouTube OAuth refresh-token helper, **not**
the Edge-TTS / ffmpeg / Docker / automatic upload pipeline described in its
GitHub summary. Those components are not implemented here yet.

## Get a refresh token locally

Run this helper on a trusted desktop with Python 3.10+ and a browser, not inside
GitHub Actions or a remote container. The browser must reach the helper's
localhost callback on the same machine.

1. In [Google Cloud Console](https://console.cloud.google.com/), enable YouTube
   Data API v3, configure the OAuth consent screen, and create an OAuth client
   of type **Desktop app**. If the app is in testing, add your Google account
   as a test user. A Web application client is not interchangeable.
2. Install dependencies in an isolated environment:

   ```sh
   python -m venv .venv
   . .venv/bin/activate
   python -m pip install -r requirements.txt
   ```

   On Windows, activate with `.venv\Scripts\Activate.ps1` in PowerShell.
3. Set `CLIENT_ID` and `CLIENT_SECRET` in your local environment. Do not edit
   Python source to add credentials. For example, in Bash (secret input is hidden):

   ```bash
   read -r -p 'Desktop client ID: ' CLIENT_ID
   read -r -s -p 'Desktop client secret: ' CLIENT_SECRET; echo
   export CLIENT_ID CLIENT_SECRET
   python scripts/get_refresh_token.py
   unset CLIENT_ID CLIENT_SECRET
   ```

   In PowerShell, set `$env:CLIENT_ID` and `$env:CLIENT_SECRET` using your
   local secret-management workflow, then run the same Python command.
4. Approve the Google consent prompt. The helper requests offline access and
   explicit consent using a random localhost port. Existing YouTube scopes
   are preserved for compatibility; reducing scopes needs an uploader audit.
5. The helper saves `client_id`, `client_secret`, and `refresh_token` to
   `yt_creds.json` in your current directory. It never prints these values or
   the access token. On POSIX the file is created with owner-only permissions
   (0600); on Windows, protect it with your user-account ACLs. Store the values
   in your secret manager or GitHub Actions secrets if you need them there.
   Existing files are not overwritten: move an old file securely before retrying.

`yt_creds.json` is ignored by git, including in nested folders. That does not
protect copies with other names, files outside this repository, or files already
tracked. Never attach credentials to issues. Revoke any credential that leaks.
If Google returns no refresh token, revoke the app's grant in your Google
account and retry. External apps in Testing may receive refresh tokens that
expire after seven days; see [Google's token expiration guidance](https://developers.google.com/identity/protocols/oauth2#expiration).

## Feedback

[Report a bug](https://github.com/slavikpadolka-commits/yt-tts-pipeline/issues/new?template=bug_report.md)
or [request a feature](https://github.com/slavikpadolka-commits/yt-tts-pipeline/issues/new?template=feature_request.md).
Include impact, frequency and workarounds so fixes can be ranked by user impact
versus effort. Remove secrets and private content before submitting.
Templates become available on GitHub after this change reaches the default branch.

## Offline checks

```sh
python -m unittest discover -s tests -v
python -m pip install ruff==0.14.7
python -m ruff check scripts tests
```

The tests mock Google and never open a browser. A real consent flow requires
your own Desktop OAuth client and Google account; it is not exercised by tests.
