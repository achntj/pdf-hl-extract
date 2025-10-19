# PDF Highlight Extractor

Extract all highlighted text from a PDF and save it into a new summary PDF.

## Requirements

pip install pymupdf

## Usage

```
python pdf_highlight_extractor.py input.pdf

# Optional output file:
python pdf_highlight_extractor.py input.pdf -o summary.pdf
```

## Output

Creates a new PDF listing all highlighted text in reading order, with page numbers.
