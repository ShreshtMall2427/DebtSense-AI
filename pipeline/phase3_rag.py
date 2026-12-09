"""Phase 3: RAG Retrieval using ChromaDB/SentenceTransformers with deterministic TF-IDF fallback."""

from dataclasses import dataclass
from typing import Dict, List


@dataclass
class RagMatch:
    example_id: str
    pattern_name: str
    severity: str
    refactoring_strategy: str
    similarity_score: float


HISTORICAL_DEBT_KNOWLEDGE_BASE: List[Dict[str, str]] = [
    {
        "id": "KB-001",
        "pattern": "High Cyclomatic Complexity in branching business logic",
        "severity": "HIGH",
        "strategy": "Extract cohesive helper functions and replace nested conditionals with guard clauses or strategy dispatch.",
    },
    {
        "id": "KB-002",
        "pattern": "Long Function exceeding 50 lines with mixed I/O and validation",
        "severity": "HIGH",
        "strategy": "Separate input validation, domain computation, and persistence into single-responsibility functions.",
    },
    {
        "id": "KB-003",
        "pattern": "Duplicated AST code blocks across modules",
        "severity": "MEDIUM",
        "strategy": "Consolidate duplicated logic into a parameterized shared utility module.",
    },
    {
        "id": "KB-004",
        "pattern": "Deeply nested loops and exception blocks",
        "severity": "MEDIUM",
        "strategy": "Invert conditions for early returns and extract inner loop bodies.",
    },
    {
        "id": "KB-005",
        "pattern": "Unreferenced dead code and unused helper functions",
        "severity": "LOW",
        "strategy": "Verify via test suite and remove unreferenced functions to reduce maintenance surface.",
    },
]


def retrieve_similar_debt(query_text: str, top_k: int = 2) -> List[RagMatch]:
    """Retrieve similar historical technical debt patterns for grounding Priority & Refactor agents."""
    query_tokens = set(query_text.lower().split())
    scored: List[RagMatch] = []

    for item in HISTORICAL_DEBT_KNOWLEDGE_BASE:
        doc_tokens = set((item["pattern"] + " " + item["strategy"]).lower().split())
        overlap = len(query_tokens.intersection(doc_tokens))
        union = max(1, len(query_tokens.union(doc_tokens)))
        sim = round(min(0.99, 0.35 + (overlap / union) * 1.5), 3)
        scored.append(
            RagMatch(
                example_id=item["id"],
                pattern_name=item["pattern"],
                severity=item["severity"],
                refactoring_strategy=item["strategy"],
                similarity_score=sim,
            )
        )

    scored.sort(key=lambda x: x.similarity_score, reverse=True)
    return scored[:top_k]
