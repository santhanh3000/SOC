"""
OwlSOC Marketing — Email Sender

Sends queued emails via Hostinger SMTP.
Configuration is via environment variables (never hardcoded).

Usage:
    python marketing/scripts/send_email.py --mode=queue    # send all approved emails in queue
    python marketing/scripts/send_email.py --mode=single --to=email --subject="..." --body="..."
    python marketing/scripts/send_email.py --mode=test     # send a test email to yourself

Environment variables required:
    SMTP_HOST          - Hostinger SMTP server (e.g., smtp.hostinger.com)
    SMTP_PORT          - SMTP port (587 for TLS)
    SMTP_USER          - Email address (e.g., outreach@owlsoc.com)
    SMTP_PASSWORD      - Email password
    SENDER_NAME        - Display name (e.g., "San from OwlSOC")
    SENDER_EMAIL       - From address (same as SMTP_USER typically)
    SUPABASE_URL       - Supabase project URL
    SUPABASE_KEY       - Supabase service role key
    DAILY_SEND_LIMIT   - Max emails per day (default: 30)
"""

import argparse
import os
import smtplib
import sys
from datetime import datetime, timezone
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

SIGNATURE_TEMPLATE = """
---
{sender_name}
OwlSOC — AI-Powered Security Operations
https://owlsoc.com

Don't want to hear from us? Just reply "unsubscribe" and I'll remove you immediately.
"""


def get_env(key: str, default: str | None = None) -> str:
    value = os.environ.get(key, default)
    if value is None:
        print(f"ERROR: Missing required environment variable: {key}")
        sys.exit(1)
    return value


def create_smtp_connection() -> smtplib.SMTP:
    host = get_env("SMTP_HOST", "smtp.hostinger.com")
    port = int(get_env("SMTP_PORT", "587"))

    server = smtplib.SMTP(host, port)
    server.starttls()
    server.login(get_env("SMTP_USER"), get_env("SMTP_PASSWORD"))
    return server


def send_single_email(
    server: smtplib.SMTP,
    to_email: str,
    subject: str,
    body: str,
) -> bool:
    sender_name = get_env("SENDER_NAME", "OwlSOC")
    sender_email = get_env("SENDER_EMAIL")

    msg = MIMEMultipart("alternative")
    msg["From"] = f"{sender_name} <{sender_email}>"
    msg["To"] = to_email
    msg["Subject"] = subject
    msg["Reply-To"] = sender_email

    full_body = body + SIGNATURE_TEMPLATE.format(sender_name=sender_name)
    msg.attach(MIMEText(full_body, "plain", "utf-8"))

    try:
        server.sendmail(sender_email, to_email, msg.as_string())
        print(f"  SENT → {to_email}")
        return True
    except smtplib.SMTPRecipientsRefused:
        print(f"  BOUNCED → {to_email}")
        return False
    except smtplib.SMTPException as e:
        print(f"  FAILED → {to_email}: {e}")
        return False


def send_test(server: smtplib.SMTP) -> None:
    test_email = get_env("SMTP_USER")
    print(f"Sending test email to {test_email}...")
    ok = send_single_email(
        server,
        test_email,
        "OwlSOC outreach test",
        "This is a test email from the OwlSOC marketing swarm.\n\nIf you received this, SMTP is working correctly.",
    )
    print("Test email sent successfully!" if ok else "Test email failed.")


def send_from_queue(server: smtplib.SMTP) -> None:
    try:
        from supabase import create_client
    except ImportError:
        print("ERROR: supabase-py not installed. Run: pip install supabase")
        sys.exit(1)

    url = get_env("SUPABASE_URL")
    key = get_env("SUPABASE_KEY")
    client = create_client(url, key)

    daily_limit = int(get_env("DAILY_SEND_LIMIT", "30"))

    today_start = datetime.now(timezone.utc).replace(
        hour=0, minute=0, second=0, microsecond=0
    ).isoformat()
    sent_today_resp = (
        client.schema("marketing")
        .table("email_queue")
        .select("id", count="exact")
        .eq("status", "sent")
        .gte("sent_at", today_start)
        .execute()
    )
    sent_today = sent_today_resp.count or 0
    remaining = daily_limit - sent_today

    if remaining <= 0:
        print(f"Daily send limit reached ({daily_limit}). No emails sent.")
        return

    print(f"Sent today: {sent_today}/{daily_limit}. Can send {remaining} more.")

    queue_resp = (
        client.schema("marketing")
        .table("email_queue")
        .select("*")
        .eq("status", "approved")
        .lte("scheduled_for", datetime.now(timezone.utc).isoformat())
        .order("scheduled_for")
        .limit(remaining)
        .execute()
    )

    emails = queue_resp.data or []
    if not emails:
        print("No approved emails in queue.")
        return

    print(f"Processing {len(emails)} emails...")
    sent_count = 0
    bounce_count = 0

    for email in emails:
        ok = send_single_email(server, email["to_email"], email["subject"], email["body"])

        if ok:
            client.schema("marketing").table("email_queue").update(
                {"status": "sent", "sent_at": datetime.now(timezone.utc).isoformat()}
            ).eq("id", email["id"]).execute()
            sent_count += 1

            client.schema("marketing").table("events").insert(
                {
                    "contact_id": email["contact_id"],
                    "email_queue_id": email["id"],
                    "event_type": "sent",
                }
            ).execute()
        else:
            client.schema("marketing").table("email_queue").update(
                {"status": "bounced", "bounced": True}
            ).eq("id", email["id"]).execute()
            bounce_count += 1

            client.schema("marketing").table("events").insert(
                {
                    "contact_id": email["contact_id"],
                    "email_queue_id": email["id"],
                    "event_type": "bounced",
                }
            ).execute()

    print(f"\nDone. Sent: {sent_count}, Bounced: {bounce_count}")


def main() -> None:
    parser = argparse.ArgumentParser(description="OwlSOC Email Sender")
    parser.add_argument("--mode", choices=["queue", "single", "test"], default="test")
    parser.add_argument("--to", help="Recipient email (single mode)")
    parser.add_argument("--subject", help="Subject line (single mode)")
    parser.add_argument("--body", help="Email body (single mode)")
    args = parser.parse_args()

    server = create_smtp_connection()

    try:
        if args.mode == "test":
            send_test(server)
        elif args.mode == "single":
            if not all([args.to, args.subject, args.body]):
                print("ERROR: --to, --subject, and --body required for single mode")
                sys.exit(1)
            send_single_email(server, args.to, args.subject, args.body)
        elif args.mode == "queue":
            send_from_queue(server)
    finally:
        server.quit()


if __name__ == "__main__":
    main()
