"""
Fix script: replaces tickets.description with realistic, category-aware text.
-------------------------------------------------------------------------
This does NOT touch any other table, and does NOT re-seed anything.
It reads existing (ticket_id, category_id) pairs already in your database,
generates a coherent complaint-style description per category using
templates + Faker-driven variation, and UPDATEs description in place.

Everything else -- customers, agents, indexes, views, triggers, ticket_events,
ticket_analysis, row counts, ticket_ids -- stays exactly as it is.

Run: python fix_descriptions.py
"""

import os
import random
import psycopg2
from faker import Faker
from dotenv import load_dotenv

fake = Faker()
random.seed(7)

load_dotenv()
DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "port": os.getenv("DB_PORT", "5432"),
    "dbname": os.getenv("DB_NAME", "support_ticket_intelligence"),
    "user": os.getenv("DB_USER", "postgres"),
    "password": os.getenv("DB_PASSWORD"),
}

# ---------------------------------------------------------------------------
# Templates: {placeholder}s get filled with random-but-realistic specifics
# per row, so 6000 tickets don't all read identically.
# ---------------------------------------------------------------------------
DEVICES = ["laptop", "phone", "tablet", "desktop", "iPad", "Android device"]
TIMEFRAMES = ["this morning", "for the past two days", "since yesterday", "since the last update", "all week"]
FEATURES = ["the sync feature", "the dashboard", "the mobile app", "the export tool", "the notification system"]

TEMPLATES = {
    "Software Installation Failure": [
        "I've been trying to install the app on my {device} {timeframe} but it keeps failing halfway through. I've restarted twice and cleared the cache, still no luck.",
        "The installation freezes at 80% every time I try on my {device}. This has been happening {timeframe} and I really need this working.",
        "Getting an error during setup on my {device}. Tried reinstalling {timeframe} but the same failure keeps happening.",
    ],
    "Network Connectivity Issue": [
        "My {device} keeps losing connection {timeframe}. It disconnects randomly even when my wifi signal looks fine.",
        "I can't get a stable connection on {feature} {timeframe}. It works for a few minutes then drops completely.",
        "Connectivity has been really unreliable {timeframe} on my {device}. Other apps work fine, just this one keeps timing out.",
    ],
    "Device Compatibility Error": [
        "The app won't run properly on my {device} {timeframe}. I think it's a compatibility issue since it worked fine before the update.",
        "I'm getting compatibility errors on my {device} {timeframe}. Not sure if my OS version is too old or something changed.",
        "{feature} isn't displaying correctly on my {device}. Started {timeframe}, right after the last update.",
    ],
    "Account Synchronization Bug": [
        "My data isn't syncing between my {device} and my other devices. Changes I make on one don't show up on the other, {timeframe}.",
        "{feature} stopped working properly on my {device} {timeframe}. My account looks out of sync across devices.",
        "I'm seeing different data on my {device} versus my other device. This started {timeframe} and it's confusing which version is correct.",
    ],
    "Payment Gateway Integration Failure": [
        "My payment failed at checkout {timeframe} even though my card details are correct. The transaction just won't go through on my {device}.",
        "I keep getting a payment error {timeframe} when trying to upgrade my plan from my {device}. Tried a different card too, same issue.",
        "The payment gateway keeps timing out {timeframe}. I've tried three times now from my {device} with no success.",
    ],
}


def generate_description(category_name):
    template = random.choice(TEMPLATES[category_name])
    return template.format(
        device=random.choice(DEVICES),
        timeframe=random.choice(TIMEFRAMES),
        feature=random.choice(FEATURES),
    )


def main():
    conn = psycopg2.connect(**DB_CONFIG)
    cur = conn.cursor()
    try:
        # Pull existing ticket_id + category_name pairs -- nothing new created,
        # just reading what's already there via a join to categories.
        cur.execute("""
            SELECT t.ticket_id, c.category_name
            FROM tickets t
            JOIN categories c ON t.category_id = c.category_id
        """)
        rows = cur.fetchall()
        print(f"Found {len(rows)} tickets to update.")

        for ticket_id, category_name in rows:
            new_description = generate_description(category_name)
            cur.execute(
                "UPDATE tickets SET description = %s WHERE ticket_id = %s",
                (new_description, ticket_id),
            )

        conn.commit()
        print(f"Updated description for all {len(rows)} tickets. Everything else untouched.")
    except Exception as e:
        conn.rollback()
        print(f"ERROR -- rolled back, nothing changed.\nDetails: {e}")
        raise
    finally:
        cur.close()
        conn.close()


if __name__ == "__main__":
    main()