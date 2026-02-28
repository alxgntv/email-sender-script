#!/usr/bin/env python3
"""
Email Sender Script — sends plain-text templated emails via SMTP.
Reads recipients + per-row variables from a CSV file, renders a .txt template,
and delivers through any SMTP server.

=============================================================================
PREREQUISITES
=============================================================================
  pip install python-dotenv

  Then create a .env file (see .env.example) with your SMTP credentials:
    SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASSWORD, SMTP_FROM_EMAIL,
    SMTP_FROM_NAME (optional), SMTP_USE_TLS (default true)

=============================================================================
COMMANDS — copy-paste ready
=============================================================================

  1) DRY RUN — logs every email that would be sent, but sends nothing:

     python send_emails.py \
       --csv csv_data/2026-02-28.csv \
       --template templates/welcome.txt \
       --subject "Hello {{name}}" \
       --dry-run

  2) TEST RUN — actually sends, but ONLY to the listed test addresses
     (template is rendered with data from the first CSV row):

     python send_emails.py \
       --csv csv_data/2026-02-28.csv \
       --template templates/welcome.txt \
       --subject "Hello {{name}}" \
       --test-emails "test1@example.com,test2@example.com"

  3) PRODUCTION SEND — sends to every recipient in the CSV:

     python send_emails.py \
       --csv csv_data/2026-02-28.csv \
       --template templates/welcome.txt \
       --subject "Hello {{name}}"

  Optional flags:
     --delay 2.5          seconds between emails (default 1.0)

=============================================================================
TEMPLATE PLACEHOLDERS
=============================================================================
  Use {{column_name}} in your .txt template and in --subject.
  Every column from the CSV is available. Missing keys stay as-is.

=============================================================================
"""

import argparse
import csv
import logging
import os
import smtplib
import sys
import time
from email.mime.text import MIMEText
from pathlib import Path
from string import Template

from dotenv import load_dotenv

load_dotenv()

LOG_FORMAT = "%(asctime)s [%(levelname)s] %(message)s"
logging.basicConfig(level=logging.INFO, format=LOG_FORMAT)
logger = logging.getLogger("email_sender")


def load_smtp_config() -> dict:
    """Load SMTP configuration from environment variables."""
    required_keys = ["SMTP_HOST", "SMTP_PORT", "SMTP_USER", "SMTP_PASSWORD", "SMTP_FROM_EMAIL"]
    config = {}
    for key in required_keys:
        value = os.getenv(key)
        if not value:
            logger.error(f"Missing required env variable: {key}")
            sys.exit(1)
        config[key] = value
    config["SMTP_PORT"] = int(config["SMTP_PORT"])
    config["SMTP_FROM_NAME"] = os.getenv("SMTP_FROM_NAME", "")
    config["SMTP_USE_TLS"] = os.getenv("SMTP_USE_TLS", "true").lower() in ("true", "1", "yes")
    logger.info(f"SMTP config loaded — host={config['SMTP_HOST']}, port={config['SMTP_PORT']}, "
                f"from={config['SMTP_FROM_EMAIL']}, tls={config['SMTP_USE_TLS']}")
    return config


def read_csv(csv_path: str) -> list[dict]:
    """Read CSV and return list of dicts (one per row). All columns become template vars."""
    path = Path(csv_path)
    if not path.exists():
        logger.error(f"CSV file not found: {csv_path}")
        sys.exit(1)

    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        rows = list(reader)

    if not rows:
        logger.error(f"CSV file is empty: {csv_path}")
        sys.exit(1)

    columns = list(rows[0].keys())
    logger.info(f"CSV loaded — {len(rows)} rows, columns: {columns}")

    if "email" not in columns:
        logger.error("CSV must contain an 'email' column")
        sys.exit(1)

    return rows


def load_template(template_path: str) -> str:
    """Load plain-text template file."""
    path = Path(template_path)
    if not path.exists():
        logger.error(f"Template file not found: {template_path}")
        sys.exit(1)

    content = path.read_text(encoding="utf-8")
    logger.info(f"Template loaded — {len(content)} chars from {template_path}")
    return content


def render_template(template_str: str, row: dict) -> str:
    """
    Replace {{column_name}} placeholders with values from the CSV row.
    Uses safe_substitute so missing keys won't crash — they stay as-is.
    """
    t = Template(template_str.replace("{{", "${").replace("}}", "}"))
    rendered = t.safe_substitute(row)
    return rendered


def render_subject(subject_template: str, row: dict) -> str:
    """Render subject line with the same placeholder logic."""
    return render_template(subject_template, row)


def build_message(from_email: str, from_name: str, to_email: str, subject: str, body: str) -> MIMEText:
    """Build a plain-text MIME email message."""
    msg = MIMEText(body, "plain", "utf-8")
    sender = f"{from_name} <{from_email}>" if from_name else from_email
    msg["From"] = sender
    msg["To"] = to_email
    msg["Subject"] = subject
    logger.info(f"  Message built — From: {sender}, To: {to_email}, Subject: {subject}")
    return msg


def send_email(smtp_conn: smtplib.SMTP, msg: MIMEText, from_email: str, to_email: str):
    """Send a single email through the existing SMTP connection."""
    smtp_conn.sendmail(from_email, to_email, msg.as_string())
    logger.info(f"  Email SENT to {to_email}")


def create_smtp_connection(config: dict) -> smtplib.SMTP:
    """Create and authenticate an SMTP connection."""
    logger.info(f"Connecting to SMTP server {config['SMTP_HOST']}:{config['SMTP_PORT']} ...")
    smtp = smtplib.SMTP(config["SMTP_HOST"], config["SMTP_PORT"], timeout=30)
    smtp.ehlo()
    if config["SMTP_USE_TLS"]:
        smtp.starttls()
        smtp.ehlo()
        logger.info("TLS handshake completed")
    smtp.login(config["SMTP_USER"], config["SMTP_PASSWORD"])
    logger.info("SMTP login successful")
    return smtp


def parse_args():
    parser = argparse.ArgumentParser(
        description="Send plain-text templated emails from CSV via SMTP",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""Examples:
  python send_emails.py --csv csv_data/2026-02-28.csv --template templates/welcome.txt --subject "Hello {{name}}" --dry-run
  python send_emails.py --csv csv_data/2026-02-28.csv --template templates/welcome.txt --subject "Hello {{name}}" --test-emails "me@gmail.com"
  python send_emails.py --csv csv_data/2026-02-28.csv --template templates/welcome.txt --subject "Hello {{name}}"
""",
    )
    parser.add_argument("--csv", required=True, help="Path to CSV file with recipients (must have 'email' column)")
    parser.add_argument("--template", required=True, help="Path to plain-text email template (.txt)")
    parser.add_argument("--subject", required=True, help="Email subject line (supports {{placeholders}} from CSV)")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        default=False,
        help="Log everything but do NOT actually send emails",
    )
    parser.add_argument(
        "--test-emails",
        type=str,
        default="",
        help="Comma-separated test email addresses. Sends ONLY to these (renders with first CSV row)",
    )
    parser.add_argument(
        "--delay",
        type=float,
        default=1.0,
        help="Delay in seconds between emails (default: 1.0)",
    )
    return parser.parse_args()


def main():
    args = parse_args()

    logger.info("=" * 60)
    logger.info("EMAIL SENDER STARTING")
    logger.info(f"  CSV file   : {args.csv}")
    logger.info(f"  Template   : {args.template}")
    logger.info(f"  Subject    : {args.subject}")
    logger.info(f"  Dry run    : {args.dry_run}")
    logger.info(f"  Test emails: {args.test_emails or 'none'}")
    logger.info(f"  Delay      : {args.delay}s")
    logger.info("=" * 60)

    config = load_smtp_config()
    rows = read_csv(args.csv)
    template_str = load_template(args.template)

    test_emails = [e.strip() for e in args.test_emails.split(",") if e.strip()] if args.test_emails else []

    if test_emails:
        logger.info(f"TEST MODE — emails will only be sent to: {test_emails}")

    smtp_conn = None
    if not args.dry_run:
        smtp_conn = create_smtp_connection(config)

    sent_count = 0
    skipped_count = 0
    error_count = 0
    total = len(test_emails) if test_emails else len(rows)

    try:
        if test_emails:
            sample_row = rows[0]
            logger.info(f"Using first CSV row for test rendering: {sample_row}")
            for idx, test_addr in enumerate(test_emails, start=1):
                logger.info(f"[{idx}/{total}] Processing TEST email to {test_addr}")
                subject = render_subject(args.subject, sample_row)
                body = render_template(template_str, sample_row)
                logger.info(f"  Rendered subject: {subject}")
                logger.info(f"  Rendered body ({len(body)} chars):\n{body}")

                if args.dry_run:
                    logger.info(f"  DRY RUN — would send to {test_addr}")
                    skipped_count += 1
                    continue

                msg = build_message(config["SMTP_FROM_EMAIL"], config["SMTP_FROM_NAME"], test_addr, subject, body)
                try:
                    send_email(smtp_conn, msg, config["SMTP_FROM_EMAIL"], test_addr)
                    sent_count += 1
                except Exception as e:
                    logger.error(f"  FAILED to send to {test_addr}: {e}")
                    error_count += 1

                if idx < total:
                    logger.info(f"  Waiting {args.delay}s before next email...")
                    time.sleep(args.delay)
        else:
            for idx, row in enumerate(rows, start=1):
                recipient = row.get("email", "").strip()
                if not recipient:
                    logger.warning(f"[{idx}/{total}] Skipping row — empty email: {row}")
                    skipped_count += 1
                    continue

                logger.info(f"[{idx}/{total}] Processing email to {recipient}")
                logger.info(f"  Row data: {row}")
                subject = render_subject(args.subject, row)
                body = render_template(template_str, row)
                logger.info(f"  Rendered subject: {subject}")
                logger.info(f"  Rendered body ({len(body)} chars):\n{body}")

                if args.dry_run:
                    logger.info(f"  DRY RUN — would send to {recipient}")
                    skipped_count += 1
                    continue

                msg = build_message(config["SMTP_FROM_EMAIL"], config["SMTP_FROM_NAME"], recipient, subject, body)
                try:
                    send_email(smtp_conn, msg, config["SMTP_FROM_EMAIL"], recipient)
                    sent_count += 1
                except Exception as e:
                    logger.error(f"  FAILED to send to {recipient}: {e}")
                    error_count += 1

                if idx < total:
                    logger.info(f"  Waiting {args.delay}s before next email...")
                    time.sleep(args.delay)

    finally:
        if smtp_conn:
            try:
                smtp_conn.quit()
                logger.info("SMTP connection closed")
            except Exception as e:
                logger.warning(f"Error closing SMTP connection: {e}")

    logger.info("=" * 60)
    logger.info("FINISHED")
    logger.info(f"  Sent    : {sent_count}")
    logger.info(f"  Skipped : {skipped_count}")
    logger.info(f"  Errors  : {error_count}")
    logger.info("=" * 60)

    if error_count > 0:
        sys.exit(1)


if __name__ == "__main__":
    main()
