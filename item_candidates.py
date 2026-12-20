"""Conservative table-row candidates; every result needs human review."""
import re

HEADERS = {"nama barang": "nama", "nama item": "nama", "deskripsi": "nama", "description": "nama", "item": "nama", "product": "nama", "barang": "nama", "uraian": "nama", "nama": "nama", "qty": "jumlah", "quantity": "jumlah", "jumlah": "jumlah", "kuantitas": "jumlah", "unit": "satuan", "satuan": "satuan", "uom": "satuan"}
NUMBER = re.compile(r"\d+(?:[.,]\d+)*")
TOTAL = re.compile(r"^(?:sub\s*total|total|grand total|ppn|vat|pajak)\b", re.I)

def split_cells(line, separator):
    if separator == "|":
        return [cell.strip() for cell in line.strip().strip("|").split("|")]
    if separator == "\t":
        return [cell.strip() for cell in line.strip().split("\t")]
    return [cell.strip() for cell in re.split(r" {2,}", line.strip())]

def find_header(line):
    for separator in ("|", "\t", "spaces"):
        cells = split_cells(line, separator)
        fields = [HEADERS.get(" ".join(cell.casefold().split())) for cell in cells]
        if fields.count("nama") == 1 and fields.count("jumlah") == 1 and fields.count("satuan") <= 1:
            return separator, fields
    return None

def item_candidates(pages):
    """Suggest delimited rows; quantity remains text and requires review."""
    candidates = []
    for page_number, page in enumerate(pages, 1):
        header = None
        for line_number, line in enumerate(page.splitlines(), 1):
            detected = find_header(line)
            if detected:
                header = detected
                continue
            if not header or not line.strip():
                continue
            separator, fields = header
            cells = split_cells(line, separator)
            if len(cells) != len(fields):
                continue
            name = cells[fields.index("nama")]
            quantity = cells[fields.index("jumlah")]
            if TOTAL.match(name):
                header = None
                continue
            if not name or not NUMBER.fullmatch(quantity):
                continue
            unit = cells[fields.index("satuan")] if "satuan" in fields else ""
            candidates.append({"halaman": page_number, "baris": line_number, "teks_asli": line, "nama": name, "jumlah_teks": quantity, "satuan_teks": unit})
    return candidates
