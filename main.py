"""
6-Agent LLM Agentic Pipeline
==============================
Entry point. Run this file to execute the full pipeline.

Usage:
    python main.py                          # uses sample email
    python main.py --email path/to/email.txt
    python main.py --email-text "raw email string"
"""

import argparse
import json
import sys
from pathlib import Path
from core.pipeline import Pipeline
from core.logger import get_logger

logger = get_logger("main")

SAMPLE_EMAIL = """
From: monitoring-alerts@prodserver.internal
To: engineering-oncall@company.com
Subject: [CRITICAL] Application crash detected - PaymentService - prod-us-east-1
Date: Mon, 15 Jun 2026 03:42:17 +0000

ALERT SEVERITY: CRITICAL
ENVIRONMENT: Production (prod-us-east-1)
APPLICATION: PaymentService v2.4.1
HOST: app-server-07.prod.internal

ERROR SUMMARY:
java.lang.NullPointerException: Cannot invoke method processTransaction() on null object reference
    at com.company.payment.TransactionProcessor.processTransaction(TransactionProcessor.java:142)
    at com.company.payment.PaymentController.handleRequest(PaymentController.java:89)
    at org.springframework.web.servlet.DispatcherServlet.doDispatch(DispatcherServlet.java:1067)

LOG REFERENCE: /var/log/payment-service/application.log
LOG REFERENCE: /var/log/payment-service/error.log
ERROR CODE: PSV-5023
FIRST OCCURRENCE: 2026-06-15 03:38:44 UTC
OCCURRENCE COUNT: 847 in last 4 minutes

BUSINESS IMPACT:
All payment transactions are failing. Checkout flow is completely broken.
Estimated revenue impact: $12,000/minute.
Customer-facing error: "Payment could not be processed. Please try again."

TRIGGERED BY: Automated monitoring (Datadog alert ID: 9928374)
"""


def main():
    parser = argparse.ArgumentParser(
        description="Run the 6-Agent LLM Agentic Incident Pipeline"
    )
    parser.add_argument(
        "--email", type=str, help="Path to a .txt file containing raw email content"
    )
    parser.add_argument(
        "--email-text", type=str, help="Raw email content as a string argument"
    )
    parser.add_argument(
        "--output", type=str, default="output/pipeline_result.json",
        help="Path to write final pipeline output JSON (default: output/pipeline_result.json)"
    )
    parser.add_argument(
        "--verbose", action="store_true", help="Print each agent output to console"
    )
    args = parser.parse_args()

    if args.email:
        email_path = Path(args.email)
        if not email_path.exists():
            logger.error(f"Email file not found: {args.email}")
            sys.exit(1)
        raw_email = email_path.read_text(encoding="utf-8")
        logger.info(f"Loaded email from file: {args.email}")
    elif args.email_text:
        raw_email = args.email_text
        logger.info("Using email content from --email-text argument")
    else:
        raw_email = SAMPLE_EMAIL
        logger.info("No email provided — using built-in sample email")

    pipeline = Pipeline(verbose=args.verbose)

    logger.info("=" * 60)
    logger.info("  STARTING 6-AGENT AGENTIC PIPELINE")
    logger.info("=" * 60)

    result = pipeline.run(raw_email)

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(result, indent=2), encoding="utf-8")

    logger.info("=" * 60)
    logger.info("  PIPELINE COMPLETE")
    logger.info(f"  Final report saved to: {output_path}")
    logger.info("=" * 60)

    if args.verbose:
        print("\n" + "=" * 60)
        print("  EXECUTIVE SUMMARY")
        print("=" * 60)
        summary = result.get("agent_6_action_recommender", {}).get("executive_summary", "")
        if summary:
            print(summary)
        print("=" * 60)

    return result


if __name__ == "__main__":
    main()
