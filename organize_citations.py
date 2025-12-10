#!/usr/bin/env python3
"""
Organize Citations for NotebookLM

Scores citations by relevance using customizable keywords and exports
top papers in formats ready for Google NotebookLM.

Usage:
    python organize_citations.py /path/to/export.json -o ./output/ -n 300
    python organize_citations.py /path/to/export.json -k custom_keywords.json

Requirements:
    Python 3.8+
"""

import argparse
import csv
import json
import re
from collections import defaultdict
from datetime import datetime
from pathlib import Path


# Default keywords (generic academic relevance)
DEFAULT_KEYWORDS = {
    "positive": {
        # High relevance
        "review": 5,
        "meta-analysis": 6,
        "synthesis": 5,
        "framework": 4,
        "theory": 4,
        "mechanism": 5,
        "experimental": 4,
        "field experiment": 5,
        "longitudinal": 4,
        "causal": 5,
    },
    "negative": {
        "editorial": -3,
        "erratum": -5,
        "corrigendum": -5,
        "retracted": -10,
    }
}


def load_keywords(keywords_path: str = None) -> tuple:
    """Load keywords from file or use defaults."""
    if keywords_path:
        with open(keywords_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        return data.get('positive', {}), data.get('negative', {})
    return DEFAULT_KEYWORDS['positive'], DEFAULT_KEYWORDS['negative']


def clean_filename(text: str, max_length: int = 50) -> str:
    """Convert text to a safe filename."""
    if not text:
        return "unknown"
    cleaned = re.sub(r'[^\w\s-]', '', text)
    cleaned = re.sub(r'\s+', '_', cleaned)
    cleaned = cleaned[:max_length].strip('_')
    return cleaned.lower() if cleaned else "unknown"


def extract_year(item: dict) -> str:
    """Extract publication year from citation item."""
    date_fields = ['date', 'issued', 'publicationDate']

    for field in date_fields:
        if field in item:
            date_val = item[field]
            # Handle CSL JSON date format
            if isinstance(date_val, dict) and 'date-parts' in date_val:
                try:
                    return str(date_val['date-parts'][0][0])
                except (IndexError, TypeError):
                    pass
            # Handle string dates
            elif isinstance(date_val, str):
                year_match = re.search(r'(\d{4})', date_val)
                if year_match:
                    return year_match.group(1)

    return "unknown_year"


def extract_authors(item: dict) -> str:
    """Extract first author's last name from citation item."""
    author_fields = ['author', 'creators', 'authors']

    for field in author_fields:
        if field in item and item[field]:
            authors = item[field]
            if isinstance(authors, list) and len(authors) > 0:
                first_author = authors[0]
                if isinstance(first_author, dict):
                    if 'family' in first_author:
                        return first_author['family']
                    elif 'lastName' in first_author:
                        return first_author['lastName']
                    elif 'name' in first_author:
                        name = first_author['name']
                        if ',' in name:
                            return name.split(',')[0].strip()
                        return name.split()[0] if name else "unknown"
                elif isinstance(first_author, str):
                    if ',' in first_author:
                        return first_author.split(',')[0].strip()
                    return first_author.split()[0]

    return "unknown_author"


def extract_subject(item: dict) -> str:
    """Extract or infer subject/topic from citation item."""
    # Check for tags/keywords first
    if 'tags' in item and item['tags']:
        tags = item['tags']
        if isinstance(tags, list):
            for tag in tags[:3]:
                if isinstance(tag, dict) and 'tag' in tag:
                    return clean_filename(tag['tag'], 30)
                elif isinstance(tag, str):
                    return clean_filename(tag, 30)

    # Fall back to extracting from title
    title = item.get('title', '')
    if title:
        words = re.findall(r'\b[A-Za-z]{4,}\b', title)
        if words:
            return clean_filename('_'.join(words[:2]), 30)

    return "general"


def calculate_relevance_score(item: dict, positive_keywords: dict, negative_keywords: dict) -> tuple:
    """
    Calculate relevance score for citation.

    Returns:
        tuple: (score, list of matched keywords)
    """
    score = 0
    matches = []

    # Combine searchable text
    searchable_fields = ['title', 'abstract', 'abstractNote', 'note', 'shortTitle']
    text = ' '.join(str(item.get(f, '')) for f in searchable_fields).lower()

    # Add tags to searchable text
    if 'tags' in item:
        for tag in item.get('tags', []):
            if isinstance(tag, dict):
                text += ' ' + tag.get('tag', '').lower()
            elif isinstance(tag, str):
                text += ' ' + tag.lower()

    # Score positive keywords
    for keyword, weight in positive_keywords.items():
        if keyword.lower() in text:
            score += weight
            matches.append(f"+{keyword}({weight})")

    # Score negative keywords
    for keyword, weight in negative_keywords.items():
        if keyword.lower() in text:
            score += weight  # weight is already negative
            matches.append(f"{keyword}({weight})")

    # Bonus for having abstract
    if item.get('abstract') or item.get('abstractNote'):
        score += 3
        matches.append("+has_abstract(3)")

    # Bonus for recent publications
    year = extract_year(item)
    if year.isdigit():
        year_int = int(year)
        if year_int >= 2020:
            score += 4
            matches.append(f"+recent({year_int})")
        elif year_int >= 2015:
            score += 2

    return score, matches


def load_citations(filepath: str) -> list:
    """Load citations from JSON export file."""
    with open(filepath, 'r', encoding='utf-8') as f:
        data = json.load(f)

    # Handle different export formats
    if isinstance(data, list):
        return data
    elif isinstance(data, dict):
        if 'items' in data:
            return data['items']
        return [data]

    raise ValueError("Unrecognized export format")


def create_citation_entry(item: dict, score: int, matches: list) -> dict:
    """Create a standardized citation entry."""
    author = extract_authors(item)
    year = extract_year(item)
    subject = extract_subject(item)

    filename = f"{clean_filename(author)}_{year}_{subject}"

    return {
        'original_item': item,
        'author': author,
        'year': year,
        'subject': subject,
        'filename': filename,
        'title': item.get('title', 'Untitled'),
        'abstract': item.get('abstract', item.get('abstractNote', '')),
        'relevance_score': score,
        'relevance_matches': matches,
        'item_type': item.get('itemType', item.get('type', 'unknown')),
        'journal': item.get('publicationTitle', item.get('journalAbbreviation', '')),
        'doi': item.get('DOI', ''),
        'url': item.get('URL', item.get('url', '')),
    }


def export_for_notebooklm(citations: list, output_dir: Path, max_citations: int = 300):
    """Export top citations in formats suitable for NotebookLM."""
    nlm_dir = output_dir / f'top_{max_citations}_for_notebooklm'
    nlm_dir.mkdir(parents=True, exist_ok=True)

    # Sort by relevance and take top N
    sorted_citations = sorted(citations, key=lambda x: x['relevance_score'], reverse=True)
    top_citations = sorted_citations[:max_citations]

    print(f"\nPreparing top {len(top_citations)} citations for NotebookLM...")

    # Create individual markdown files
    for i, cite in enumerate(top_citations, 1):
        md_filename = f"{i:03d}_{cite['filename']}.md"
        md_path = nlm_dir / md_filename

        content = f"""# {cite['title']}

**Authors:** {cite['author']} et al.
**Year:** {cite['year']}
**Journal:** {cite['journal']}
**DOI:** {cite['doi']}
**Relevance Score:** {cite['relevance_score']}

## Abstract

{cite['abstract'] if cite['abstract'] else 'No abstract available.'}

---
*Citation ID: {cite['filename']}*
"""

        with open(md_path, 'w', encoding='utf-8') as f:
            f.write(content)

    # Create combined document
    combined_path = nlm_dir / f'_COMBINED_top_{max_citations}_citations.md'
    with open(combined_path, 'w', encoding='utf-8') as f:
        f.write(f"# Top {max_citations} Citations\n\n")
        f.write(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}\n\n")
        f.write("---\n\n")

        for i, cite in enumerate(top_citations, 1):
            f.write(f"## {i}. {cite['title']}\n\n")
            f.write(f"**{cite['author']} ({cite['year']})** - {cite['journal']}\n\n")
            f.write(f"*Relevance Score: {cite['relevance_score']}*\n\n")
            if cite['abstract']:
                f.write(f"{cite['abstract']}\n\n")
            if cite['doi']:
                f.write(f"DOI: {cite['doi']}\n\n")
            f.write("---\n\n")

    # Create BibTeX file
    bibtex_path = nlm_dir / f'top_{max_citations}_citations.bib'
    with open(bibtex_path, 'w', encoding='utf-8') as f:
        for cite in top_citations:
            cite_key = f"{clean_filename(cite['author'])}{cite['year']}"
            f.write(f"@article{{{cite_key},\n")
            f.write(f"  title = {{{cite['title']}}},\n")
            f.write(f"  author = {{{cite['author']}}},\n")
            f.write(f"  year = {{{cite['year']}}},\n")
            f.write(f"  journal = {{{cite['journal']}}},\n")
            if cite['doi']:
                f.write(f"  doi = {{{cite['doi']}}},\n")
            f.write("}\n\n")

    print(f"   Created {len(top_citations)} individual markdown files")
    print(f"   Created combined document: _COMBINED_top_{max_citations}_citations.md")
    print(f"   Created BibTeX file: top_{max_citations}_citations.bib")

    return top_citations


def main(input_file: str, output_dir: str = 'output', top_n: int = 300, keywords_file: str = None):
    """Main processing function."""
    input_path = Path(input_file)
    output_path = Path(output_dir)

    print(f"Citation Organizer for NotebookLM")
    print(f"=" * 50)
    print(f"Input: {input_path}")
    print(f"Output: {output_path}")
    print()

    # Load keywords
    positive_kw, negative_kw = load_keywords(keywords_file)
    if keywords_file:
        print(f"Using custom keywords from: {keywords_file}")
    print(f"Positive keywords: {len(positive_kw)}")
    print(f"Negative keywords: {len(negative_kw)}")
    print()

    # Load data
    print("Loading citations...")
    items = load_citations(input_path)
    print(f"   Found {len(items)} items")

    # Process each item
    print("\nProcessing citations...")
    citations = []
    for item in items:
        score, matches = calculate_relevance_score(item, positive_kw, negative_kw)
        entry = create_citation_entry(item, score, matches)
        citations.append(entry)

    # Create organized folder structure
    print("\nCreating organized folder structure...")
    organized_dir = output_path / 'organized_by_author'
    organized_dir.mkdir(parents=True, exist_ok=True)

    for cite in citations:
        first_letter = cite['author'][0].upper() if cite['author'] else 'X'
        letter_dir = organized_dir / first_letter
        letter_dir.mkdir(exist_ok=True)

        cite_file = letter_dir / f"{cite['filename']}.json"
        with open(cite_file, 'w', encoding='utf-8') as f:
            json.dump({
                'title': cite['title'],
                'author': cite['author'],
                'year': cite['year'],
                'subject': cite['subject'],
                'journal': cite['journal'],
                'abstract': cite['abstract'],
                'doi': cite['doi'],
                'relevance_score': cite['relevance_score'],
            }, f, indent=2)

    # Create summary CSV
    print("\nCreating summary CSV...")
    csv_path = output_path / 'citation_summary.csv'
    with open(csv_path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=[
            'filename', 'title', 'author', 'year', 'subject',
            'journal', 'relevance_score', 'doi', 'has_abstract'
        ])
        writer.writeheader()
        for cite in sorted(citations, key=lambda x: x['relevance_score'], reverse=True):
            writer.writerow({
                'filename': cite['filename'],
                'title': cite['title'],
                'author': cite['author'],
                'year': cite['year'],
                'subject': cite['subject'],
                'journal': cite['journal'],
                'relevance_score': cite['relevance_score'],
                'doi': cite['doi'],
                'has_abstract': bool(cite['abstract']),
            })

    # Export top citations for NotebookLM
    top_citations = export_for_notebooklm(citations, output_path, top_n)

    # Print summary
    print("\n" + "=" * 50)
    print("SUMMARY")
    print("=" * 50)
    print(f"Total citations processed: {len(citations)}")
    print(f"Top {top_n} citations selected for NotebookLM")
    print(f"\nRelevance score distribution:")

    scores = [c['relevance_score'] for c in citations]
    print(f"   Max score: {max(scores)}")
    print(f"   Min score: {min(scores)}")
    print(f"   Average: {sum(scores)/len(scores):.1f}")

    cutoff_score = top_citations[-1]['relevance_score'] if top_citations else 0
    print(f"   Top {top_n} cutoff: {cutoff_score}")

    print(f"\nOutput files:")
    print(f"   {output_path}/organized_by_author/")
    print(f"   {output_path}/citation_summary.csv")
    print(f"   {output_path}/top_{top_n}_for_notebooklm/")

    print("\nDone! Next steps:")
    print("   1. Review citation_summary.csv to verify scoring")
    print("   2. Upload files from top_N_for_notebooklm/ to NotebookLM")
    print("   3. Or upload the combined document for easier ingestion")

    return citations, top_citations


if __name__ == '__main__':
    parser = argparse.ArgumentParser(
        description='Organize citations for NotebookLM'
    )
    parser.add_argument(
        'input_file',
        help='Path to Zotero JSON export file'
    )
    parser.add_argument(
        '-o', '--output',
        default='output',
        help='Output directory (default: output)'
    )
    parser.add_argument(
        '-n', '--top-n',
        type=int,
        default=300,
        help='Number of top citations to export (default: 300)'
    )
    parser.add_argument(
        '-k', '--keywords',
        help='Path to custom keywords JSON file'
    )

    args = parser.parse_args()
    main(args.input_file, args.output, args.top_n, args.keywords)
