"""Sliding-window segmentation for Chinese AI policy PDFs."""

from __future__ import annotations

import argparse
import csv
from dataclasses import dataclass
from pathlib import Path

import pdfplumber


@dataclass
class WindowConfig:
    window_size: int
    stride: int


def extract_pdf_text(pdf_path: Path) -> str:
    text_parts: list[str] = []
    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text() or ""
            if page_text.strip():
                text_parts.append(page_text.strip())
    return "\n".join(text_parts)


def clean_text(raw_text: str) -> str:
    text = raw_text.replace("\u3000", " ").replace("\xa0", " ")
    text = " ".join(text.split())
    return text


def sliding_windows(text: str, config: WindowConfig) -> list[str]:
    segments: list[str] = []
    length = len(text)
    start = 0
    while start < length:
        end = min(start + config.window_size, length)
        segment = text[start:end].strip()
        if segment:
            segments.append(segment)
        if end == length:
            break
        start += config.stride
    return segments


def process_directory(input_dir: Path, output_csv: Path, config: WindowConfig) -> None:
    pdf_files = sorted(input_dir.glob("*.pdf"))
    if not pdf_files:
        raise FileNotFoundError(f"No PDF files found in {input_dir}")

    output_csv.parent.mkdir(parents=True, exist_ok=True)

    with output_csv.open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=["row_id", "source_file", "segment_id", "text"],
        )
        writer.writeheader()
        row_id = 1
        for pdf_path in pdf_files:
            raw_text = extract_pdf_text(pdf_path)
            cleaned = clean_text(raw_text)
            segments = sliding_windows(cleaned, config)
            for segment_id, segment in enumerate(segments, start=1):
                writer.writerow(
                    {
                        "row_id": row_id,
                        "source_file": pdf_path.name,
                        "segment_id": segment_id,
                        "text": segment,
                    }
                )
                row_id += 1


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Chinese PDF sliding-window splitter")
    parser.add_argument(
        "--input-dir",
        type=Path,
        default=Path("C&Adata/CNdata/pdfs"),
        help="Directory containing Chinese PDF files.",
    )
    parser.add_argument(
        "--output-csv",
        type=Path,
        default=Path("outputs/cn_policy_segments.csv"),
        help="Output CSV path.",
    )
    parser.add_argument(
        "--window-size",
        type=int,
        default=520,
        help="Window size in characters (Chinese).",
    )
    parser.add_argument(
        "--stride",
        type=int,
        default=260,
        help="Stride in characters (Chinese).",
    )
    args, _ = parser.parse_known_args()
    return args


def main() -> None:
    args = parse_args()
    config = WindowConfig(window_size=args.window_size, stride=args.stride)
    process_directory(args.input_dir, args.output_csv, config)


if __name__ == "__main__":
    main()
