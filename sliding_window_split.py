"""Sliding window splitter for Chinese and English policy PDFs.

Outputs a CSV with columns:
- chunk_id: sequential id
- source_file: original pdf filename
- start_index: start index of window (char index for Chinese, word index for English)
- end_index: end index (exclusive)
- text: window text
"""

from __future__ import annotations

import argparse
import csv
from pathlib import Path
from typing import Iterable, List

import pdfplumber


def read_pdf_text(pdf_path: Path) -> str:
    text_chunks: List[str] = []
    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text() or ""
            if page_text:
                text_chunks.append(page_text)
    return "\n".join(text_chunks)


def clean_chinese_text(text: str) -> str:
    text = text.replace("\u3000", " ")
    text = " ".join(text.split())
    return text


def clean_english_text(text: str) -> str:
    text = " ".join(text.split())
    return text


def sliding_window_chars(text: str, window_size: int, step_size: int) -> Iterable[tuple[int, int, str]]:
    text_len = len(text)
    if text_len == 0:
        return
    for start in range(0, max(text_len - window_size + 1, 1), step_size):
        end = min(start + window_size, text_len)
        yield start, end, text[start:end]
        if end >= text_len:
            break


def sliding_window_words(text: str, window_size: int, step_size: int) -> Iterable[tuple[int, int, str]]:
    words = text.split()
    total = len(words)
    if total == 0:
        return
    for start in range(0, max(total - window_size + 1, 1), step_size):
        end = min(start + window_size, total)
        yield start, end, " ".join(words[start:end])
        if end >= total:
            break


def iter_pdfs(pdf_dir: Path) -> List[Path]:
    return sorted(pdf_dir.glob("*.pdf"))


def split_cn_pdfs(
    pdf_dir: Path,
    output_csv: Path,
    window_size: int = 400,
    step_size: int = 200,
) -> None:
    rows = []
    chunk_id = 1
    for pdf_path in iter_pdfs(pdf_dir):
        text = clean_chinese_text(read_pdf_text(pdf_path))
        for start, end, window_text in sliding_window_chars(text, window_size, step_size):
            rows.append(
                {
                    "chunk_id": chunk_id,
                    "source_file": pdf_path.name,
                    "start_index": start,
                    "end_index": end,
                    "text": window_text,
                }
            )
            chunk_id += 1

    write_rows(output_csv, rows)


def split_en_pdfs(
    pdf_dir: Path,
    output_csv: Path,
    window_size: int = 200,
    step_size: int = 100,
) -> None:
    rows = []
    chunk_id = 1
    for pdf_path in iter_pdfs(pdf_dir):
        text = clean_english_text(read_pdf_text(pdf_path))
        for start, end, window_text in sliding_window_words(text, window_size, step_size):
            rows.append(
                {
                    "chunk_id": chunk_id,
                    "source_file": pdf_path.name,
                    "start_index": start,
                    "end_index": end,
                    "text": window_text,
                }
            )
            chunk_id += 1

    write_rows(output_csv, rows)


def write_rows(output_csv: Path, rows: List[dict]) -> None:
    output_csv.parent.mkdir(parents=True, exist_ok=True)
    with output_csv.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=["chunk_id", "source_file", "start_index", "end_index", "text"],
        )
        writer.writeheader()
        writer.writerows(rows)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Split Chinese/English policy PDFs by sliding window.")
    parser.add_argument("--cn_dir", type=Path, default=Path("C&Adata/CNdata/pdfs"))
    parser.add_argument("--en_dir", type=Path, default=Path("C&Adata/AM_data/pdfs"))
    parser.add_argument("--cn_out", type=Path, default=Path("C&Adata/CNdata/cn_windows.csv"))
    parser.add_argument("--en_out", type=Path, default=Path("C&Adata/AM_data/en_windows.csv"))
    parser.add_argument("--cn_window", type=int, default=400)
    parser.add_argument("--cn_step", type=int, default=200)
    parser.add_argument("--en_window", type=int, default=200)
    parser.add_argument("--en_step", type=int, default=100)
    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    split_cn_pdfs(
        args.cn_dir,
        args.cn_out,
        window_size=args.cn_window,
        step_size=args.cn_step,
    )
    split_en_pdfs(
        args.en_dir,
        args.en_out,
        window_size=args.en_window,
        step_size=args.en_step,
    )


if __name__ == "__main__":
    main()
