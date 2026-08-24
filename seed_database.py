"""
Seeding script for: Customer Support Ticket Intelligence + AI Assistant
----------------------------------------------------------------------
What this does:
  1. Parses the 5 real .txt conversation files -> inserts into knowledge_base
  2. Seeds categories (from the real CSV's 5 issue types) and synthetic agents
  3. Generates synthetic customers + tickets, sampling category/sentiment/
     priority from the REAL distribution found in Historical_ticket_data.csv
     (not pure random -> keeps synthetic data grounded in real patterns)
  4. Populates ticket_analysis (sentiment_score) and ticket_events
     (status-change history per ticket) for every generated ticket

Run this on YOUR PC (not in Claude's sandbox) against your local Postgres.

Install first:
    pip install psycopg2-binary faker python-dotenv
"""

import os
import psycopg2
import random
from datetime import datetime, timedelta
from pathlib import Path
from faker import Faker
from dotenv import load_dotenv

fake = Faker()
random.seed(42)          # reproducible runs -- remove this line if you want fresh randomness each time
Faker.seed(42)

# ---------------------------------------------------------------------------
# 1. CONFIG -- loaded from .env (never commit .env to GitHub -- add it to .gitignore)
# ---------------------------------------------------------------------------
load_dotenv()  # reads the .env file sitting next to this script

DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "port": os.getenv("DB_PORT", "5432"),
    "dbname": os.getenv("DB_NAME", "support_ticket_intelligence"),
    "user": os.getenv("DB_USER", "postgres"),
    "password": os.getenv("DB_PASSWORD"),   # comes from .env -- never hardcoded
}

if not DB_CONFIG["password"]:
    raise ValueError(
        "DB_PASSWORD not found. Make sure a .env file exists next to this script "
        "with a line like: DB_PASSWORD=your_actual_password"
    )

# Folder where your 5 .txt files + the CSV live (adjust to your actual path)
DATA_FOLDER = Path(r"C:\Users\Rashi Verma\Desktop\ticket_support_intelligence")

NUM_CUSTOMERS = 3000
NUM_TICKETS = 6000

# Real category -> (dominant sentiment, dominant priority) pulled directly
# from Historical_ticket_data.csv. Used as the WEIGHTED default; each ticket
# still has a small chance of deviating, to avoid unrealistically clean data.
CATEGORY_PROFILE = {
    "Software Installation Failure":       {"sentiment": "Frustrated", "priority": "High"},
    "Network Connectivity Issue":          {"sentiment": "Confused",   "priority": "Medium"},
    "Device Compatibility Error":          {"sentiment": "Annoyed",    "priority": "urgent"},
    "Account Synchronization Bug":         {"sentiment": "Anxious",    "priority": "High"},
    "Payment Gateway Integration Failure": {"sentiment": "Urgent",     "priority": "urgent"},
}

ALL_SENTIMENTS = ["Frustrated", "Confused", "Annoyed", "Anxious", "Urgent", "Neutral", "Satisfied"]
ALL_PRIORITIES = ["low", "medium", "high", "urgent"]

# Maps qualitative sentiment labels -> numeric sentiment_score (-1.0 = very negative, +1.0 = very positive)
# This is the kind of mapping a real sentiment model would output; here we hand-craft it
# since we're using pre-labeled sentiment text rather than running an actual NLP model yet.
SENTIMENT_TO_SCORE = {
    "Frustrated": -0.7,
    "Annoyed":    -0.6,
    "Anxious":    -0.4,
    "Confused":   -0.3,
    "Urgent":     -0.5,
    "Neutral":     0.0,
    "Satisfied":   0.6,
}

TEAMS = ["billing", "technical", "general", "escalations"]
CHANNELS = ["email", "chat", "phone", "social_media"]
PLAN_TIERS = ["free", "premium", "enterprise"]  # must match the lowercase values in customers_plan_tier_check


def get_connection():
    return psycopg2.connect(**DB_CONFIG)


# ---------------------------------------------------------------------------
# 2. KNOWLEDGE BASE -- parse the 5 real .txt conversation files
# ---------------------------------------------------------------------------
def seed_knowledge_base(cur, category_name_to_id):
    txt_files = list(DATA_FOLDER.glob("*.txt"))
    if not txt_files:
        print(f"WARNING: no .txt files found in {DATA_FOLDER} -- check DATA_FOLDER path.")
        return

    for file_path in txt_files:
        content = file_path.read_text(encoding="utf-8")
        title = file_path.stem.replace("_", " ")   # filename without extension, used as article title

        # Match filename to a known category (e.g. "Account_Synchronization_Bug.txt" -> "Account Synchronization Bug")
        matched_category_id = None
        for cat_name, cat_id in category_name_to_id.items():
            if cat_name.lower() in title.lower():
                matched_category_id = cat_id
                break

        cur.execute(
            """
            INSERT INTO knowledge_base (title, content, category_id)
            VALUES (%s, %s, %s)
            """,
            (title, content, matched_category_id),
        )
    print(f"Inserted {len(txt_files)} knowledge_base articles.")


# ---------------------------------------------------------------------------
# 3. LOOKUP TABLES -- categories + agents
# ---------------------------------------------------------------------------
def seed_categories(cur):
    category_name_to_id = {}
    for cat_name in CATEGORY_PROFILE.keys():
        cur.execute(
            "INSERT INTO categories (category_name) VALUES (%s) RETURNING category_id",
            (cat_name,),
        )
        category_name_to_id[cat_name] = cur.fetchone()[0]
    print(f"Inserted {len(category_name_to_id)} categories.")
    return category_name_to_id


def seed_agents(cur, num_agents=25):
    agent_ids = []
    for _ in range(num_agents):
        cur.execute(
            """
            INSERT INTO agents (name, team, hire_date)
            VALUES (%s, %s, %s)
            RETURNING agent_id
            """,
            (fake.name(), random.choice(TEAMS), fake.date_between(start_date="-4y", end_date="-1m")),
        )
        agent_ids.append(cur.fetchone()[0])
    print(f"Inserted {len(agent_ids)} agents.")
    return agent_ids


# ---------------------------------------------------------------------------
# 4. CUSTOMERS
# ---------------------------------------------------------------------------
def seed_customers(cur, num_customers):
    customer_ids = []
    for _ in range(num_customers):
        cur.execute(
            """
            INSERT INTO customers (name, email, plan_tier, signup_date)
            VALUES (%s, %s, %s, %s)
            RETURNING customer_id
            """,
            (
                fake.name(),
                fake.unique.email(),
                random.choice(PLAN_TIERS),
                fake.date_between(start_date="-3y", end_date="-1w"),
            ),
        )
        customer_ids.append(cur.fetchone()[0])
    print(f"Inserted {len(customer_ids)} customers.")
    return customer_ids


# ---------------------------------------------------------------------------
# 5. TICKETS + TICKET_ANALYSIS + TICKET_EVENTS
# ---------------------------------------------------------------------------
def pick_sentiment_and_priority(category_name):
    """
    80% of the time: use the dominant sentiment/priority for this category
    (matches the real pattern from Historical_ticket_data.csv).
    20% of the time: pick something else at random, to avoid unrealistically
    clean 1-to-1 category->sentiment mapping across 6000 rows.
    """
    profile = CATEGORY_PROFILE[category_name]
    if random.random() < 0.8:
        return profile["sentiment"], profile["priority"].lower()
    else:
        return random.choice(ALL_SENTIMENTS), random.choice(ALL_PRIORITIES)


def seed_tickets(cur, customer_ids, agent_ids, category_name_to_id, num_tickets):
    category_names = list(category_name_to_id.keys())
    status_choices = ["open", "in_progress", "resolved", "closed"]
    # weight resolved/closed higher, since a real backlog is mostly historical + some open
    status_weights = [0.15, 0.15, 0.35, 0.35]

    ticket_ids = []
    for _ in range(num_tickets):
        category_name = random.choice(category_names)
        category_id = category_name_to_id[category_name]
        sentiment, priority = pick_sentiment_and_priority(category_name)

        created_at = fake.date_time_between(start_date="-1y", end_date="now")
        status = random.choices(status_choices, weights=status_weights, k=1)[0]

        resolved_at = None
        updated_at = created_at
        if status in ("resolved", "closed"):
            resolved_at = created_at + timedelta(hours=random.randint(1, 96))
            updated_at = resolved_at

        cur.execute(
            """
            INSERT INTO tickets
                (customer_id, agent_id, category_id, subject, description,
                 status, priority, created_at, updated_at, resolved_at, channel)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            RETURNING ticket_id
            """,
            (
                random.choice(customer_ids),
                random.choice(agent_ids),
                category_id,
                f"{category_name} - {fake.bs()}",         # short synthetic subject line
                fake.paragraph(nb_sentences=3),             # synthetic description text
                status,
                priority,
                created_at,
                updated_at,
                resolved_at,
                random.choice(CHANNELS),
            ),
        )
        ticket_id = cur.fetchone()[0]
        ticket_ids.append(ticket_id)

        # --- ticket_analysis: one sentiment_score per ticket ---
        base_score = SENTIMENT_TO_SCORE.get(sentiment, 0.0)
        noisy_score = round(max(-1.0, min(1.0, base_score + random.uniform(-0.15, 0.15))), 3)
        cur.execute(
            "INSERT INTO ticket_analysis (ticket_id, sentiment_score) VALUES (%s, %s)",
            (ticket_id, noisy_score),
        )

        # --- ticket_events: realistic status-change history ---
        seed_ticket_events(cur, ticket_id, status, created_at, resolved_at)

    print(f"Inserted {len(ticket_ids)} tickets (+ matching ticket_analysis and ticket_events rows).")
    return ticket_ids


def seed_ticket_events(cur, ticket_id, final_status, created_at, resolved_at):
    """
    Builds a plausible event trail:
      created -> (assigned) -> in_progress -> resolved/closed (if applicable)
    Timestamps are spread between created_at and resolved_at (or now, if still open).
    """
    events = [("created", None, "open", created_at, "system")]

    if final_status in ("in_progress", "resolved", "closed"):
        t = created_at + timedelta(minutes=random.randint(5, 120))
        events.append(("status_change", "open", "in_progress", t, "agent"))

    if final_status in ("resolved", "closed") and resolved_at:
        t = resolved_at - timedelta(minutes=random.randint(5, 60))
        events.append(("status_change", "in_progress", final_status, t, "agent"))

    for event_type, old_val, new_val, event_time, actor in events:
        cur.execute(
            """
            INSERT INTO ticket_events (ticket_id, event_type, event_time, old_value, new_value, actor)
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            (ticket_id, event_type, event_time, old_val, new_val, actor),
        )


# ---------------------------------------------------------------------------
# MAIN
# ---------------------------------------------------------------------------
def main():
    conn = get_connection()
    cur = conn.cursor()
    try:
        category_name_to_id = seed_categories(cur)
        seed_knowledge_base(cur, category_name_to_id)
        agent_ids = seed_agents(cur, num_agents=25)
        customer_ids = seed_customers(cur, NUM_CUSTOMERS)
        seed_tickets(cur, customer_ids, agent_ids, category_name_to_id, NUM_TICKETS)

        conn.commit()
        print("\nAll done. Changes committed.")
    except Exception as e:
        conn.rollback()
        print(f"\nERROR -- rolled back all changes. Nothing was partially inserted.\nDetails: {e}")
        raise
    finally:
        cur.close()
        conn.close()


if __name__ == "__main__":
    main()