"""Create a local version-2 review draft and an optional offline editor."""
import argparse
import json
from pathlib import Path
import sys

from accurate_table import extract_table
from invoice_review import extract_pdf, load_units
from review_draft import make_draft, check_draft


def read_pages(path):
    if path.suffix.lower() == ".pdf":
        return extract_pdf(path)
    if path.suffix.lower() != ".json":
        raise ValueError("Gunakan PDF atau JSON ekstraksi invoice_review.")
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(data, dict) or "teks_halaman" not in data or "versi" in data:
        raise ValueError("Gunakan JSON ekstraksi awal, bukan draf yang sudah diedit.")
    return data["teks_halaman"]


def render(draft):
    template = Path(__file__).with_name("tinjau_accurate.html").read_text(encoding="utf-8")
    payload = json.dumps({"draft": draft, "units": load_units()}, ensure_ascii=True)
    return template.replace("<!--DATA-->", payload.replace("<", "\\u003c"))


def main(argv=None):
    parser = argparse.ArgumentParser(description="Tinjau satu invoice Accurate secara lokal.")
    parser.add_argument("sumber", type=Path, help="PDF teks atau JSON ekstraksi awal")
    parser.add_argument("draf", type=Path, help="Lokasi JSON baru di luar repositori")
    parser.add_argument("--html", type=Path, help="Buat juga halaman tinjauan lokal")
    args = parser.parse_args(argv)
    try:
        if args.draf.suffix.lower() != ".json" or (args.html and args.html.suffix.lower() != ".html"):
            raise ValueError("Gunakan ekstensi .json untuk draf dan .html untuk halaman tinjauan.")
        outputs = [args.draf] + ([args.html] if args.html else [])
        for path in outputs:
            if path.exists():
                raise ValueError(f"File sudah ada, pilih nama lain: {path.name}")
            if not path.parent.is_dir():
                raise ValueError(f"Folder tidak ditemukan: {path.parent}")
        extraction = extract_table(read_pages(args.sumber))
        draft = make_draft(extraction)
        pending = check_draft(draft)
        html = render(draft) if args.html else None
        with args.draf.open("x", encoding="utf-8") as target:
            json.dump(draft, target, indent=2, ensure_ascii=False)
            target.write("\n")
        if html is not None:
            with args.html.open("x", encoding="utf-8") as target:
                target.write(html)
    except Exception as error:
        print(f"Gagal membuat tinjauan: {error}", file=sys.stderr)
        return 1
    print(f"{len(draft['barang'])} barang, {pending} bagian belum ditinjau.")
    for warning in extraction["pemeriksaan"]["peringatan"]:
        print(warning)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
