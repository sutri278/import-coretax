# Local PDF text extraction for human review; not a Coretax XML generator.
import argparse
import csv
import json
import re
import sys
from pathlib import Path
from item_candidates import item_candidates

UNIT_FILE = Path(__file__).parent / "data" / "satuan-ukur-v1.6.1.csv"
ALIASES = {"pcs": "UM.0021", "pc": "UM.0021", "kg": "UM.0003", "g": "UM.0004", "ltr": "UM.0007"}

def load_units():
    with UNIT_FILE.open(encoding="utf-8", newline="") as source:
        return list(csv.DictReader(source))

def suggest_unit(value):
    key = " ".join(value.casefold().split())
    target = ALIASES.get(key, key).casefold()
    matches = [u for u in load_units() if target in (u["kode"].casefold(), u["nama"].casefold())]
    return matches[0] if len(matches) == 1 else None

def reference_candidates(text):
    pattern = re.compile(r"(?im)^[ \t]*(?:(?:nomor|no\.?)[ \t]+(?:invoice|faktur)|(?:invoice|faktur)[ \t]*(?:number|nomor|no\.?|#))(?:[ \t]*[:#][ \t]*|[ \t]+)([A-Z0-9][A-Z0-9./_-]*)")
    return list(dict.fromkeys(pattern.findall(text)))

def extract_pdf(path):
    from pypdf import PdfReader
    reader = PdfReader(path)
    if reader.is_encrypted:
        raise ValueError("PDF terenkripsi belum didukung")
    return [page.extract_text() or "" for page in reader.pages]

def main():
    parser = argparse.ArgumentParser(description="Ekstrak teks PDF untuk ditinjau; bukan XML.")
    parser.add_argument("pdf", type=Path)
    parser.add_argument("--unit", action="append", default=[], help="Satuan yang akan dicocokkan")
    args = parser.parse_args()
    try:
        pages = extract_pdf(args.pdf)
        units = [{"input": value, "saran": suggest_unit(value)} for value in args.unit]
    except Exception as error:
        print(f"Gagal membaca invoice: {error}", file=sys.stderr)
        return 1
    result = {}
    result["catatan"] = "Hasil usulan, wajib ditinjau. PDF scan memerlukan OCR."
    result["kandidat_referensi"] = reference_candidates("\n".join(pages))
    result["halaman_tanpa_teks"] = [i + 1 for i, page in enumerate(pages) if not page.strip()]
    result["teks_halaman"] = pages
    result["saran_satuan"] = units
    result["kandidat_barang"] = [{**item, "saran_satuan": suggest_unit(item["satuan_teks"]), "kode_barang": None} for item in item_candidates(pages)]
    print(json.dumps(result, indent=2))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
