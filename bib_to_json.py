#!/usr/bin/env python3
"""
Convert BibTeX to JSON (CSL JSON format)

Converts Zotero BibTeX exports to JSON format for use with organize_citations.py.

Usage:
    python bib_to_json.py input.bib output.json

Requirements:
    pip install bibtexparser
"""

import json
import re
import sys
from pathlib import Path

try:
    import bibtexparser
except ImportError:
    print("Missing dependency. Install with: pip install bibtexparser")
    exit(1)


def parse_authors(author_string: str) -> list:
    """Parse BibTeX author string into list of author dicts."""
    if not author_string:
        return []

    authors = []
    # Split by ' and ' (BibTeX convention)
    author_parts = re.split(r'\s+and\s+', author_string)

    for author in author_parts:
        author = author.strip()
        if ',' in author:
            # "Last, First" format
            parts = author.split(',', 1)
            authors.append({
                'family': parts[0].strip(),
                'given': parts[1].strip() if len(parts) > 1 else ''
            })
        else:
            # "First Last" format
            parts = author.split()
            if parts:
                authors.append({
                    'family': parts[-1],
                    'given': ' '.join(parts[:-1])
                })

    return authors


def parse_date(entry: dict) -> dict:
    """Extract date in CSL JSON format."""
    year = entry.get('year', '')
    if year:
        # Extract 4-digit year
        match = re.search(r'(18|19|20)\d{2}', year)
        if match:
            try:
                return {'date-parts': [[int(match.group(0))]]}
            except ValueError:
                pass
    return {}


def clean_text(text: str) -> str:
    """Remove LaTeX formatting from text."""
    if not text:
        return ''
    # Remove braces
    text = text.replace('{', '').replace('}', '')
    # Remove common LaTeX commands
    text = re.sub(r'\\textit\{([^}]*)\}', r'\1', text)
    text = re.sub(r'\\textbf\{([^}]*)\}', r'\1', text)
    text = re.sub(r'\\emph\{([^}]*)\}', r'\1', text)
    return text.strip()


def bib_entry_to_csl(entry: dict) -> dict:
    """Convert a BibTeX entry to CSL JSON format."""
    csl_item = {
        'id': entry.get('ID', ''),
        'type': entry.get('ENTRYTYPE', 'article-journal'),
        'title': clean_text(entry.get('title', '')),
        'author': parse_authors(entry.get('author', '')),
        'abstract': clean_text(entry.get('abstract', '')),
        'DOI': entry.get('doi', ''),
        'URL': entry.get('url', ''),
        'issued': parse_date(entry),
        'publicationTitle': entry.get('journal', entry.get('booktitle', '')),
        'volume': entry.get('volume', ''),
        'issue': entry.get('number', ''),
        'page': entry.get('pages', ''),
        'publisher': entry.get('publisher', ''),
        'ISSN': entry.get('issn', ''),
        'language': entry.get('language', ''),
        'note': entry.get('note', ''),
        'keywords': entry.get('keywords', ''),
    }

    # Add file info if present
    if 'file' in entry:
        csl_item['file'] = entry['file']

    # Remove empty fields
    return {k: v for k, v in csl_item.items() if v}


def convert_bib_to_json(bib_path: str, output_path: str = None) -> Path:
    """
    Convert BibTeX file to CSL JSON.

    Args:
        bib_path: Path to BibTeX file
        output_path: Path for output JSON (optional, defaults to same name with .json)

    Returns:
        Path to output file
    """
    bib_path = Path(bib_path)

    if output_path is None:
        output_path = bib_path.with_suffix('.json')
    else:
        output_path = Path(output_path)

    print(f"Reading BibTeX: {bib_path}")

    with open(bib_path, 'r', encoding='utf-8') as f:
        db = bibtexparser.load(f)

    print(f"Found {len(db.entries)} entries")

    # Convert each entry
    csl_items = [bib_entry_to_csl(entry) for entry in db.entries]

    # Write JSON
    print(f"Writing JSON: {output_path}")
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(csl_items, f, indent=2, ensure_ascii=False)

    print(f"Successfully converted {len(csl_items)} entries")
    return output_path


def main():
    if len(sys.argv) < 2:
        print("Usage: python bib_to_json.py input.bib [output.json]")
        print()
        print("Converts BibTeX to CSL JSON format for use with organize_citations.py")
        sys.exit(1)

    bib_file = sys.argv[1]
    output_file = sys.argv[2] if len(sys.argv) > 2 else None

    convert_bib_to_json(bib_file, output_file)


if __name__ == '__main__':
    main()
