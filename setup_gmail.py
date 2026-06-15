"""
Gmail Setup Verifier
=====================
Run this script ONCE after placing your gmail_credentials.json file.
It will:
  1. Open your browser for Google OAuth consent
  2. Save the access token to token.json
  3. Print a confirmation that Gmail access is working

Run:
    python setup_gmail.py
"""

from pathlib import Path
import sys

CREDS_FILE = Path(__file__).parent / "gmail_credentials.json"
TOKEN_FILE = Path(__file__).parent / "token.json"


def check_dependencies():
    missing = []
    for pkg in ["googleapiclient", "google_auth_oauthlib", "google.auth"]:
        try:
            __import__(pkg.replace("-", "_"))
        except ImportError:
            missing.append(pkg)
    if missing:
        print("Missing Gmail API libraries. Install with:")
        print("  pip install google-api-python-client google-auth-httplib2 google-auth-oauthlib")
        sys.exit(1)


def setup():
    print("=" * 60)
    print("  Gmail OAuth Setup")
    print("=" * 60)

    check_dependencies()

    if not CREDS_FILE.exists():
        print(f"\nERROR: credentials file not found at:\n  {CREDS_FILE}\n")
        print("Steps to get it:")
        print("  1. Go to https://console.cloud.google.com/")
        print("  2. Select or create a project")
        print("  3. APIs & Services → Enable APIs → search 'Gmail API' → Enable")
        print("  4. APIs & Services → Credentials → Create Credentials → OAuth client ID")
        print("  5. Application type: Desktop app → Create")
        print("  6. Download JSON → rename to gmail_credentials.json")
        print(f"  7. Place it at: {CREDS_FILE}")
        print("\nAlso add yourself as a test user:")
        print("  APIs & Services → OAuth consent screen → Test users → Add Users")
        sys.exit(1)

    print(f"\nFound credentials file: {CREDS_FILE}")

    if TOKEN_FILE.exists():
        print(f"Found existing token:   {TOKEN_FILE}")
        print("Verifying token is still valid...")
    else:
        print("\nNo token.json found — starting OAuth flow...")
        print("Your browser will open. Log in with your Gmail account and grant access.")

    from gmail_reader import GmailReader
    reader = GmailReader()

    try:
        service = reader._get_service()
        profile = service.users().getProfile(userId="me").execute()
        email_address = profile.get("emailAddress", "unknown")
        total_messages = profile.get("messagesTotal", 0)

        print("\n" + "=" * 60)
        print("  Gmail connected successfully!")
        print("=" * 60)
        print(f"  Account : {email_address}")
        print(f"  Messages: {total_messages:,} total")
        print(f"  Token   : {TOKEN_FILE}")
        print("=" * 60)
        print("\nYou can now run:")
        print("  python run_gmail_pipeline.py")
        print("  python run_gmail_pipeline.py --max 3 --subject CRITICAL")
        print("  python run_gmail_pipeline.py --query 'is:unread'")

    except Exception as e:
        print(f"\nERROR connecting to Gmail: {e}")
        print("\nIf you see 'access_denied': make sure your Gmail address is")
        print("added as a test user in the Google Cloud OAuth consent screen.")
        sys.exit(1)


if __name__ == "__main__":
    setup()
