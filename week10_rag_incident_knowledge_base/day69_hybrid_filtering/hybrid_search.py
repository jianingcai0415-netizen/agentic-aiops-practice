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
RESULT_PATH = BASE_DIR / "filtered_search_results.json"


def load_module(module_name: str, path: Path):
    if not path.exists():
        raise FileNotFoundError(f"找不到模块文件: {path}")

    spec = importlib.util.spec_from_file_location(module_name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"无法加载模块: {path}")

    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def normalize_vectors(vectors: np.ndarray) -> np.ndarray:
    norms = np.linalg.norm(vectors, axis=1, keepdims=True)
    # numpy.linalg.norm 是 NumPy 库中用于计算范数（Norm）的函数， 默认计算的就是 L2 范数
    norms[norms == 0] = 1.0
    return vectors / norms


def has_any_service(metadata: dict[str, Any], services: list[str]) -> bool:
    if not services:
        return True

    case_services = set(metadata.get("services", []))
    return bool(case_services.intersection(set(services)))  # intersection求交集


def has_required_tags(
    metadata: dict[str, Any],
    tags: list[str],
    tag_mode: str,
) -> bool:
    if not tags:
        return True

    case_tags = set(metadata.get("tags", []))
    wanted_tags = set(tags)

    if tag_mode == "all":
        return wanted_tags.issubset(
            case_tags
        )  # issubset：判断一个集合是不是另一个集合的“子集”。

    return bool(case_tags.intersection(wanted_tags))


def filter_items(
    items: list[dict[str, Any]],
    services: list[str],
    tags: list[str],
    tag_mode: str,
) -> list[dict[str, Any]]:
    filtered = []

    for item in items:
        metadata = item.get("metadata", {})

        if not has_any_service(metadata, services):
            continue

        if not has_required_tags(metadata, tags, tag_mode):
            continue

        filtered.append(item)

    return filtered


def vector_rank(
    query_text: str,
    items: list[dict[str, Any]],
    model_name: str,
    top_k: int,
) -> list[dict[str, Any]]:
    if not items:
        return []

    model = SentenceTransformer(model_name)

    query_embedding = model.encode([query_text], show_progress_bar=False)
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
                "text": item.get("text"),
                "metadata": {
                    "doc_id": metadata.get("doc_id"),
                    "title": metadata.get("title"),
                    "services": metadata.get("services", []),
                    "tags": metadata.get("tags", []),
                    "section": metadata.get("section"),
                    "severity": metadata.get("severity"),
                },
            }
        )

    return results


def search_with_metadata_filter(
    query_text: str,
    services: list[str],
    tags: list[str],
    tag_mode: str,
    top_k: int,
    rebuild_index: bool,
) -> dict[str, Any]:
    day67 = load_module("day67_vector_search", DAY67_VECTOR_SEARCH)

    index = day67.load_or_build_index(rebuild=rebuild_index)
    all_items = index.get("items", [])

    filtered_items = filter_items(
        items=all_items,
        services=services,
        tags=tags,
        tag_mode=tag_mode,
    )

    results = vector_rank(
        query_text=query_text,
        items=filtered_items,
        model_name=index["model"],
        top_k=top_k,
    )

    return {
        "query": query_text,
        "filters": {
            "services": services,
            "tags": tags,
            "tag_mode": tag_mode,
        },
        "candidate_counts": {
            "total_chunks": len(all_items),
            "after_metadata_filter": len(filtered_items),
        },
        "results": results,
    }


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(
        description="Day69 hybrid retrieval: metadata pre-filter + vector search."
    )
    parser.add_argument(
        "--query",
        default="service_a 调用 service_b 发生 database timeout，p95 latency 升高",
    )
    parser.add_argument("--service", action="append", default=[])
    parser.add_argument("--tag", action="append", default=[])
    parser.add_argument(
        "--tag-mode",
        choices=["any", "all"],
        default="any",
        help="any 表示命中任意 tag；all 表示必须同时包含所有 tag。",
    )
    parser.add_argument("--top-k", type=int, default=3)
    parser.add_argument("--rebuild-index", action="store_true")
    args = parser.parse_args()

    output = search_with_metadata_filter(
        query_text=args.query,
        services=args.service,
        tags=args.tag,
        tag_mode=args.tag_mode,
        top_k=args.top_k,
        rebuild_index=args.rebuild_index,
    )

    RESULT_PATH.write_text(
        json.dumps(output, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    print(json.dumps(output, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
