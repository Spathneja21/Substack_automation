"""
Run this ONCE on your local machine to get your Gmail refresh token.
You only need to do this once — the token is then stored as a GitHub Secret.

Usage:
  1. pip install google-auth-oauthlib
  2. python get_gmail_token.py
  3. A browser window opens — sign in and allow access
  4. Copy the printed refresh_token into your GitHub Secrets

"""

import sys

# Ensure UTF-8 output encoding for Windows command prompts
if sys.platform.startswith("win"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, IOError):
        pass

from google_auth_oauthlib.flow import InstalledAppFlow
import json

SCOPES = ["https://www.googleapis.com/auth/gmail.send"]

import os

# Load .env file if it exists
if os.path.exists(".env"):
    with open(".env", "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                key, val = line.split("=", 1)
                os.environ[key.strip()] = val.strip()

client_id_env = os.environ.get("GMAIL_CLIENT_ID", "")
client_secret_env = os.environ.get("GMAIL_CLIENT_SECRET", "")

if client_id_env and client_secret_env:
    print("Using Gmail credentials from environment/.env file...")
    CLIENT_ID = client_id_env
    CLIENT_SECRET = client_secret_env
else:
    # Paste your client_id and client_secret from Google Cloud Console here
    CLIENT_ID     = input("Paste your Gmail OAuth Client ID: ").strip()
    CLIENT_SECRET = input("Paste your Gmail OAuth Client Secret: ").strip()

client_config = {
    "installed": {
        "client_id": CLIENT_ID,
        "client_secret": CLIENT_SECRET,
        "auth_uri": "https://accounts.google.com/o/oauth2/auth",
        "token_uri": "https://oauth2.googleapis.com/token",
        "redirect_uris": ["urn:ietf:wg:oauth:2.0:oob", "http://localhost"]
    }
}

flow = InstalledAppFlow.from_client_config(client_config, SCOPES)
creds = flow.run_local_server(port=0)

print("\n" + "="*60)
print("✓ Success! Add these to your GitHub Secrets:")
print("="*60)
print(f"\nGMAIL_CLIENT_ID:     {CLIENT_ID}")
print(f"GMAIL_CLIENT_SECRET: {CLIENT_SECRET}")
print(f"GMAIL_REFRESH_TOKEN: {creds.refresh_token}")
print("\n" + "="*60)
