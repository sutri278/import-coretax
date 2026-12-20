# Copyright (c) 2026 sutri278
"""Create and check a local review draft; not XML or tax validation."""

import argparse
import json
import sys
from pathlib import Path

def make_draft(extraction):
    if not isinstance(extraction, dict):
        raise ValueError("Ekstraksi harus berupa objek")
    items = extraction.get("kandidat_barang")
    if not isinstance(items, list) or any(not isinstance(item, dict) for item in items):
        raise ValueError("kandidat_barang harus berupa daftar objek")
    return {
        "versi": 1,
        "catatan": "Draf lokal; usulan wajib ditinjau. Bukan validasi pajak atau XML.",
        "ekstraksi": extraction,
        "referensi": {"status": "belum_ditinjau", "nilai": None},
        "barang": [{"usulan": item, "status": "belum_ditinjau", "nilai": None} for item in items],
    }

def check_draft(draft):
    if not isinstance(draft, dict) or draft.get("versi") != 1:
        raise ValueError("Versi atau bentuk draf tidak dikenal")
    if not isinstance(draft.get("ekstraksi"), dict) or not isinstance(draft.get("barang"), list):
        raise ValueError("Ekstraksi dan daftar barang wajib ada")
    sections = [draft.get("referensi")] + draft["barang"]
    if any(not isinstance(section, dict) for section in sections):
        raise ValueError("Referensi dan setiap barang harus berupa objek")
    if any(section.get("status") not in ("belum_ditinjau", "ditinjau") for section in sections):
        raise ValueError("Status harus belum_ditinjau atau ditinjau")
    pending = sum(section["status"] == "belum_ditinjau" for section in sections)
    return pending

def main():
    parser = argparse.ArgumentParser(description="Buat atau periksa status draf tinjauan lokal")
    sub = parser.add_subparsers(dest="perintah", required=True)
    create = sub.add_parser("buat", help="Buat draf dari JSON invoice_review")
    create.add_argument("input", type=Path)
    create.add_argument("output", type=Path)
    check = sub.add_parser("periksa", help="Hitung bagian yang belum ditinjau")
    check.add_argument("input", type=Path)
    args = parser.parse_args()
    try:
        with args.input.open(encoding="utf-8-sig") as source:
            data = json.load(source)
        if args.perintah == "buat":
            draft = make_draft(data)
            with args.output.open("x", encoding="utf-8") as target:
                json.dump(draft, target, ensure_ascii=False, indent=2)
                target.write("\n")
        else:
            pending = check_draft(data)
            print(f"Bagian belum ditinjau: {pending}. Ini bukan validasi pajak atau XML.")
    except (OSError, ValueError) as error:
        print(f"Gagal: {error}", file=sys.stderr)
        return 1
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
