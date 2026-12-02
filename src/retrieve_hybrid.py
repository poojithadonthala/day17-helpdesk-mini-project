
import re
import chromadb
from rank_bm25 import BM25Okapi

from src.chunking_v2 import load_and_chunk
from src.embeddings import embed_queries

DB_PATH = "storage/chroma_v2"
COLLECTION_NAME = "rag_v2_paragraph"
RRF_K = 60


def tokenize(text):
    return re.findall(r"\b[a-z0-9]+\b", text.lower())


# Build the BM25 index from the same RAG v2 chunks.
all_chunks = []

for filename in ["hr_policy.md", "it_policy.md"]:
    all_chunks.extend(
        load_and_chunk(f"data/{filename}", filename)
    )

corpus_tokens = [
    tokenize(chunk["text"]) for chunk in all_chunks
]

bm25 = BM25Okapi(corpus_tokens)

chunks_by_id = {
    chunk["id"]: chunk for chunk in all_chunks
}


def retrieve(question, top_k=3):
    db = chromadb.PersistentClient(path=DB_PATH)
    collection = db.get_collection(COLLECTION_NAME)

    candidate_k = min(10, collection.count())

    # 1. Vector search
    query_embedding = embed_queries([question])[0]

    vector_results = collection.query(
        query_embeddings=[query_embedding],
        n_results=candidate_k
    )

    vector_ids = vector_results["ids"][0]
    vector_distances = vector_results["distances"][0]

    vector_ranks = {
        chunk_id: rank
        for rank, chunk_id in enumerate(vector_ids, 1)
    }

    distance_by_id = dict(zip(vector_ids, vector_distances))

    # 2. BM25 keyword search
    keyword_scores = bm25.get_scores(tokenize(question))

    keyword_indices = sorted(
        range(len(keyword_scores)),
        key=lambda i: keyword_scores[i],
        reverse=True
    )[:candidate_k]

    keyword_ids = [
        all_chunks[i]["id"] for i in keyword_indices
    ]

    keyword_ranks = {
        chunk_id: rank
        for rank, chunk_id in enumerate(keyword_ids, 1)
    }

    # 3. Reciprocal Rank Fusion
    candidate_ids = set(vector_ids) | set(keyword_ids)

    fused_results = []

    for chunk_id in candidate_ids:
        score = (
            1 / (RRF_K + vector_ranks[chunk_id])
            if chunk_id in vector_ranks else 0
        )

        score += (
            1 / (RRF_K + keyword_ranks[chunk_id])
            if chunk_id in keyword_ranks else 0
        )

        chunk = chunks_by_id[chunk_id]

        fused_results.append({
            "id": chunk_id,
            "text": chunk["text"],
            "source": chunk["source"],
            "section_id": chunk["section_id"],
            "distance": distance_by_id.get(chunk_id),
            "vector_rank": vector_ranks.get(chunk_id),
            "bm25_rank": keyword_ranks.get(chunk_id),
            "rrf_score": score
        })

    fused_results.sort(
        key=lambda item: item["rrf_score"],
        reverse=True
    )

    return fused_results[:top_k]


if __name__ == "__main__":
    questions = [
        "How many unused casual leaves can be carried forward?",
        "What is the minimum password length required?",
        "What should employees do when they receive a suspicious email attachment?"
    ]

    for question in questions:
        print("\nQUESTION:", question)

        for rank, result in enumerate(retrieve(question), 1):
            print(f"\nRank {rank}")
            print("Chunk:", result["id"])
            print("Section:", result["section_id"])
            print("Vector rank:", result["vector_rank"])
            print("BM25 rank:", result["bm25_rank"])
            print("RRF score:", round(result["rrf_score"], 5))
            print("Text:", result["text"])
