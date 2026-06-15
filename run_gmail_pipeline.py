"""
Gmail → 6-Agent Pipeline
==========================
Reads emails directly from your Gmail inbox and feeds them
through the complete 6-agent incident analysis pipeline.

Usage:
    # Fetch and process unread emails (default)
    python run_gmail_pipeline.py

    # Process a specific number of unread emails
    python run_gmail_pipeline.py --max 3

    # Search by subject keyword
    python run_gmail_pipeline.py --subject "CRITICAL"

    # Search by sender
    python run_gmail_pipeline.py --sender "alerts@monitoring.com"

    # Custom Gmail search query
    python run_gmail_pipeline.py --query "is:unread subject:[ALERT]"

    # Process only the most recent email
    python run_gmail_pipeline.py --max 1 --latest

    # Verbose mode: print every agent's output
    python run_gmail_pipeline.py --verbose

    # Save each email's report to a separate file
    python run_gmail_pipeline.py --separate-outputs
"""

import argparse
import json
import sys
from pathlib import Path
from datetime import datetime

from gmail_reader import GmailReader
from core.pipeline import Pipeline
from core.logger import get_logger

logger = get_logger("gmail_pipeline")


def slugify(text: str, max_len: int = 40) -> str:
    """Convert a string to a filename-safe slug."""
    import re
    text = re.sub(r"[^\w\s-]", "", text.lower())
    text = re.sub(r"[\s_-]+", "_", text).strip("_")
    return text[:max_len]


def run_gmail_pipeline(args):
    """Main entry: fetch from Gmail → run pipeline for each email."""
    reader = GmailReader()
    pipeline = Pipeline(verbose=args.verbose)

    # ------------------------------------------------------------------
    # Step 1 — Fetch emails from Gmail
    # ------------------------------------------------------------------
    logger.info("=" * 60)
    logger.info("  GMAIL → AGENTIC PIPELINE")
    logger.info("=" * 60)

    if args.query:
        logger.info(f"Fetching emails with query: '{args.query}'")
        emails = reader.fetch_by_query(args.query, args.max)

    elif args.subject:
        logger.info(f"Fetching emails with subject containing: '{args.subject}'")
        emails = reader.fetch_by_subject(args.subject, args.max)

    elif args.sender:
        logger.info(f"Fetching emails from sender: '{args.sender}'")
        emails = reader.fetch_by_sender(args.sender, args.max)

    elif args.latest:
        logger.info(f"Fetching {args.max} most recent email(s) (any read status)")
        emails = reader.fetch_latest(args.max)

    else:
        logger.info(f"Fetching up to {args.max} unread email(s) from INBOX")
        emails = reader.fetch_unread(args.max)

    if not emails:
        logger.info("No emails found matching your criteria.")
        logger.info("Try adjusting --query, --subject, or --sender.")
        sys.exit(0)

    logger.info(f"Found {len(emails)} email(s) to process")

    # ------------------------------------------------------------------
    # Step 2 — Run pipeline for each email
    # ------------------------------------------------------------------
    all_results = []
    output_dir = Path("output")
    output_dir.mkdir(exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    for i, email in enumerate(emails, start=1):
        subject = email.get("subject", "no_subject")
        sender = email.get("sender", "unknown")
        email_id = email.get("id", f"email_{i}")

        logger.info("")
        logger.info(f"{'─' * 60}")
        logger.info(f"  Processing email {i}/{len(emails)}")
        logger.info(f"  Subject : {subject}")
        logger.info(f"  From    : {sender}")
        logger.info(f"  Gmail ID: {email_id}")
        logger.info(f"{'─' * 60}")

        if email.get("error"):
            logger.error(f"  Skipping — fetch error: {email['error']}")
            continue

        raw_text = email.get("raw_text", "")
        if not raw_text.strip():
            logger.warning("  Skipping — empty email body")
            continue

        # Run the 6-agent pipeline
        result = pipeline.run(raw_text)

        result["gmail_metadata"] = {
            "gmail_id": email_id,
            "thread_id": email.get("thread_id"),
            "subject": subject,
            "sender": sender,
            "date": email.get("date"),
            "snippet": email.get("snippet"),
            "label_ids": email.get("label_ids", []),
        }

        all_results.append(result)

        # Save individual report
        if args.separate_outputs or len(emails) > 1:
            safe_subject = slugify(subject)
            filename = f"output/report_{timestamp}_{i}_{safe_subject}.json"
            Path(filename).write_text(json.dumps(result, indent=2), encoding="utf-8")
            logger.info(f"  Report saved: {filename}")

    # ------------------------------------------------------------------
    # Step 3 — Save combined output
    # ------------------------------------------------------------------
    if all_results:
        combined = {
            "pipeline_run": {
                "timestamp": timestamp,
                "emails_processed": len(all_results),
                "source": "gmail",
            },
            "results": all_results,
        }

        combined_path = f"output/gmail_pipeline_{timestamp}.json"
        Path(combined_path).write_text(json.dumps(combined, indent=2), encoding="utf-8")

        logger.info("")
        logger.info("=" * 60)
        logger.info(f"  DONE — {len(all_results)} email(s) processed")
        logger.info(f"  Combined report: {combined_path}")
        logger.info("=" * 60)

        # Print executive summaries
        print("\n" + "=" * 60)
        print("  EXECUTIVE SUMMARIES")
        print("=" * 60)
        for i, result in enumerate(all_results, 1):
            meta = result.get("gmail_metadata", {})
            summary = (
                result.get("agent_6_action_recommender", {})
                .get("executive_summary", "No summary generated.")
            )
            rca = (
                result.get("agent_5_rca_generator", {})
                .get("root_cause_statement", "")
            )
            print(f"\n[Email {i}] {meta.get('subject', '')}")
            print(f"From   : {meta.get('sender', '')}")
            if rca:
                print(f"RCA    : {rca}")
            print(f"Action : {summary}")

        print("\n" + "=" * 60)

    return all_results


def main():
    parser = argparse.ArgumentParser(
        description="Read Gmail emails and process through the 6-agent LLM pipeline",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python run_gmail_pipeline.py
  python run_gmail_pipeline.py --max 3
  python run_gmail_pipeline.py --subject "CRITICAL"
  python run_gmail_pipeline.py --sender "alerts@monitoring.com"
  python run_gmail_pipeline.py --query "is:unread subject:[ALERT]"
  python run_gmail_pipeline.py --latest --max 1 --verbose
        """
    )
    parser.add_argument(
        "--max", type=int, default=5,
        help="Maximum number of emails to fetch and process (default: 5)"
    )
    parser.add_argument(
        "--query", type=str,
        help="Gmail search query (e.g. 'is:unread subject:CRITICAL')"
    )
    parser.add_argument(
        "--subject", type=str,
        help="Filter emails by subject keyword"
    )
    parser.add_argument(
        "--sender", type=str,
        help="Filter emails by sender email or name"
    )
    parser.add_argument(
        "--latest", action="store_true",
        help="Fetch most recent emails regardless of read/unread status"
    )
    parser.add_argument(
        "--verbose", action="store_true",
        help="Print each agent's full JSON output to console"
    )
    parser.add_argument(
        "--separate-outputs", action="store_true",
        help="Save each email's report as a separate JSON file"
    )
    parser.add_argument(
        "--credentials", type=str,
        help="Path to gmail_credentials.json (default: ./gmail_credentials.json)"
    )

    args = parser.parse_args()

    if args.credentials:
        from gmail_reader import GmailReader as GR
        GR.__init__.__defaults__ = (args.credentials, None)

    run_gmail_pipeline(args)


if __name__ == "__main__":
    main()
