#!/bin/bash
# =============================================================================
# Zotero to NotebookLM Pipeline
# =============================================================================
# Quick start script for organizing citations and PDFs for NotebookLM
#
# USAGE:
#   ./run_pipeline.sh /path/to/your/library.bib [output_dir] [top_n]
#
# EXAMPLES:
#   ./run_pipeline.sh ~/Downloads/MyCollection.bib
#   ./run_pipeline.sh ~/Downloads/MyCollection.bib ./output 100
#
# =============================================================================

set -e

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

echo -e "${BLUE}"
echo "╔═══════════════════════════════════════════════════════════════╗"
echo "║     Zotero → NotebookLM Pipeline                              ║"
echo "╚═══════════════════════════════════════════════════════════════╝"
echo -e "${NC}"

# Check for input file
if [ -z "$1" ]; then
    echo -e "${YELLOW}USAGE:${NC}"
    echo "  ./run_pipeline.sh /path/to/library.bib [output_dir] [top_n]"
    echo ""
    echo -e "${YELLOW}STEPS TO EXPORT FROM ZOTERO:${NC}"
    echo "  1. Open Zotero Desktop"
    echo "  2. Right-click your collection"
    echo "  3. Select 'Export Collection...'"
    echo "  4. Choose format: 'BibTeX'"
    echo "  5. Check 'Export Files' to include PDFs"
    echo "  6. Save the .bib file"
    echo ""
    echo -e "${YELLOW}THEN RUN:${NC}"
    echo "  ./run_pipeline.sh /path/to/exported.bib"
    echo ""
    exit 1
fi

INPUT_FILE="$1"
OUTPUT_DIR="${2:-output}"
TOP_N="${3:-50}"

# Check if input file exists
if [ ! -f "$INPUT_FILE" ]; then
    echo -e "${RED}Error: File not found: $INPUT_FILE${NC}"
    exit 1
fi

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo -e "${GREEN}Input file:${NC} $INPUT_FILE"
echo -e "${GREEN}Output directory:${NC} $OUTPUT_DIR"
echo -e "${GREEN}Top N papers:${NC} $TOP_N"
echo ""

# Step 1: Rename PDFs
echo -e "${YELLOW}Step 1: Renaming PDFs...${NC}"
python3 "$SCRIPT_DIR/rename_pdfs.py" --bib "$INPUT_FILE" --out "$OUTPUT_DIR/renamed_pdfs"
echo ""

# Step 2: Convert BibTeX to JSON
echo -e "${YELLOW}Step 2: Converting BibTeX to JSON...${NC}"
python3 "$SCRIPT_DIR/bib_to_json.py" "$INPUT_FILE" "$OUTPUT_DIR/citations.json"
echo ""

# Step 3: Organize and score citations
echo -e "${YELLOW}Step 3: Organizing citations...${NC}"
python3 "$SCRIPT_DIR/organize_citations.py" "$OUTPUT_DIR/citations.json" -o "$OUTPUT_DIR" -n "$TOP_N"
echo ""

# Step 4: Copy top PDFs
echo -e "${YELLOW}Step 4: Copying top PDFs...${NC}"
python3 "$SCRIPT_DIR/copy_top_pdfs.py" \
    --csv "$OUTPUT_DIR/citation_summary.csv" \
    --pdfs "$OUTPUT_DIR/renamed_pdfs" \
    --out "$OUTPUT_DIR/pdfs_for_notebooklm" \
    --top "$TOP_N"
echo ""

echo -e "${GREEN}═══════════════════════════════════════════════════════════════${NC}"
echo -e "${GREEN}DONE!${NC}"
echo -e "${GREEN}═══════════════════════════════════════════════════════════════${NC}"
echo ""
echo "Output files:"
echo "  📁 $OUTPUT_DIR/renamed_pdfs/          - All PDFs with readable names"
echo "  📁 $OUTPUT_DIR/pdfs_for_notebooklm/   - Top $TOP_N PDFs ready for upload"
echo "  📄 $OUTPUT_DIR/citation_summary.csv   - All citations with scores"
echo ""
echo -e "${BLUE}Next steps:${NC}"
echo "  1. Go to notebooklm.google.com"
echo "  2. Create a new notebook"
echo "  3. Upload PDFs from: $OUTPUT_DIR/pdfs_for_notebooklm/"
echo ""
echo -e "${BLUE}Tips:${NC}"
echo "  • NotebookLM limit: 50 sources per notebook"
echo "  • For large collections, create multiple notebooks by topic"
echo ""
