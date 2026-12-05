import math
import os
import re
from pathlib import Path

from dotenv import load_dotenv
from langchain_openai import OpenAIEmbeddings

load_dotenv()


POLICY_PATH = Path(__file__).parent / "knowledge" / "store_policies.md"


class PolicyRAGStore:
    def __init__(self, md_path: Path = POLICY_PATH) -> None:
        self.md_path = md_path
        self.chunks: list[tuple[str, str]] = []
        self.embeddings: list[list[float]] | None = None
        self._embedding_failed = False
        self._load_chunks()

    def _load_chunks(self):
        if not self.md_path.exists():
            self.chunks = []
            return
        raw = self.md_path.read_text(encoding="utf-8")
        sections = re.split(r"(?=^##\s)", raw, flags=re.MULTILINE)
        parsed = []
        for sec in sections:
            sec = sec.strip()
            if not sec or sec.startswith("# "):
                continue
            lines = sec.splitlines()
            title = lines[0].lstrip("#").strip()
            parsed.append((title, sec))
        self.chunks = parsed

    def _get_embedder(self) -> OpenAIEmbeddings:
        return OpenAIEmbeddings(
            model=os.getenv("EMBEDDING_MODEL", "openai/text-embedding-3-small"),
            api_key=os.getenv("LLM_API_KEY"),
            base_url=os.getenv("LLM_BASE_URL"),
        )

    @staticmethod
    def _cosine_similarity(a: list[float], b: list[float]) -> float:
        dot = sum(x * y for x, y in zip(a, b))
        norm_a = math.sqrt(sum(x * x for x in a))
        norm_b = math.sqrt(sum(y * y for y in b))
        if norm_a == 0 or norm_b == 0:
            return 0.0
        return dot / (norm_a * norm_b)

    def _bm25_search(self, query: str, top_k: int = 2) -> list[tuple[str, str]]:
        tokenize = lambda text: re.findall(r"[a-z0-9]+", text.lower())
        q_tokens = tokenize(query)
        if not q_tokens or not self.chunks:
            return self.chunks[:top_k]

        doc_tokens = [tokenize(text) for _, text in self.chunks]
        avg_dl = sum(len(d) for d in doc_tokens) / len(doc_tokens)
        n_docs = len(doc_tokens)
        k1, b = 1.5, 0.75

        scored = []
        for idx, tokens in enumerate(doc_tokens):
            score = 0.0
            dl = len(tokens)
            for term in set(q_tokens):
                tf = tokens.count(term)
                if tf == 0:
                    continue
                df = sum(1 for d in doc_tokens if term in d)
                idf = math.log((n_docs - df + 0.5) / (df + 0.5) + 1.0)
                denom = tf + k1 * (1 - b + b * (dl / avg_dl))
                score += idf * ((tf * (k1 + 1)) / denom)
            scored.append((score, self.chunks[idx]))

        scored.sort(key=lambda x: x[0], reverse=True)
        top = [chunk for score, chunk in scored[:top_k] if score > 0]
        return top if top else self.chunks[:top_k]

    def retrieve(self, query: str, top_k: int = 2) -> str:
        if not self.chunks:
            return "Store policy document is currently unavailable."

        # Try semantic vector search first; gracefully fall back to BM25
        if not self._embedding_failed:
            try:
                embedder = self._get_embedder()
                if self.embeddings is None:
                    self.embeddings = embedder.embed_documents(
                        [text for _, text in self.chunks]
                    )
                q_vec = embedder.embed_query(query)
                scored = [
                    (self._cosine_similarity(q_vec, doc_vec), chunk)
                    for doc_vec, chunk in zip(self.embeddings, self.chunks)
                ]
                scored.sort(key=lambda x: x[0], reverse=True)
                selected = [chunk for _, chunk in scored[:top_k]]
                return "\n\n---\n\n".join(text for _, text in selected)
            except Exception:
                self._embedding_failed = True

        selected = self._bm25_search(query, top_k=top_k)
        return "\n\n---\n\n".join(text for _, text in selected)


policy_rag_store = PolicyRAGStore()
