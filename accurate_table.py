"""Read the compact Accurate sales table from pypdf text, for human review."""
from decimal import Decimal, localcontext
import re

from invoice_review import reference_candidates, suggest_unit


HEADER = re.compile(
    r"No\.?\s+Nama Barang Qty @\s*Harga Disc Jumlah\s*Satuan PO\.?\s*No\.?", re.I
)
LABEL = re.compile(r"(?:nomor faktur|no\.? faktur|invoice no\.?)\s*:?", re.I)
REFERENCE = re.compile(r"(?=[A-Za-z0-9./_-]*[0-9])[A-Za-z0-9][A-Za-z0-9./_-]*")
# Indonesian notation only. Never reinterpret a decimal point as a grouping mark.
NUM = r"(?:[0-9]{1,3}(?:\.[0-9]{3})+|[0-9]+)(?:,[0-9]+)?"
TAIL = re.compile(
    rf"(?P<qty>{NUM}) (?P<price>{NUM}) (?P<total>{NUM})\s*"
    r"(?P<unit>[a-zA-Z]+) (?P<po>PO[./-][a-zA-Z0-9./_-]+)", re.I
)
START = re.compile(r"([1-9][0-9]{0,5}) (.+)")
PACK = re.compile(r"@\s*[0-9]+(?:[.,][0-9]+)?\s*[a-zA-Z]+")
SUBTOTAL = re.compile(rf"Sub\s*Total\s*:?\s*({NUM})", re.I)
STOP = re.compile(r"(?:sub\s*total|total|ppn|diskon|grand total)\b", re.I)


def amount(value):
    return Decimal(value.replace(".", "").replace(",", "."))


def page_references(lines):
    refs = reference_candidates("\n".join(lines))
    for i, line in enumerate(lines[:-1]):
        if LABEL.fullmatch(line) and REFERENCE.fullmatch(lines[i + 1]):
            refs.append(lines[i + 1])
    return list(dict.fromkeys(refs))


def parse_row(parts):
    """Accept exactly three numerical columns before the unit, with an explicit PO."""
    text = " ".join(part[2] for part in parts)
    start = START.fullmatch(text)
    if not start:
        return None
    number, body = start.groups()
    match = TAIL.search(body)
    if not match or not match.start() or body[match.start() - 1] != " ":
        return None
    name = body[:match.start()].strip()
    # A fourth amount may be an explicit discount. Do not shift it into the name.
    if not name or re.search(r"(?:^| )[\d.,%+-]+$", name) or STOP.match(name):
        return None
    qty, price, total, unit, po = match.groups()
    if max(map(len, (qty, price, total))) > 30:
        return None
    with localcontext() as ctx:
        ctx.prec = 64
        matches = amount(qty) * amount(price) == amount(total)
    return {
        "nomor": int(number), "halaman": parts[0][0], "baris": parts[0][1],
        "teks_asli": "\n".join(p[3] for p in parts),
        "sumber": [{"halaman": p[0], "baris": p[1]} for p in parts],
        "nama": name, "jumlah_teks": qty, "harga_teks": price, "total_teks": total,
        "satuan_teks": unit, "saran_satuan": suggest_unit(unit),
        "kode_barang": None, "po": po, "perkalian_cocok": matches,
    }


def extract_table(pages):
    if not isinstance(pages, list) or not pages or not all(isinstance(p, str) for p in pages):
        raise ValueError("Diperlukan daftar teks halaman dari PDF atau JSON ekstraksi.")
    rows, warnings, refs, totals, blank = [], [], [], [], []
    previous_ref = None
    for page, raw in enumerate(pages, 1):
        originals = raw.splitlines()
        lines = [" ".join(line.split()) for line in originals]
        headers = [i for i, line in enumerate(lines) if HEADER.fullmatch(line)]
        found = page_references(lines[:headers[0]] if headers else lines)
        refs.extend(found)
        if len(set(refs)) > 1:
            raise ValueError("Ada beberapa nomor faktur. Pisahkan invoice sebelum membuat draf.")
        current = found[0] if found else None
        if not current:
            warnings.append(f"Hal. {page}: nomor faktur belum terbaca.")
        if not raw.strip():
            blank.append(page)
        if len(headers) != 1:
            warnings.append(f"Hal. {page}: tabel tidak dikenali atau ada lebih dari satu tabel.")
            previous_ref = None
            continue
        first = True
        pending = []
        for i in range(headers[0] + 1, len(lines)):
            line = lines[i]
            if not line:
                continue
            if STOP.match(line):
                subtotal = SUBTOTAL.fullmatch(line)
                if subtotal:
                    totals.append(subtotal[1])
                break
            part = (page, i + 1, line, originals[i])
            if first and PACK.fullmatch(line):
                # Only a packaging suffix may cross a repeated page header.
                if (current and current == previous_ref and rows
                        and rows[-1]["halaman"] == page - 1 and "@" not in rows[-1]["nama"]):
                    last = rows[-1]
                    last["nama"] += " " + line
                    last["teks_asli"] += "\n" + originals[i]
                    last["sumber"].append({"halaman": page, "baris": i + 1})
                    warnings.append(f"Barang {last['nomor']}: cek sambungan nama pada halaman {page}.")
                else:
                    warnings.append(f"Hal. {page}, baris {i+1}: periksa keterangan kemasan terpisah.")
                first = False
                continue
            first = False
            if pending and (PACK.fullmatch(line) or TAIL.fullmatch(line)):
                pending.append(part)
            else:
                if pending:
                    warnings.append(f"Hal. {page}, baris {pending[0][1]}: data belum lengkap.")
                pending = [part]
            item = parse_row(pending)
            if item:
                if not item["perkalian_cocok"]:
                    warnings.append(f"Barang {item['nomor']}: kuantitas × harga berbeda dari jumlah.")
                rows.append(item)
                pending = []
        if pending:
            warnings.append(f"Hal. {page}, baris {pending[0][1]}: periksa baris yang tidak terbaca.")
        previous_ref = current
    if not rows:
        raise ValueError("Tidak ada barang yang dikenali. Periksa tata letak, teks PDF atau OCR.")
    sequence = [r["nomor"] for r in rows] == list(range(1, len(rows) + 1))
    if not sequence:
        warnings.append("Nomor barang terlewat, berulang, atau tidak berurutan.")
    with localcontext() as ctx:
        ctx.prec = 80
        total = sum(amount(row["total_teks"]) for row in rows)
    printed = totals[0] if len(totals) == 1 else None
    same = total == amount(printed) if printed is not None else None
    if same is None:
        warnings.append("Subtotal tidak ditemukan atau tidak tunggal.")
    elif not same:
        warnings.append("Penjumlahan barang berbeda dari subtotal tercetak.")
    return {
        "catatan": "Usulan dari teks PDF. Periksa dengan invoice asli. Belum ada validasi pajak.",
        "teks_halaman": pages, "halaman_tanpa_teks": blank,
        "kandidat_referensi": list(dict.fromkeys(refs)), "kandidat_barang": rows,
        "pemeriksaan": {"urutan_cocok": sequence, "subtotal_teks": printed,
                         "subtotal_hitung": str(total), "subtotal_cocok": same,
                         "peringatan": warnings},
    }
