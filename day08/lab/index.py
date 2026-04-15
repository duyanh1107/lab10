"""
index.py - Day 08 local indexing pipeline.

This implementation keeps the lab runnable without external APIs by:
- parsing document metadata from the text files
- chunking by section/paragraph with overlap
- generating lightweight local embeddings
- storing a JSON index that later steps can reuse
"""

import json
import math
import re
import sys
from pathlib import Path
from typing import Any, Dict, List

from dotenv import load_dotenv

load_dotenv()
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

DOCS_DIR = Path(__file__).parent / "data" / "docs"
CHROMA_DB_DIR = Path(__file__).parent / "chroma_db"
LOCAL_INDEX_PATH = CHROMA_DB_DIR / "rag_lab_index.json"

CHUNK_SIZE = 400
CHUNK_OVERLAP = 80


def preprocess_document(raw_text: str, filepath: str) -> Dict[str, Any]:
    lines = raw_text.strip().splitlines()
    metadata = {
        "source": filepath,
        "section": "",
        "department": "unknown",
        "effective_date": "unknown",
        "access": "internal",
    }
    content_lines: List[str] = []
    header_done = False

    for line in lines:
        stripped = line.strip()
        if not header_done:
            if stripped.startswith("Source:"):
                metadata["source"] = stripped.replace("Source:", "", 1).strip()
            elif stripped.startswith("Department:"):
                metadata["department"] = stripped.replace("Department:", "", 1).strip()
            elif stripped.startswith("Effective Date:"):
                metadata["effective_date"] = stripped.replace("Effective Date:", "", 1).strip()
            elif stripped.startswith("Access:"):
                metadata["access"] = stripped.replace("Access:", "", 1).strip()
            elif stripped.startswith("==="):
                header_done = True
                content_lines.append(stripped)
            elif not stripped or stripped.isupper():
                continue
        else:
            content_lines.append(line.rstrip())

    cleaned_text = "\n".join(content_lines)
    cleaned_text = re.sub(r"\n{3,}", "\n\n", cleaned_text)
    cleaned_text = re.sub(r"[ \t]+", " ", cleaned_text)
    return {"text": cleaned_text.strip(), "metadata": metadata}


def chunk_document(doc: Dict[str, Any]) -> List[Dict[str, Any]]:
    text = doc["text"]
    base_metadata = doc["metadata"].copy()
    chunks: List[Dict[str, Any]] = []
    sections = re.split(r"(===.*?===)", text)

    current_section = "General"
    current_text = ""
    for part in sections:
        if re.fullmatch(r"===.*?===", part or ""):
            if current_text.strip():
                chunks.extend(
                    _split_by_size(
                        current_text.strip(),
                        base_metadata=base_metadata,
                        section=current_section,
                    )
                )
            current_section = part.strip("= ").strip()
            current_text = ""
        else:
            current_text += part

    if current_text.strip():
        chunks.extend(
            _split_by_size(
                current_text.strip(),
                base_metadata=base_metadata,
                section=current_section,
            )
        )
    return chunks


def _split_by_size(
    text: str,
    base_metadata: Dict[str, Any],
    section: str,
    chunk_chars: int = CHUNK_SIZE * 4,
    overlap_chars: int = CHUNK_OVERLAP * 4,
) -> List[Dict[str, Any]]:
    if len(text) <= chunk_chars:
        return [{"text": text, "metadata": {**base_metadata, "section": section}}]

    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
    chunks: List[Dict[str, Any]] = []
    current = ""

    for paragraph in paragraphs:
        candidate = f"{current}\n\n{paragraph}".strip() if current else paragraph
        if len(candidate) <= chunk_chars:
            current = candidate
            continue

        if current:
            chunks.append({"text": current, "metadata": {**base_metadata, "section": section}})
            overlap = current[-overlap_chars:].strip()
            current = f"{overlap}\n\n{paragraph}".strip() if overlap else paragraph
            continue

        start = 0
        while start < len(paragraph):
            end = min(start + chunk_chars, len(paragraph))
            boundary = max(
                paragraph.rfind("\n", start, end),
                paragraph.rfind(". ", start, end),
                paragraph.rfind("; ", start, end),
            )
            if boundary > start + int(chunk_chars * 0.6):
                end = boundary + 1
            piece = paragraph[start:end].strip()
            if piece:
                chunks.append({"text": piece, "metadata": {**base_metadata, "section": section}})
            if end >= len(paragraph):
                break
            start = max(end - overlap_chars, start + 1)
        current = ""

    if current:
        chunks.append({"text": current, "metadata": {**base_metadata, "section": section}})
    return chunks


def get_embedding(text: str) -> List[float]:
    tokens = re.findall(r"\w+", text.lower())
    if not tokens:
        return [0.0] * 16

    vector = [0.0] * 16
    for token in tokens:
        vector[hash(token) % len(vector)] += 1.0
    norm = math.sqrt(sum(v * v for v in vector)) or 1.0
    return [round(v / norm, 6) for v in vector]


def build_index(docs_dir: Path = DOCS_DIR, db_dir: Path = CHROMA_DB_DIR) -> None:
    print(f"Building index from: {docs_dir}")
    db_dir.mkdir(parents=True, exist_ok=True)

    payload: List[Dict[str, Any]] = []
    total_chunks = 0
    doc_files = sorted(docs_dir.glob("*.txt"))
    if not doc_files:
        print(f"No .txt files found in {docs_dir}")
        return

    for filepath in doc_files:
        raw_text = filepath.read_text(encoding="utf-8")
        doc = preprocess_document(raw_text, filepath.name)
        chunks = chunk_document(doc)
        for i, chunk in enumerate(chunks):
            payload.append(
                {
                    "id": f"{filepath.stem}_{i}",
                    "text": chunk["text"],
                    "metadata": chunk["metadata"],
                    "embedding": get_embedding(chunk["text"]),
                }
            )
        total_chunks += len(chunks)
        print(f"  {filepath.name}: {len(chunks)} chunks")

    LOCAL_INDEX_PATH.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"Indexed {total_chunks} chunks")
    print(f"Saved local index -> {LOCAL_INDEX_PATH}")


def list_chunks(db_dir: Path = CHROMA_DB_DIR, n: int = 5) -> None:
    try:
        payload = json.loads((db_dir / "rag_lab_index.json").read_text(encoding="utf-8"))
    except Exception as exc:
        print(f"Error reading index: {exc}")
        print("Run build_index() first.")
        return

    print(f"\n=== Top {n} chunks ===\n")
    for i, item in enumerate(payload[:n], 1):
        meta = item["metadata"]
        print(f"[Chunk {i}]")
        print(f"  Source: {meta.get('source', 'N/A')}")
        print(f"  Section: {meta.get('section', 'N/A')}")
        print(f"  Effective Date: {meta.get('effective_date', 'N/A')}")
        print(f"  Text preview: {item['text'][:120]}...")
        print()


def inspect_metadata_coverage(db_dir: Path = CHROMA_DB_DIR) -> None:
    try:
        payload = json.loads((db_dir / "rag_lab_index.json").read_text(encoding="utf-8"))
    except Exception as exc:
        print(f"Error: {exc}. Run build_index() first.")
        return

    departments: Dict[str, int] = {}
    missing_date = 0
    for item in payload:
        meta = item["metadata"]
        dept = meta.get("department", "unknown")
        departments[dept] = departments.get(dept, 0) + 1
        if meta.get("effective_date") in ("unknown", "", None):
            missing_date += 1

    print(f"\nTotal chunks: {len(payload)}")
    print("Department coverage:")
    for dept, count in sorted(departments.items()):
        print(f"  {dept}: {count}")
    print(f"Chunks missing effective_date: {missing_date}")


if __name__ == "__main__":
    print("=" * 60)
    print("Sprint 1: Build RAG Index")
    print("=" * 60)
    build_index()
    list_chunks()
    inspect_metadata_coverage()
