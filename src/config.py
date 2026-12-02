from pathlib import Path
from dotenv import load_dotenv
from google import genai
import os

RAG_ENV = Path.home() / "Documents" / "rag-v2-evaluation" / ".env"
load_dotenv(RAG_ENV)

API_KEY = os.getenv("GEMINI_API_KEY")

GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "gemini-embedding-001")

if not API_KEY:
    raise ValueError("GEMINI_API_KEY not found in the Day 13 .env file.")

client = genai.Client(api_key=API_KEY)
