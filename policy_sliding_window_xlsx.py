"""Create a two-sheet Excel file with CN/EN sliding-window PDF segments."""

from __future__ import annotations

import argparse
import re
from dataclasses import dataclass
from pathlib import Path

import pandas as pd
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


def clean_text_cn(raw_text: str) -> str:
    text = raw_text.replace("\u3000", " ").replace("\xa0", " ")
    text = " ".join(text.split())
    return text


def clean_text_en(raw_text: str) -> str:
    text = raw_text.replace("\xa0", " ")
    text = re.sub(r"\s+", " ", text)
    return text.strip()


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


def build_segments(input_dir: Path, config: WindowConfig, cleaner) -> pd.DataFrame:
    pdf_files = sorted(input_dir.glob("*.pdf"))
    if not pdf_files:
        raise FileNotFoundError(f"No PDF files found in {input_dir}")

    rows = []
    row_id = 1
    for pdf_path in pdf_files:
        raw_text = extract_pdf_text(pdf_path)
        cleaned = cleaner(raw_text)
        segments = sliding_windows(cleaned, config)
        for segment_id, segment in enumerate(segments, start=1):
            rows.append(
                {
                    "row_id": row_id,
                    "source_file": pdf_path.name,
                    "segment_id": segment_id,
                    "text": segment,
                }
            )
            row_id += 1
    return pd.DataFrame(rows)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Split CN/EN PDFs into sliding-window segments and save to Excel."
    )
    parser.add_argument(
        "--cn-input-dir",
        type=Path,
        default=Path(
            "/Users/utopia/Documents/研究立项/20251019-BERTopic中美人工智能政策/20260116/原始政策文件/中国"
        ),
        help="Directory containing Chinese PDF files.",
    )
    parser.add_argument(
        "--en-input-dir",
        type=Path,
        default=Path(
            "/Users/utopia/Documents/研究立项/20251019-BERTopic中美人工智能政策/20260116/原始政策文件/美国"
        ),
        help="Directory containing English PDF files.",
    )
    parser.add_argument(
        "--output-xlsx",
        type=Path,
        default=Path("outputs/policy_segments.xlsx"),
        help="Output Excel file path (two sheets).",
    )
    parser.add_argument(
        "--cn-output-csv",
        type=Path,
        default=Path("outputs/cn_policy_segments.csv"),
        help="Output CSV for Chinese segments.",
    )
    parser.add_argument(
        "--en-output-csv",
        type=Path,
        default=Path("outputs/us_policy_segments.csv"),
        help="Output CSV for US segments.",
    )
    parser.add_argument(
        "--cn-window-size",
        type=int,
        default=520,
        help="Chinese window size in characters.",
    )
    parser.add_argument(
        "--cn-stride",
        type=int,
        default=260,
        help="Chinese stride in characters.",
    )
    parser.add_argument(
        "--en-window-size",
        type=int,
        default=900,
        help="English window size in characters.",
    )
    parser.add_argument(
        "--en-stride",
        type=int,
        default=450,
        help="English stride in characters.",
    )
    args, _ = parser.parse_known_args()
    return args


def main() -> None:
    args = parse_args()
    cn_config = WindowConfig(window_size=args.cn_window_size, stride=args.cn_stride)
    en_config = WindowConfig(window_size=args.en_window_size, stride=args.en_stride)

    cn_df = build_segments(args.cn_input_dir, cn_config, clean_text_cn)
    en_df = build_segments(args.en_input_dir, en_config, clean_text_en)

    args.output_xlsx.parent.mkdir(parents=True, exist_ok=True)
    with pd.ExcelWriter(args.output_xlsx, engine="xlsxwriter") as writer:
        cn_df.to_excel(writer, sheet_name="CN_Policies", index=False)
        en_df.to_excel(writer, sheet_name="US_Policies", index=False)

    args.cn_output_csv.parent.mkdir(parents=True, exist_ok=True)
    args.en_output_csv.parent.mkdir(parents=True, exist_ok=True)
    cn_df.to_csv(args.cn_output_csv, index=False, encoding="utf-8-sig")
    en_df.to_csv(args.en_output_csv, index=False, encoding="utf-8")


if __name__ == "__main__":
    main()
