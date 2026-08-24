# Customer Support Ticket Intelligence + AI Assistant

An end-to-end data project simulating a company's support ticket ecosystem — SQL data modeling, NLP analysis, cloud storage concepts, a Power BI analytics dashboard, and a working RAG-based AI assistant.

## Business Problem

A company's support team is drowning in tickets. Leadership wants two things: faster resolution times, and visibility into what's actually frustrating customers. This project builds the full data pipeline and analytics layer to answer both.

## Tech Stack

`PostgreSQL` `Python` `psycopg2` `Faker` `NLTK` `scikit-learn` `LangChain` `FAISS` `Groq API` `Power BI` `DAX` `moto` `DuckDB`

## Architecture

```
Support Tickets → PostgreSQL (normalized schema, indexes, views, triggers)
                       │
        ┌──────────────┼──────────────┐
        ▼              ▼              ▼
   SQL Analysis    NLP Pipeline    Power BI
                   (TF-IDF,        (live-connected
                   VADER, LDA,     dashboard,
                   classifier)     DAX measures)
        │
        ▼
  Knowledge Base → Embeddings → FAISS → RAG Assistant (Groq LLM)
```

---

## 1. Database (PostgreSQL)

7-table schema normalized to 3NF: `customers`, `agents`, `categories`, `tickets`, `ticket_analysis`, `ticket_events`, `knowledge_base`.

- **Indexing**: Composite index `(status, created_at)` reduced a filtered dashboard query from a full sequential scan to an `Index Scan Backward`, cutting execution time ~5x (verified with `EXPLAIN ANALYZE`, not assumed).
- **Views**: 14 views feeding the BI layer directly — dashboards never query raw tables.
- **Triggers**: automatic `updated_at` timestamping + automatic status-change audit logging into `ticket_events`.
- **Transactions**: atomicity verified directly — a multi-statement `BEGIN`/`ROLLBACK` block confirmed a "successful" update was fully reverted when a later statement violated a `CHECK` constraint.
- **Data**: 3,000 customers, 25 agents, 6,000 tickets, seeded via Python (`seed_database.py`), grounded in real category/sentiment/priority distributions from a Kaggle reference dataset rather than pure randomization.

## 2. NLP Pipeline

Preprocessing (tokenize → clean → lemmatize) → TF-IDF vectorization → VADER sentiment → LDA topic modeling → supervised category classification (Logistic Regression).

**Key honest findings:**
- VADER sentiment correlated weakly (r ≈ 0.11) with ground-truth labels — lexicon-based scoring struggles with flat, factual technical complaint language.
- LDA on a small document set produced noisy, undifferentiated topics — a documented corpus-size limitation, not an implementation error.
- The classifier hit 100% accuracy, flagged explicitly as a synthetic-data artifact (templated descriptions), not a claim of real-world model performance.

## 3. Cloud Concepts (AWS S3 + Athena — simulated)

Implemented using industry-legitimate local tools rather than a billed AWS account: `moto` for S3 (same `boto3` code real test suites use), `DuckDB` for Athena-style schema-on-read SQL directly against exported CSVs. Explicitly documented as simulation.

## 4. Power BI Dashboard

Four pages — Overview, Agent & Team Performance, Trends & Backlog, Customer Insights — live-connected to PostgreSQL, built with real DAX measures (not implicit drag-and-drop aggregations). Example:

```dax
Agent With Max Resolution =
CALCULATE(
    MAX('public agent_resolution_performance'[name]),
    'public agent_resolution_performance'[resolution_time] =
        MAX('public agent_resolution_performance'[resolution_time])
)
```

**Key finding**: resolution time shows no meaningful variation by customer plan tier (~48-49 hrs across Free/Premium/Enterprise) — service speed is not currently tied to account value in this data.

## 5. RAG Assistant (LangChain + FAISS + Groq)

Retrieval-augmented pipeline over 5 real support conversation transcripts.

**Debugging story**: initial retrieval consistently ranked an irrelevant document above the correct match, regardless of query wording. Diagnosed the cause — shared metadata headers (`Conversation ID`, `Category`, etc.) were diluting the embedding signal across all documents. Stripping headers before embedding immediately fixed retrieval ranking.

**Pipeline**: documents loaded → embedded (`sentence-transformers/all-MiniLM-L6-v2`, local) → stored in FAISS → top-k retrieval → grounded prompt → generation via Groq's free-tier LLM API.

```python
retrieved_docs = vector_store.similarity_search(query, k=2)
context_text = "\n\n".join(doc.page_content for doc in retrieved_docs)
prompt = f"Answer using ONLY the context below...\n\nContext:\n{context_text}\n\nQuestion: {query}"
response = llm.invoke(prompt)
```

---

## Project Structure

```
├── seed_database.py           # schema + synthetic data generation
├── rag.py                      # RAG pipeline (retrieval + generation)
├── .env / .gitignore           # credentials (not committed)
├── notebooks/                  # NLP + AWS-simulation exploration
├── sql/                        # DDL, views, triggers
└── ticket_intelligence_dashboard.pbix
```

## Setup

```bash
python -m venv venv
pip install -r requirements.txt
# add DB credentials + GROQ_API_KEY to .env
python seed_database.py
python rag.py
```

## Learning Sources

- Use The Index, Luke! — indexing fundamentals
- PostgreSQL official docs — EXPLAIN, triggers, transactions
- LangChain official documentation — RAG pipeline construction
- Microsoft Learn — Power BI / DAX
- AWS Cloud Practitioner Essentials — S3 / Athena concepts

## Author

Rashi Verma — B.Sc. Computer Science, Miranda House, University of Delhi
[GitHub](https://github.com/rashi-ops) · [LinkedIn](https://linkedin.com/in/rashi-verma-69082933b)
