import argparse
import importlib.util
import json
import sys
from pathlib import Path
from typing import Any

import numpy as np
from sentence_transformers import SentenceTransformer

BASE_DIR = Path(__file__).resolve().parent
WEEK10_DIR = BASE_DIR.parent

DAY67_VECTOR_SEARCH = WEEK10_DIR / "day67_vector_search" / "vector_search.py"
EXAMPLES_DIR = BASE_DIR / "examples"
REPORTS_DIR = BASE_DIR / "reports"


def load_module(module_name: str, path: Path):
    if not path.exists():
        raise FileNotFoundError(f"Required module not found: {path}")

    spec = importlib.util.spec_from_file_location(module_name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load module from: {path}")

    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def save_json(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def normalize_vectors(vectors: np.ndarray) -> np.ndarray:
    norms = np.linalg.norm(vectors, axis=1, keepdims=True)
    norms[norms == 0] = 1.0
    return vectors / norms


def build_query(alert: dict[str, Any]) -> str:
    metrics = alert.get("metrics_snapshot", {})
    logs = alert.get("log_evidence", [])

    lines = [
        f"alert_name: {alert.get('alert_name')}",
        f"service: {alert.get('service')}",
        f"severity: {alert.get('severity')}",
        f"description: {alert.get('description')}",
        f"candidate_services: {', '.join(alert.get('candidate_services', []))}",
        f"tags: {', '.join(alert.get('tags', []))}",
    ]

    for key, value in metrics.items():
        lines.append(f"metric {key}: {value}")

    for log in logs:
        lines.append(
            "log: "
            f"{log.get('service')} "
            f"{log.get('event')} "
            f"{log.get('message')} "
            f"{log.get('error_signature')}"
        )

    return "\n".join(lines)


def metadata_match(
    item: dict[str, Any],
    services: list[str],
    tags: list[str],
) -> bool:
    metadata = item.get("metadata", {})
    item_services = set(metadata.get("services", []))
    item_tags = set(metadata.get("tags", []))

    service_ok = not services or bool(item_services.intersection(services))
    tag_ok = not tags or bool(item_tags.intersection(tags))

    return service_ok and tag_ok


def rank_items(
    query: str,
    items: list[dict[str, Any]],
    model: SentenceTransformer,
    top_k: int,
) -> list[dict[str, Any]]:
    if not items:
        return []

    query_embedding = model.encode([query], show_progress_bar=False)
    query_embedding = normalize_vectors(np.asarray(query_embedding, dtype=np.float32))[
        0
    ]

    item_embeddings = np.asarray(
        [item["embedding"] for item in items],
        dtype=np.float32,
    )

    scores = item_embeddings @ query_embedding
    ranked_indices = np.argsort(scores)[::-1][:top_k]

    results = []

    for rank, item_index in enumerate(ranked_indices, start=1):
        item = items[int(item_index)]
        metadata = item.get("metadata", {})

        results.append(
            {
                "rank": rank,
                "score": float(scores[item_index]),
                "chunk_id": item.get("chunk_id"),
                "doc_id": metadata.get("doc_id"),
                "title": metadata.get("title"),
                "section": metadata.get("section"),
                "services": metadata.get("services", []),
                "tags": metadata.get("tags", []),
                "text": item.get("text", "")[:300],
            }
        )

    return results


def build_without_rag_agent(alert: dict[str, Any]) -> dict[str, Any]:
    return {
        "mode": "without_rag",
        "summary": (
            f"{alert.get('service')} triggered {alert.get('alert_name')}. "
            "The agent can only give generic troubleshooting advice."
        ),
        "limitations": [
            "No historical incident was retrieved.",
            "The answer cannot cite previous verified remediation.",
            "The diagnosis is more likely to be generic.",
        ],
        "generic_next_steps": [
            "Check service metrics.",
            "Check recent error logs.",
            "Check downstream dependencies.",
        ],
    }


def build_with_rag_agent(
    alert: dict[str, Any],
    hybrid_results: list[dict[str, Any]],
) -> dict[str, Any]:
    similar_incidents = []

    seen_docs = set()
    for item in hybrid_results:
        doc_id = item.get("doc_id")
        if not doc_id or doc_id in seen_docs:
            continue

        seen_docs.add(doc_id)
        similar_incidents.append(
            {
                "doc_id": doc_id,
                "title": item.get("title"),
                "score": item.get("score"),
                "matched_section": item.get("section"),
                "reason": (
                    "This incident matched the current alert after service/tag "
                    "pre-filtering and vector similarity ranking."
                ),
            }
        )

    return {
        "mode": "with_rag",
        "summary": (
            f"{alert.get('service')} triggered {alert.get('alert_name')}. "
            "The agent retrieved historical incidents before generating RCA."
        ),
        "similar_incidents": similar_incidents,
        "rag_value": [
            "Historical cases make the diagnosis citeable.",
            "Metadata filtering reduces cross-domain retrieval noise.",
            "Vector similarity finds semantically similar incidents even when wording differs.",
        ],
        "suggested_use": (
            "Inject these similar incidents into the final LLM prompt as historical references, "
            "but do not treat their service names, timestamps, or versions as current facts."
        ),
    }


def run_case(alert_path: Path, top_k: int, rebuild_index: bool) -> dict[str, Any]:
    day67 = load_module("day67_vector_search", DAY67_VECTOR_SEARCH)

    alert = load_json(alert_path)
    query = build_query(alert)

    index = day67.load_or_build_index(rebuild=rebuild_index)
    all_items = index.get("items", [])

    services = alert.get("candidate_services", [])
    tags = alert.get("tags", [])

    filtered_items = [
        item for item in all_items if metadata_match(item, services=services, tags=tags)
    ]

    model = SentenceTransformer(index["model"])

    pure_vector_results = rank_items(
        query=query,
        items=all_items,
        model=model,
        top_k=top_k,
    )

    hybrid_results = rank_items(
        query=query,
        items=filtered_items,
        model=model,
        top_k=top_k,
    )

    return {
        "case_file": alert_path.name,
        "query": query,
        "filters": {
            "services": services,
            "tags": tags,
        },
        "candidate_counts": {
            "pure_vector_total_chunks": len(all_items),
            "hybrid_after_metadata_filter": len(filtered_items),
        },
        "without_rag_agent": build_without_rag_agent(alert),
        "retrieval_comparison": {
            "pure_vector_top_k": pure_vector_results,
            "hybrid_top_k": hybrid_results,
        },
        "with_rag_agent": build_with_rag_agent(alert, hybrid_results),
    }


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(description="Day70 RAG week review demo.")
    parser.add_argument(
        "--case",
        type=Path,
        default=EXAMPLES_DIR / "01_db_timeout_alert.json",
    )
    parser.add_argument("--top-k", type=int, default=3)
    parser.add_argument("--rebuild-index", action="store_true")
    args = parser.parse_args()

    result = run_case(
        alert_path=args.case,
        top_k=args.top_k,
        rebuild_index=args.rebuild_index,
    )

    output_path = REPORTS_DIR / f"{args.case.stem}_rag_demo_report.json"
    save_json(output_path, result)

    print(json.dumps(result, ensure_ascii=False, indent=2))
    print(f"\nSaved report to: {output_path}")


if __name__ == "__main__":
    main()
