# Zotero to NotebookLM Tool

A command-line tool to organize Zotero exports and prepare PDFs for Google NotebookLM.

## Features

- **Rename PDFs** from cryptic Zotero filenames to readable `Author_Year_Title.pdf` format
- **Score citations** by relevance using customizable keywords
- **Export top papers** as markdown files for NotebookLM
- **Generate summaries** in CSV format for review

## Quick Start

```bash
# 1. Install dependencies
pip install bibtexparser unidecode

# 2. Export your Zotero collection
#    - Right-click collection → Export Collection
#    - Format: "Better CSL JSON" or export with "Export Files" checked for BibTeX

# 3. Rename PDFs (if using BibTeX export with files)
python rename_pdfs.py --bib /path/to/library.bib --out ./renamed_pdfs/

# 4. Or run the full pipeline with JSON export
python organize_citations.py /path/to/export.json -o ./output/
```

## Scripts

### `rename_pdfs.py`

Renames PDFs from Zotero's default naming to `Author_Year_Title.pdf` format.

```bash
python rename_pdfs.py --bib /path/to/library.bib --out ./output/

# Options:
#   --bib    Path to BibTeX file exported from Zotero (with "Export Files" checked)
#   --out    Output directory for renamed PDFs
```

**Input:** BibTeX file with `file` field pointing to PDFs
**Output:** Renamed PDFs + `rename_log.csv`

### `organize_citations.py`

Scores citations by relevance and exports top papers for NotebookLM.

```bash
python organize_citations.py /path/to/export.json -o ./output/ -n 300

# Options:
#   input_file    Path to Zotero JSON export (CSL JSON or Better CSL JSON)
#   -o, --output  Output directory (default: output)
#   -n, --top-n   Number of top citations to export (default: 300)
#   -k, --keywords  Path to custom keywords JSON file (optional)
```

**Output:**
- `citation_summary.csv` - All citations with scores
- `organized_by_author/` - Citations organized A-Z
- `top_N_for_notebooklm/` - Top papers as markdown + combined document

### `bib_to_json.py`

Converts BibTeX to JSON format (if you only have a .bib file).

```bash
python bib_to_json.py /path/to/library.bib /path/to/output.json
```

### `copy_top_pdfs.py`

Copies top-ranked PDFs to a NotebookLM-ready folder.

```bash
python copy_top_pdfs.py --csv ./output/citation_summary.csv \
                        --pdfs ./renamed_pdfs/ \
                        --out ./top_pdfs/ \
                        --top 300
```

## Custom Keywords

Create a JSON file with your own relevance keywords:

```json
{
  "positive": {
    "your keyword": 10,
    "another term": 8,
    "important topic": 6
  },
  "negative": {
    "off-topic term": -5,
    "irrelevant": -8
  }
}
```

Then use it:
```bash
python organize_citations.py export.json -k my_keywords.json
```

## Example Workflow

### Preparing a Literature Collection for NotebookLM

```bash
# Step 1: Export from Zotero as BibTeX with files
# (Right-click collection → Export → BibTeX, check "Export Files")

# Step 2: Rename PDFs
python rename_pdfs.py --bib "My Collection.bib" --out ./renamed/

# Step 3: Convert BibTeX to JSON for scoring
python bib_to_json.py "My Collection.bib" citations.json

# Step 4: Score and organize citations
python organize_citations.py citations.json -o ./output/ -n 100

# Step 5: Copy top PDFs
python copy_top_pdfs.py --csv ./output/citation_summary.csv \
                        --pdfs ./renamed/ \
                        --out ./for_notebooklm/ \
                        --top 50

# Step 6: Upload ./for_notebooklm/ folder to NotebookLM
```

### Simple PDF Rename Only

```bash
# Just rename PDFs without scoring
python rename_pdfs.py --bib library.bib --out ./readable_pdfs/
```

## NotebookLM Tips

- **50 source limit** per notebook
- **500K words** max per source
- PDFs work best for full-text analysis
- Use the combined markdown file for quick overview queries
- Split large collections across multiple notebooks by topic

## File Structure

```
your_project/
├── data/
│   ├── My Collection.bib      # Zotero BibTeX export
│   └── files/                  # Zotero PDF attachments
├── output/
│   ├── renamed_pdfs/           # Readable PDF filenames
│   ├── citation_summary.csv    # All citations with scores
│   └── top_N_for_notebooklm/   # Ready for upload
│       ├── 001_Author_2020.md
│       ├── 002_Author_2019.md
│       └── _COMBINED.md
└── scripts/
    ├── rename_pdfs.py
    ├── organize_citations.py
    ├── bib_to_json.py
    └── copy_top_pdfs.py
```

## Requirements

- Python 3.8+
- bibtexparser
- unidecode

```bash
pip install bibtexparser unidecode
```

## License

MIT License - free to use and modify.
