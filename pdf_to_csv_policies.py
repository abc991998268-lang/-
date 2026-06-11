"""Extract full PDF text into per-policy CSV rows for CN and US policies."""

from __future__ import annotations

import argparse
import csv
from dataclasses import dataclass
from pathlib import Path

import pdfplumber


@dataclass
class PolicyRow:
    title: str
    publish_date: str
    text: str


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


def build_rows(input_dir: Path) -> list[PolicyRow]:
    pdf_files = sorted(input_dir.glob("*.pdf"))
    if not pdf_files:
        raise FileNotFoundError(f"No PDF files found in {input_dir}")

    rows: list[PolicyRow] = []
    for pdf_path in pdf_files:
        raw_text = extract_pdf_text(pdf_path)
        cleaned = clean_text(raw_text)
        rows.append(
            PolicyRow(
                title=pdf_path.stem,
                publish_date="",
                text=cleaned,
            )
        )
    return rows


def write_csv(rows: list[PolicyRow], output_csv: Path) -> None:
    output_csv.parent.mkdir(parents=True, exist_ok=True)
    with output_csv.open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.writer(
            handle,
            delimiter=",",
            quoting=csv.QUOTE_ALL,
            doublequote=True,
            lineterminator="\n",
        )
        writer.writerow(["title", "publish_date", "text"])
        for row in rows:
            writer.writerow([row.title, row.publish_date, row.text])


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Extract PDF text to per-policy CSV rows."
    )
    parser.add_argument(
        "--cn-input-dir",
        type=Path,
        default=Path(
            "/Users/utopia/Documents/研究立项/20251019-BERTopic中美人工智能政策/20260116/原始政策文件/中国"
        ),
        help="Directory containing Chinese policy PDFs.",
    )
    parser.add_argument(
        "--en-input-dir",
        type=Path,
        default=Path(
            "/Users/utopia/Documents/研究立项/20251019-BERTopic中美人工智能政策/20260116/原始政策文件/美国"
        ),
        help="Directory containing US policy PDFs.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path(
            "/Users/utopia/Documents/研究立项/20251019-BERTopic中美人工智能政策/20260116/PDF2CSV"
        ),
        help="Directory to write output CSV files.",
    )
    args, _ = parser.parse_known_args()
    return args


def main() -> None:
    args = parse_args()
    cn_rows = build_rows(args.cn_input_dir)
    en_rows = build_rows(args.en_input_dir)

    output_dir = args.output_dir
    write_csv(cn_rows, output_dir / "cn_policies.csv")
    write_csv(en_rows, output_dir / "us_policies.csv")


if __name__ == "__main__":
    main()
