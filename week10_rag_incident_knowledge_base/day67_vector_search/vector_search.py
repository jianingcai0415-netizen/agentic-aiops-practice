import argparse
import json
import sys
from pathlib import Path
from typing import Any

import numpy as np
from sentence_transformers import SentenceTransformer

BASE_DIR = Path(__file__).resolve().parent
CHUNKS_PATH = BASE_DIR.parent / "day66_chunking" / "incident_chunks.json"
INDEX_PATH = BASE_DIR / "vector_index.json"
RESULT_PATH = BASE_DIR / "search_results.json"

MODEL_NAME = "paraphrase-multilingual-MiniLM-L12-v2"


def load_chunks() -> list[dict[str, Any]]:
    if not CHUNKS_PATH.exists():
        raise FileNotFoundError(
            f"找不到 {CHUNKS_PATH}，请先运行 day66 的 chunk_incidents.py"
        )

    data = json.loads(CHUNKS_PATH.read_text(encoding="utf-8"))
    chunks = data.get("chunks", [])

    # 如果你 day65 放了故意缺字段的 INC-106，这里会跳过它，避免污染 RAG 索引。
    valid_chunks = []
    for chunk in chunks:
        metadata = chunk.get("metadata", {})
        if not metadata.get("services") or not metadata.get("tags"):
            continue
        valid_chunks.append(chunk)

    return valid_chunks


def build_search_text(chunk: dict[str, Any]) -> str:
    metadata = chunk["metadata"]

    title = metadata.get("title", "")
    services = " ".join(metadata.get("services", []))
    tags = " ".join(metadata.get("tags", []))
    section = metadata.get("section", "")
    text = chunk.get("text", "")

    return (
        f"Title: {title}\n"
        f"Services: {services}\n"
        f"Tags: {tags}\n"
        f"Section: {section}\n"
        f"Content:\n{text}"
    )


def normalize_vectors(vectors: np.ndarray) -> np.ndarray:
    norms = np.linalg.norm(vectors, axis=1, keepdims=True)
    # axis=1说明按行向量进行归一化
    # keepdims=False（默认值）：计算后丢掉列的方向；keepdims=True：保留这个维度的结构
    norms[norms == 0] = 1.0
    return vectors / norms


def build_vector_index() -> dict[str, Any]:
    chunks = load_chunks()
    model = SentenceTransformer(MODEL_NAME)
    # SentenceTransformer 是一个来自 sentence-transformers 库的类。它的主要功能是将文本（如句子、段落）转换成固定长度的向量（即“嵌入”）
    # 这些向量是文本的数值化表示，语义上越相似的文本，其向量的几何距离就越近
    texts = [build_search_text(chunk) for chunk in chunks]
    embeddings = model.encode(texts, show_progress_bar=True)
    # .encode() 是 SentenceTransformer 模型的核心推理方法，它的任务只有一个：把人类语言（文本）变成计算机能计算的数字
    # normalize_embeddings=True：输出向量时，自动对每个向量做 L2 归一化
    # batch_size：控制每次送入模型处理的文本数量
    # show_progress_bar=True：在终端显示进度条，方便观察处理进度
    # truncate_dimensions=True：如果文本过长，自动截断到模型的最大输入长度
    embeddings = normalize_vectors(np.asarray(embeddings, dtype=np.float32))
    # np.asarray：将 embeddings 转换为 NumPy 数组
    # dtype=np.float32：强制使用 32 位浮点数
    # normalize_vectors：对每个向量进行归一化处理，使其长度为 1，这样可以方便后续的相似度计算；相当于上面normalize_embeddings=True

    index_items = []

    for chunk, search_text, embedding in zip(chunks, texts, embeddings):
        index_items.append(
            {
                "chunk_id": chunk["chunk_id"],
                "text": chunk["text"],
                "search_text": search_text,
                "metadata": chunk["metadata"],
                "embedding": embedding.tolist(),
                # embedding.tolist()：将 NumPy 向量（ndarray）转换为 Python 列表。因为 JSON 序列化不支持 NumPy 数组，必须转为普通 list
            }
        )

    index = {
        "model": MODEL_NAME,
        "chunk_count": len(index_items),
        "items": index_items,
    }

    INDEX_PATH.write_text(
        json.dumps(index, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    return index


def load_or_build_index(rebuild: bool = False) -> dict[str, Any]:
    if rebuild or not INDEX_PATH.exists():
        return build_vector_index()

    return json.loads(INDEX_PATH.read_text(encoding="utf-8"))


def search_similar_cases(
    query_text: str,
    top_k: int = 3,
    rebuild: bool = False,
) -> list[dict[str, Any]]:
    index = load_or_build_index(rebuild=rebuild)
    model = SentenceTransformer(index["model"])
    # SentenceTransformer：把任意长度的句子或段落，变成一个固定长度的“数字列表”（向量/嵌入）
    query_embedding = model.encode([query_text], show_progress_bar=False)
    query_embedding = normalize_vectors(np.asarray(query_embedding, dtype=np.float32))[
        0
    ]

    item_embeddings = np.asarray(
        [item["embedding"] for item in index["items"]],
        dtype=np.float32,
    )

    # 因为 query 和 chunk 向量都归一化了，点积就等价于余弦相似度。
    scores = item_embeddings @ query_embedding
    # @ 运算符：这是 Python 中的矩阵乘法运算符（等同于 np.matmul）

    ranked_indices = np.argsort(scores)[::-1][:top_k]

    results = []
    for rank, item_index in enumerate(ranked_indices, start=1):
        item = index["items"][int(item_index)]
        results.append(
            {
                "rank": rank,
                "score": float(scores[item_index]),
                "chunk_id": item["chunk_id"],
                "text": item["text"],
                "metadata": item["metadata"],
            }
        )

    return results


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--query",
        default="延迟升高 connection timeout",
        help="要检索的当前告警或日志描述",
    )
    parser.add_argument("--top-k", type=int, default=3)
    parser.add_argument(
        "--rebuild",
        action="store_true",
        help="重新生成 vector_index.json",
    )
    args = parser.parse_args()

    results = search_similar_cases(
        query_text=args.query,
        top_k=args.top_k,
        rebuild=args.rebuild,
    )

    output = {
        "query": args.query,
        "top_k": args.top_k,
        "results": results,
    }

    RESULT_PATH.write_text(
        json.dumps(output, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    print(json.dumps(output, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
