"""
Gmail Reader
=============
Reads emails from Gmail using the Gmail API (OAuth2).

This module handles:
  - First-run OAuth flow (opens browser, saves token)
  - Subsequent runs use the saved token automatically
  - Fetching emails by label, subject search, or unread count
  - Converting Gmail API response to plain text for Agent 1

Setup (one-time):
  1. Go to https://console.cloud.google.com/
  2. Create a project → Enable Gmail API
  3. Create OAuth 2.0 credentials (Desktop app)
  4. Download credentials JSON → save as gmail_credentials.json
  5. Run: python gmail_reader.py  (browser opens, you grant permission)
  6. token.json is saved — future runs are automatic

Usage:
  from gmail_reader import GmailReader
  reader = GmailReader()
  emails = reader.fetch_unread(max_results=5)
  for email in emails:
      print(email['raw_text'])
"""

import base64
import json
import os
from pathlib import Path
from typing import Any, Dict, List, Optional

SCOPES = ["https://www.googleapis.com/auth/gmail.readonly"]

CREDENTIALS_FILE = Path(__file__).parent / "gmail_credentials.json"
TOKEN_FILE = Path(__file__).parent / "token.json"


class GmailReader:
    """
    Reads emails from Gmail via the Gmail API.

    Authentication is handled automatically:
      - First run: opens browser for OAuth consent
      - Subsequent runs: uses saved token.json
    """

    def __init__(
        self,
        credentials_file: Optional[str] = None,
        token_file: Optional[str] = None,
    ):
        self._creds_path = Path(credentials_file) if credentials_file else CREDENTIALS_FILE
        self._token_path = Path(token_file) if token_file else TOKEN_FILE
        self._service = None

    def _get_service(self):
        """Authenticate and return the Gmail API service client."""
        if self._service:
            return self._service

        try:
            from google.auth.transport.requests import Request
            from google.oauth2.credentials import Credentials
            from google_auth_oauthlib.flow import InstalledAppFlow
            from googleapiclient.discovery import build
        except ImportError:
            raise ImportError(
                "Gmail API libraries are not installed.\n"
                "Run: pip install google-api-python-client google-auth-httplib2 "
                "google-auth-oauthlib"
            )

        creds = None

        if self._token_path.exists():
            creds = Credentials.from_authorized_user_file(str(self._token_path), SCOPES)

        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                creds.refresh(Request())
            else:
                if not self._creds_path.exists():
                    raise FileNotFoundError(
                        f"Gmail credentials file not found: {self._creds_path}\n\n"
                        "To set up Gmail access:\n"
                        "  1. Go to https://console.cloud.google.com/\n"
                        "  2. Create a project and enable the Gmail API\n"
                        "  3. Create OAuth 2.0 credentials (Desktop app type)\n"
                        "  4. Download the JSON file\n"
                        f"  5. Save it as: {self._creds_path}\n"
                        "  6. Run the pipeline — browser will open for auth"
                    )
                flow = InstalledAppFlow.from_client_secrets_file(
                    str(self._creds_path), SCOPES
                )
                creds = flow.run_local_server(port=0)

            self._token_path.write_text(creds.to_json())

        self._service = build("gmail", "v1", credentials=creds)
        return self._service

    # ------------------------------------------------------------------ #
    #  Public fetch methods                                                #
    # ------------------------------------------------------------------ #

    def fetch_unread(self, max_results: int = 10, label: str = "INBOX") -> List[Dict[str, Any]]:
        """
        Fetch unread emails from Gmail.

        Args:
            max_results: Maximum number of emails to return.
            label: Gmail label to search in (default: INBOX).

        Returns:
            List of email dicts with parsed fields + raw_text for Agent 1.
        """
        query = f"is:unread label:{label}"
        return self._fetch_by_query(query, max_results)

    def fetch_by_subject(self, subject_contains: str, max_results: int = 5) -> List[Dict[str, Any]]:
        """
        Fetch emails whose subject contains a given string.

        Args:
            subject_contains: String to search for in subject line.
            max_results: Maximum number of emails to return.

        Returns:
            List of email dicts.
        """
        query = f"subject:{subject_contains}"
        return self._fetch_by_query(query, max_results)

    def fetch_by_sender(self, sender: str, max_results: int = 5) -> List[Dict[str, Any]]:
        """
        Fetch emails from a specific sender.

        Args:
            sender: Email address or name of sender.
            max_results: Maximum number of emails to return.

        Returns:
            List of email dicts.
        """
        query = f"from:{sender}"
        return self._fetch_by_query(query, max_results)

    def fetch_latest(self, max_results: int = 5, label: str = "INBOX") -> List[Dict[str, Any]]:
        """
        Fetch the most recent emails regardless of read status.

        Args:
            max_results: Maximum number of emails to return.
            label: Gmail label to search in.

        Returns:
            List of email dicts.
        """
        query = f"label:{label}"
        return self._fetch_by_query(query, max_results)

    def fetch_by_query(self, query: str, max_results: int = 10) -> List[Dict[str, Any]]:
        """
        Fetch emails using a raw Gmail search query.

        Examples:
            "is:unread subject:CRITICAL"
            "from:alerts@company.com is:unread"
            "subject:[ALERT] after:2024/01/01"

        Args:
            query: Gmail search query string.
            max_results: Maximum number of emails to return.

        Returns:
            List of email dicts.
        """
        return self._fetch_by_query(query, max_results)

    # ------------------------------------------------------------------ #
    #  Internal helpers                                                    #
    # ------------------------------------------------------------------ #

    def _fetch_by_query(self, query: str, max_results: int) -> List[Dict[str, Any]]:
        """Execute a Gmail API search and return parsed email dicts."""
        service = self._get_service()

        result = service.users().messages().list(
            userId="me",
            q=query,
            maxResults=max_results,
        ).execute()

        messages = result.get("messages", [])
        if not messages:
            return []

        emails = []
        for msg in messages:
            try:
                parsed = self._fetch_and_parse_message(service, msg["id"])
                emails.append(parsed)
            except Exception as e:
                emails.append({
                    "id": msg["id"],
                    "error": str(e),
                    "raw_text": f"Error fetching message {msg['id']}: {e}",
                })

        return emails

    def _fetch_and_parse_message(self, service, message_id: str) -> Dict[str, Any]:
        """Fetch a single message by ID and parse it into a structured dict."""
        msg = service.users().messages().get(
            userId="me",
            id=message_id,
            format="full",
        ).execute()

        headers = {
            h["name"].lower(): h["value"]
            for h in msg.get("payload", {}).get("headers", [])
        }

        body_text = self._extract_body(msg.get("payload", {}))
        snippet = msg.get("snippet", "")

        raw_text = self._build_raw_text(headers, body_text or snippet)

        return {
            "id": message_id,
            "thread_id": msg.get("threadId"),
            "sender": headers.get("from", ""),
            "recipient": headers.get("to", ""),
            "subject": headers.get("subject", "(no subject)"),
            "date": headers.get("date", ""),
            "snippet": snippet,
            "body": body_text,
            "raw_text": raw_text,
            "label_ids": msg.get("labelIds", []),
        }

    def _extract_body(self, payload: Dict[str, Any]) -> str:
        """
        Recursively extract the plain-text body from a Gmail message payload.
        Handles both simple messages and multipart MIME structures.
        """
        mime_type = payload.get("mimeType", "")
        body_data = payload.get("body", {}).get("data", "")

        if body_data and mime_type in ("text/plain", "text/html"):
            text = base64.urlsafe_b64decode(body_data + "==").decode("utf-8", errors="replace")
            if mime_type == "text/html":
                text = self._strip_html(text)
            return text

        parts = payload.get("parts", [])
        for part in parts:
            if part.get("mimeType") == "text/plain":
                data = part.get("body", {}).get("data", "")
                if data:
                    return base64.urlsafe_b64decode(data + "==").decode("utf-8", errors="replace")

        for part in parts:
            result = self._extract_body(part)
            if result:
                return result

        return ""

    def _strip_html(self, html: str) -> str:
        """Very light HTML stripping — removes tags, decodes common entities."""
        import re
        text = re.sub(r"<[^>]+>", " ", html)
        text = text.replace("&nbsp;", " ").replace("&amp;", "&")
        text = text.replace("&lt;", "<").replace("&gt;", ">").replace("&quot;", '"')
        text = re.sub(r"\s+", " ", text).strip()
        return text

    def _build_raw_text(self, headers: Dict[str, str], body: str) -> str:
        """
        Build a formatted raw email string — exactly what Agent 1 expects.
        Mimics the appearance of a raw email so Agent 1 can parse it naturally.
        """
        lines = []
        if headers.get("from"):
            lines.append(f"From: {headers['from']}")
        if headers.get("to"):
            lines.append(f"To: {headers['to']}")
        if headers.get("subject"):
            lines.append(f"Subject: {headers['subject']}")
        if headers.get("date"):
            lines.append(f"Date: {headers['date']}")
        if headers.get("cc"):
            lines.append(f"Cc: {headers['cc']}")
        lines.append("")
        lines.append(body or "(no body)")
        return "\n".join(lines)


# ------------------------------------------------------------------ #
#  CLI — quick test of Gmail connectivity                              #
# ------------------------------------------------------------------ #

if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Test Gmail connection")
    parser.add_argument("--query", default="is:unread", help="Gmail search query")
    parser.add_argument("--max", type=int, default=3, help="Max emails to fetch")
    parser.add_argument("--show-body", action="store_true", help="Print full email body")
    args = parser.parse_args()

    print("Connecting to Gmail...")
    reader = GmailReader()

    print(f"Fetching emails: query='{args.query}' max={args.max}")
    emails = reader.fetch_by_query(args.query, args.max)

    if not emails:
        print("No emails found.")
    else:
        for i, email in enumerate(emails, 1):
            print(f"\n{'=' * 60}")
            print(f"  Email {i} of {len(emails)}")
            print(f"{'=' * 60}")
            print(f"  ID:      {email.get('id')}")
            print(f"  From:    {email.get('sender')}")
            print(f"  Subject: {email.get('subject')}")
            print(f"  Date:    {email.get('date')}")
            if args.show_body:
                print(f"\n{email.get('raw_text', '')}")
