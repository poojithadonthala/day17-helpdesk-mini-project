from google.genai import types
from src.config import client, EMBEDDING_MODEL


def embed_texts(texts, task_type):
    response = client.models.embed_content(
        model=EMBEDDING_MODEL,
        contents=texts,
        config=types.EmbedContentConfig(
            task_type=task_type
        )
    )

    return [item.values for item in response.embeddings]


def embed_documents(texts):
    return embed_texts(texts, "RETRIEVAL_DOCUMENT")


def embed_queries(texts):
    return embed_texts(texts, "RETRIEVAL_QUERY")