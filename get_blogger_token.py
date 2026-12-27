"""One-time helper to generate your BLOGGER_REFRESH_TOKEN for GitHub Secrets."""

from google_auth_oauthlib.flow import InstalledAppFlow

SCOPES = ["https://www.googleapis.com/auth/blogger"]


def main():
    client_id = input("Enter Google OAuth Client ID: ").strip()
    client_secret = input("Enter Google OAuth Client Secret: ").strip()

    client_config = {
        "installed": {
            "client_id": client_id,
            "client_secret": client_secret,
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
            "token_uri": "https://oauth2.googleapis.com/token",
            "redirect_uris": ["http://localhost"],
        }
    }

    flow = InstalledAppFlow.from_client_config(client_config, SCOPES)
    creds = flow.run_local_server(port=0, access_type="offline", prompt="consent")
    print("\n==========================================")
    print("BLOGGER_REFRESH_TOKEN (Copy to GitHub Secrets):")
    print(creds.refresh_token)
    print("==========================================\n")


if __name__ == "__main__":
    main()
