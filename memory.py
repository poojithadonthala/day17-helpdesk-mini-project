import os
import uuid
from pathlib import Path

import chromadb
from dotenv import load_dotenv
from google import genai

# Load the existing project API key.
PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")

API_KEY = os.getenv("GEMINI_API_KEY")
if not API_KEY:
    raise RuntimeError("GEMINI_API_KEY not found in the project .env file.")

client = genai.Client(api_key=API_KEY)

SUMMARY_MODEL = "gemini-3.5-flash-lite"
EMBEDDING_MODEL = "gemini-embedding-001"

# Persistent storage: facts remain available after the program exits.
DB_PATH = Path(__file__).resolve().parent / "memory_store"
chroma_client = chromadb.PersistentClient(path=str(DB_PATH))

memory_collection = chroma_client.get_or_create_collection(
    name="agent_long_term_memory",
    metadata={"hnsw:space": "cosine"}
)


def embed_text(text, task_type):
    """Convert text into a Gemini embedding vector."""
    response = client.models.embed_content(
        model=EMBEDDING_MODEL,
        contents=text,
        config={"task_type": task_type}
    )
    return response.embeddings[0].values


def remember_fact(fact, category="general"):
    """Save a useful fact in persistent long-term memory."""
    if not fact.strip():
        raise ValueError("Memory fact cannot be empty.")

    memory_id = str(uuid.uuid4())

    memory_collection.add(
        ids=[memory_id],
        documents=[fact],
        embeddings=[embed_text(fact, "RETRIEVAL_DOCUMENT")],
        metadatas=[{"category": category}]
    )

    return memory_id


def recall_facts(query, limit=3):
    """Retrieve relevant saved facts using semantic similarity."""
    if not query.strip() or memory_collection.count() == 0:
        return []

    count = min(limit, memory_collection.count())

    results = memory_collection.query(
        query_embeddings=[embed_text(query, "RETRIEVAL_QUERY")],
        n_results=count
    )

    memories = []
    for document, metadata, distance in zip(
        results["documents"][0],
        results["metadatas"][0],
        results["distances"][0]
    ):
        memories.append({
            "fact": document,
            "category": metadata.get("category", "general"),
            "distance": round(distance, 4)
        })

    return memories


def update_summary(existing_summary, older_messages):
    """Compact older conversation messages into a running summary."""
    if not older_messages:
        return existing_summary

    conversation = "\n".join(
        f'{message["role"]}: {message["content"]}'
        for message in older_messages
    )

    prompt = f"""
Create a concise running memory summary for an IT support agent.

Preserve important user facts, preferences, unresolved issues,
decisions, and relevant ticket details. Do not invent information.
Remove repetition and irrelevant conversation.

Previous summary:
{existing_summary or "None"}

Older conversation:
{conversation}

Return only the updated summary.
"""

    response = client.models.generate_content(
        model=SUMMARY_MODEL,
        contents=prompt
    )

    return response.text.strip()


def compact_history(history, summary="", keep_last_turns=4):
    """Summarize older messages and retain the latest conversation turns."""
    keep_count = keep_last_turns * 2

    if len(history) <= keep_count:
        return summary, history

    older_messages = history[:-keep_count]
    recent_messages = history[-keep_count:]

    updated_summary = update_summary(summary, older_messages)

    return updated_summary, recent_messages


def format_memory_context(summary, memories):
    """Prepare recalled information for the agent prompt."""
    sections = []

    if summary:
        sections.append("Conversation summary:\n" + summary)

    if memories:
        facts = "\n".join(
            f'- {item["fact"]} (category: {item["category"]})'
            for item in memories
        )
        sections.append("Relevant long-term memories:\n" + facts)

    return "\n\n".join(sections)


