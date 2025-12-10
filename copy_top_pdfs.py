#!/usr/bin/env python3
"""
Copy Top PDFs for NotebookLM

Copies top-ranked PDFs to a NotebookLM-ready folder based on citation scores.

Usage:
    python copy_top_pdfs.py --csv ./output/citation_summary.csv \
                            --pdfs ./renamed_pdfs/ \
                            --out ./top_pdfs/ \
                            --top 50

Requirements:
    pip install unidecode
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


def normalize_for_match(text: str) -> str:
    """Normalize text for fuzzy matching."""
    if not text:
        return ""
    text = unidecode(text).lower()
    text = re.sub(r'[^\w\s]', '', text)
    text = re.sub(r'\s+', ' ', text).strip()
    return text


def find_matching_pdf(citation: dict, pdf_files: list, pdf_cache: dict) -> Path:
    """
    Find the best matching PDF for a citation.

    Uses author, year, and title words to match against PDF filenames.
    """
    author = normalize_for_match(citation.get('author', ''))
    year = citation.get('year', '')
    title = normalize_for_match(citation.get('title', ''))

    # Extract key title words for matching
    title_words = [w for w in title.split() if len(w) > 3][:5]

    best_match = None
    best_score = 0

    for pdf_path in pdf_files:
        pdf_normalized = pdf_cache[pdf_path.name]

        score = 0

        # Year match (important)
        if year and year in pdf_path.name:
            score += 10

        # Author match
        if author and author in pdf_normalized:
            score += 10

        # Title word matches
        for word in title_words:
            if word in pdf_normalized:
                score += 3

        if score > best_score:
            best_score = score
            best_match = pdf_path

    # Require minimum score to avoid bad matches
    if best_score >= 13:
        return best_match
    return None


def copy_top_pdfs(csv_path: str, pdf_dir: str, output_dir: str, top_n: int = 50) -> dict:
    """
    Copy top-ranked PDFs to output directory.

    Args:
        csv_path: Path to citation_summary.csv
        pdf_dir: Directory containing renamed PDFs
        output_dir: Output directory for top PDFs
        top_n: Number of top PDFs to copy

    Returns:
        dict with stats
    """
    csv_path = Path(csv_path)
    pdf_dir = Path(pdf_dir)
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    # Load citations (already sorted by score in CSV)
    with open(csv_path, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        citations = list(reader)

    # Take top N
    top_citations = citations[:top_n]

    print(f"Processing top {len(top_citations)} citations...")

    # Get all PDFs and cache normalized names
    pdf_files = list(pdf_dir.glob('*.pdf'))
    pdf_cache = {pdf.name: normalize_for_match(pdf.name) for pdf in pdf_files}

    print(f"Available PDFs: {len(pdf_files)}")

    matched = 0
    not_found = []

    for i, citation in enumerate(top_citations, 1):
        pdf_path = find_matching_pdf(citation, pdf_files, pdf_cache)

        if pdf_path:
            # Create numbered filename for ordering
            new_name = f"{i:03d}_{pdf_path.name}"
            dest = output_dir / new_name

            if not dest.exists():
                shutil.copy2(pdf_path, dest)
            matched += 1
        else:
            not_found.append({
                'rank': i,
                'author': citation.get('author', ''),
                'year': citation.get('year', ''),
                'title': citation.get('title', '')[:60],
                'score': citation.get('relevance_score', '')
            })

    return {
        'matched': matched,
        'not_found': not_found,
        'total': len(top_citations)
    }


def main():
    parser = argparse.ArgumentParser(
        description='Copy top-ranked PDFs to NotebookLM-ready folder'
    )
    parser.add_argument(
        '--csv',
        required=True,
        help='Path to citation_summary.csv from organize_citations.py'
    )
    parser.add_argument(
        '--pdfs',
        required=True,
        help='Directory containing renamed PDFs'
    )
    parser.add_argument(
        '--out',
        required=True,
        help='Output directory for top PDFs'
    )
    parser.add_argument(
        '--top',
        type=int,
        default=50,
        help='Number of top PDFs to copy (default: 50)'
    )

    args = parser.parse_args()

    print(f"Citation CSV: {args.csv}")
    print(f"PDF directory: {args.pdfs}")
    print(f"Output directory: {args.out}")
    print(f"Top N: {args.top}")
    print()

    result = copy_top_pdfs(args.csv, args.pdfs, args.out, args.top)

    print()
    print(f"Results:")
    print(f"  Matched & copied: {result['matched']}")
    print(f"  Not found: {len(result['not_found'])}")

    if result['not_found']:
        print()
        print("PDFs not found:")
        for item in result['not_found'][:10]:
            print(f"  #{item['rank']} [{item['score']}]: {item['author']} {item['year']} - {item['title']}...")

    print()
    print(f"Output: {args.out}")


if __name__ == '__main__':
    main()
