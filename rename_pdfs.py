#!/usr/bin/env python3
"""
Rename PDFs from Zotero BibTeX Export

Converts cryptic Zotero filenames to readable Author_Year_Title.pdf format.

Usage:
    python rename_pdfs.py --bib /path/to/library.bib --out /path/to/output/

Requirements:
    pip install bibtexparser unidecode
"""

import argparse
import csv
import re
import shutil
from pathlib import Path

try:
    from unidecode import unidecode
except ImportError:
    print("Missing dependency. Install with: pip install unidecode")
    exit(1)

try:
    import bibtexparser
except ImportError:
    print("Missing dependency. Install with: pip install bibtexparser")
    exit(1)


def safe_filename(text: str, max_length: int = 100) -> str:
    """Convert text to a safe filename."""
    if not text:
        return "untitled"
    # Transliterate unicode to ASCII
    text = unidecode(text).strip()
    # Replace unsafe characters with underscores
    text = re.sub(r'[^\w\s\-]', '_', text)
    # Collapse multiple underscores
    text = re.sub(r'_+', '_', text)
    # Truncate and clean
    return text[:max_length].strip('_') or "untitled"


def extract_first_author(authors: str) -> str:
    """Extract first author's last name from BibTeX author string."""
    if not authors:
        return None
    # BibTeX uses " and " to separate authors
    first_author = authors.split(" and ")[0]
    # Handle "Last, First" format
    if "," in first_author:
        return first_author.split(",")[0].strip()
    # Handle "First Last" format
    parts = first_author.split()
    return parts[-1] if parts else None


def extract_year(entry: dict) -> str:
    """Extract 4-digit year from BibTeX entry."""
    for key in ("year", "date"):
        if key in entry and entry[key]:
            match = re.search(r'(18|19|20)\d{2}', entry[key])
            if match:
                return match.group(0)
    return None


def build_filename(entry: dict) -> str:
    """Build readable filename from BibTeX entry."""
    parts = []

    author = extract_first_author(entry.get("author", ""))
    year = extract_year(entry)
    title = entry.get("title", "") or entry.get("shorttitle", "") or "untitled"

    if author:
        parts.append(author)
    if year:
        parts.append(year)
    parts.append(title)

    return safe_filename("_".join(parts)) + ".pdf"


def extract_pdf_paths(file_field: str, base_dir: Path) -> list:
    """Extract PDF paths from BibTeX file field."""
    pdfs = []
    if not file_field:
        return pdfs

    # BibTeX file field format varies, try multiple parsing strategies
    for chunk in file_field.split(";"):
        for segment in chunk.split(":"):
            if segment.lower().endswith(".pdf"):
                pdf_path = (base_dir / segment).resolve()
                if pdf_path.exists():
                    pdfs.append(pdf_path)

    return pdfs


def rename_pdfs(bib_path: str, output_dir: str) -> dict:
    """
    Rename PDFs based on BibTeX metadata.

    Args:
        bib_path: Path to BibTeX file
        output_dir: Directory for renamed PDFs

    Returns:
        dict with stats: {'renamed': int, 'skipped': int, 'log': list}
    """
    bib_path = Path(bib_path).expanduser().resolve()
    output_path = Path(output_dir).expanduser().resolve()
    output_path.mkdir(parents=True, exist_ok=True)

    base_dir = bib_path.parent

    # Parse BibTeX
    with open(bib_path, encoding="utf-8") as f:
        db = bibtexparser.load(f)

    log_rows = []
    renamed_count = 0
    skipped_count = 0

    for entry in db.entries:
        pdfs = extract_pdf_paths(entry.get("file", ""), base_dir)

        if not pdfs:
            skipped_count += 1
            continue

        base_filename = build_filename(entry)

        for i, pdf_path in enumerate(pdfs, 1):
            # Handle multiple PDFs per entry
            if len(pdfs) == 1:
                new_filename = base_filename
            else:
                new_filename = base_filename.replace(".pdf", f"_{i}.pdf")

            dest = output_path / new_filename

            # Handle filename collisions
            counter = 2
            while dest.exists():
                dest = output_path / new_filename.replace(".pdf", f"_{counter}.pdf")
                counter += 1

            shutil.copy2(pdf_path, dest)
            log_rows.append((entry.get("ID", ""), str(pdf_path), str(dest)))
            renamed_count += 1

    # Write log file
    log_path = output_path / "rename_log.csv"
    with open(log_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["bib_key", "source_path", "dest_path"])
        writer.writerows(log_rows)

    return {
        'renamed': renamed_count,
        'skipped': skipped_count,
        'log': log_rows,
        'log_path': log_path
    }


def main():
    parser = argparse.ArgumentParser(
        description="Rename PDFs from Zotero BibTeX export to Author_Year_Title format"
    )
    parser.add_argument(
        "--bib",
        required=True,
        help="Path to BibTeX file (exported from Zotero with 'Export Files' checked)"
    )
    parser.add_argument(
        "--out",
        required=True,
        help="Output directory for renamed PDFs"
    )

    args = parser.parse_args()

    print(f"Reading BibTeX: {args.bib}")
    print(f"Output directory: {args.out}")
    print()

    result = rename_pdfs(args.bib, args.out)

    print(f"Renamed: {result['renamed']} PDFs")
    print(f"Skipped: {result['skipped']} entries (no PDF found)")
    print(f"Log saved: {result['log_path']}")


if __name__ == "__main__":
    main()
