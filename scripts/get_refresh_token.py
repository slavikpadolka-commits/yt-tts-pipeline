# get_refresh_token.py
# Usage: pip install google-auth-oauthlib
# Fill CLIENT_ID and CLIENT_SECRET and run: python scripts/get_refresh_token.py

import json
from google_auth_oauthlib.flow import InstalledAppFlow

# Замените на ваш client_id/client_secret
CLIENT_ID = "<YOUR_CLIENT_ID>"
CLIENT_SECRET = "<YOUR_CLIENT_SECRET>"

def get_refresh_token():
    client_config = {
        "installed": {
            "client_id": CLIENT_ID,
            "client_secret": CLIENT_SECRET,
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
            "token_uri": "https://oauth2.googleapis.com/token"
        }
    }
    scopes = [
        "https://www.googleapis.com/auth/youtube.upload",
        "https://www.googleapis.com/auth/youtube"
    ]
    flow = InstalledAppFlow.from_client_config(client_config, scopes=scopes)
    creds = flow.run_console()
    print("\n--- SAVE THESE VALUES as GitHub Secrets ---")
    print("REFRESH_TOKEN=", creds.refresh_token)
    print("ACCESS_TOKEN=", creds.token)
    print("CLIENT_ID=", CLIENT_ID)
    print("CLIENT_SECRET=", CLIENT_SECRET)
    # Save to file
    with open("yt_creds.json", "w") as f:
        json.dump({
            "client_id": CLIENT_ID,
            "client_secret": CLIENT_SECRET,
            "refresh_token": creds.refresh_token
        }, f)
    print("Saved yt_creds.json")

if __name__ == "__main__":
    if CLIENT_ID.startswith("<") or CLIENT_SECRET.startswith("<"):
        print("Please edit this file and set CLIENT_ID and CLIENT_SECRET before running.")
    else:
        get_refresh_token()
