"""Pencarian lokal referensi barang/jasa; hasil wajib ditinjau."""

import argparse
import csv
import json
import sys
from pathlib import Path

FIELDS = ("Goods/Services", "Section", "Chapter", "Group", "English", "Bahasa")

class CSVLines:
    def __init__(self, source):
        self.source = iter(source)
        self.state = "start"
    def __iter__(self):
        return self
    def __next__(self):
        line = next(self.source)
        body = line.rstrip("\r\n")
        ending = line[len(body):]
        i = 0
        while i < len(body):
            c = body[i]
            if self.state == "quoted":
                if c == '"':
                    if i + 1 < len(body) and body[i + 1] == '"':
                        i += 1
                    else:
                        self.state = "closed"
            elif self.state == "closed":
                if c == ",": self.state = "start"
                elif c not in " \t": self.state = "invalid"
            elif self.state == "start":
                if c == '"': self.state = "quoted"
                elif c == ",": pass
                elif c != " ": self.state = "unquoted"
            elif c == ",": self.state = "start"
            i += 1
        if self.state == "closed":
            body = body.rstrip(" \t")
        if self.state != "quoted":
            self.state = "start"
        return body + ending
def load_reference(paths):
    rows, skipped = [], []
    for path in paths:
        with Path(path).open(encoding="utf-8-sig", newline="") as source:
            lines = CSVLines(source)
            reader = csv.DictReader(lines, skipinitialspace=True, strict=True)
            reader.fieldnames = [name.strip() for name in (reader.fieldnames or [])]
            if len(reader.fieldnames) != len(FIELDS) or set(reader.fieldnames) != set(FIELDS):
                raise ValueError(f"Header CSV tidak sesuai: {path}")
            while True:
                start = reader.reader.line_num + 1
                try:
                    row = next(reader)
                except StopIteration:
                    break
                except csv.Error:
                    lines.state = "start"
                    skipped.append({"sumber": str(path), "awal": start, "akhir": reader.reader.line_num})
                    continue
                if None in row or any(row.get(field) is None for field in FIELDS):
                    skipped.append({"sumber": str(path), "awal": start, "akhir": reader.reader.line_num})
                    continue
                cleaned = {field: row[field].strip() for field in FIELDS}
                rows.append({"sumber": str(path), "baris_akhir": reader.reader.line_num, **cleaned})
    return rows, skipped

def search_reference(rows, query, kind=None):
    terms = query.casefold().split()
    if not terms:
        raise ValueError("Kata kunci tidak boleh kosong")
    matches = []
    for row in rows:
        haystack = " ".join(row[field] for field in FIELDS).casefold()
        if (not kind or row["Goods/Services"] == kind) and all(term in haystack for term in terms):
            matches.append(row)
    return matches

def main():
    parser = argparse.ArgumentParser(description="Cari referensi barang/jasa untuk ditinjau")
    parser.add_argument("query", help="Kata kunci Bahasa atau English")
    parser.add_argument("csv", nargs="+", type=Path, help="File CSV referensi")
    parser.add_argument("--jenis", choices=("A", "B"), help="A barang, B jasa")
    parser.add_argument("--limit", type=int, default=50)
    args = parser.parse_args()
    if args.limit < 1:
        parser.error("--limit harus positif")
    try:
        rows, skipped = load_reference(args.csv)
        matches = search_reference(rows, args.query, args.jenis)
    except (OSError, UnicodeError, csv.Error, ValueError) as error:
        print(f"Gagal membaca referensi: {error}", file=sys.stderr)
        return 1
    result = {"catatan": "Hasil pencarian, bukan kode tervalidasi.", "total": len(matches), "hasil": matches[:args.limit]}
    result["baris_dilewati"] = skipped
    print(json.dumps(result, indent=2))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
