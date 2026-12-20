# Copyright (c) 2026 sutri278
"""Build a Coretax output-invoice XML from one fully reviewed draft (code 04 only)."""
import argparse
from datetime import date
from decimal import Decimal, ROUND_HALF_UP, localcontext
import json
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET

from accurate_table import NUM, amount
from invoice_review import load_units
from review_draft import check_draft

XSI = "http://www.w3.org/2001/XMLSchema-instance"
CENT = Decimal("0.01")
# Code 04: other tax base = 11/12 of the tax base, at the 12% rate.
BASE_NUM, BASE_DEN, VAT_RATE = 11, 12, 12
INCLUSIVE = Decimal("1.11")


def clean_text(value, label):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{label} wajib diisi.")
    if any(ord(char) < 32 or 0xD800 <= ord(char) <= 0xDFFF or ord(char) in (0xFFFE, 0xFFFF)
           for char in value):
        raise ValueError(f"{label} memuat karakter yang tidak didukung.")
    return value.strip()


def tax_id(value, label):
    digits = re.sub(r"[ .\-]", "", clean_text(value, label))
    if not re.fullmatch(r"[0-9]{16}", digits):
        raise ValueError(f"{label} harus 16 digit. NPWP 15 digit tidak diubah otomatis.")
    if not digits.strip("0"):
        raise ValueError(f"{label} tidak boleh nol semua.")
    return digits


def branch_id(value, owner, label):
    if value is None:
        return owner + "000000"
    if not re.fullmatch(r"[0-9]{22}", value):
        raise ValueError(f"{label} harus 22 digit.")
    return value


def number(value, label):
    text = clean_text(value, label)
    if len(text) > 30 or not re.fullmatch(NUM, text):
        raise ValueError(f"{label} harus berformat Indonesia, misalnya 1.500,25.")
    result = amount(text)
    if result <= 0:
        raise ValueError(f"{label} harus lebih dari nol.")
    return result


def money(value):
    return value.quantize(CENT, rounding=ROUND_HALF_UP)


def plain(value):
    text = format(value, "f")
    return text.rstrip("0").rstrip(".") if "." in text else text


def build_item(item, position, units, inclusive):
    label = f"Barang {position}"
    if not isinstance(item, dict):
        raise ValueError(f"{label} belum memiliki nilai tinjauan.")
    quantity = number(item.get("jumlah_teks"), f"{label}: kuantitas")
    price = number(item.get("harga_teks"), f"{label}: harga satuan")
    total = number(item.get("total_teks"), f"{label}: jumlah")
    if quantity != money(quantity):
        raise ValueError(f"{label}: kuantitas maksimal dua angka desimal.")
    # Discounts are not part of the draft, so a difference must not be absorbed silently.
    if money(quantity * price) != money(total):
        raise ValueError(f"{label}: kuantitas x harga berbeda dari jumlah.")
    if item.get("kode_satuan") not in units:
        raise ValueError(f"{label}: kode satuan tidak dikenal.")
    code = item.get("kode_barang")
    if code is None:
        code = "000000"
    if not isinstance(code, str) or not re.fullmatch(r"[0-9]{6}", code):
        raise ValueError(f"{label}: kode barang harus 6 digit.")
    divisor = INCLUSIVE if inclusive else Decimal(1)
    base = total / divisor
    other = base * BASE_NUM / BASE_DEN
    vat = other * VAT_RATE / 100
    fields = {
        "Opt": "A", "Code": code, "Name": clean_text(item.get("nama"), f"{label}: nama"),
        "Unit": item["kode_satuan"], "Price": plain(money(price / divisor)),
        "Qty": plain(quantity), "TotalDiscount": "0", "TaxBase": plain(money(base)),
        "OtherTaxBase": plain(money(other)), "VATRate": str(VAT_RATE),
        "VAT": plain(money(vat)), "STLGRate": "0", "STLG": "0",
    }
    return fields, total, money(base), money(vat)


def build_xml(draft, *, invoice_date, buyer_name, buyer_address, inclusive,
              buyer_email="", seller_branch=None, buyer_branch=None):
    """Return (xml bytes, summary). Every section must already be reviewed."""
    pending = check_draft(draft)
    if draft["versi"] != 2:
        raise ValueError("Gunakan draf versi 2.")
    if pending:
        raise ValueError(f"{pending} bagian belum ditinjau. Selesaikan tinjauan dahulu.")
    if not draft["barang"]:
        raise ValueError("Draf tidak memuat barang.")
    if inclusive not in (True, False):
        raise ValueError("Tentukan apakah harga sudah termasuk PPN.")
    if invoice_date > date.today():
        raise ValueError("Tanggal faktur tidak boleh di masa depan.")
    seller = tax_id(draft["npwp"]["pembuat_faktur"]["nilai"], "NPWP pembuat faktur")
    buyer = tax_id(draft["npwp"]["lawan_transaksi"]["nilai"], "NPWP lawan transaksi")
    units = {unit["kode"] for unit in load_units()}
    with localcontext() as ctx:
        ctx.prec = 80
        built = [build_item(section.get("nilai"), i, units, inclusive)
                 for i, section in enumerate(draft["barang"], 1)]
        total = sum(item[1] for item in built)
        check = draft["ekstraksi"].get("pemeriksaan")
        printed = check.get("subtotal_teks") if isinstance(check, dict) else None
        if printed is not None and number(printed, "Subtotal tercetak") != total:
            raise ValueError("Jumlah barang berbeda dari subtotal tercetak pada faktur.")
        summary = {"barang": len(built), "jumlah": total, "dpp": sum(i[2] for i in built),
                   "ppn": sum(i[3] for i in built), "subtotal_diperiksa": printed is not None}

    ET.register_namespace("xsi", XSI)
    root = ET.Element("TaxInvoiceBulk", {f"{{{XSI}}}noNamespaceSchemaLocation": "TaxInvoice.xsd"})
    ET.SubElement(root, "TIN").text = seller
    invoice = ET.SubElement(ET.SubElement(root, "ListOfTaxInvoice"), "TaxInvoice")
    header = {
        "TaxInvoiceDate": invoice_date.isoformat(), "TaxInvoiceOpt": "Normal", "TrxCode": "04",
        "AddInfo": "", "CustomDoc": "", "CustomDocMonthYear": "",
        "RefDesc": clean_text(draft["referensi"].get("nilai"), "Nomor faktur"),
        "FacilityStamp": "", "SellerIDTKU": branch_id(seller_branch, seller, "ID TKU penjual"),
        "BuyerTin": buyer, "BuyerDocument": "TIN", "BuyerCountry": "IDN",
        "BuyerDocumentNumber": "-", "BuyerName": clean_text(buyer_name, "Nama pembeli"),
        # "Adress" is the spelling used by the DJP template.
        "BuyerAdress": clean_text(buyer_address, "Alamat pembeli"),
        "BuyerEmail": clean_text(buyer_email, "Email pembeli") if buyer_email else "",
        "BuyerIDTKU": branch_id(buyer_branch, buyer, "ID TKU pembeli"),
    }
    for tag, text in header.items():
        ET.SubElement(invoice, tag).text = text
    goods = ET.SubElement(invoice, "ListOfGoodService")
    for fields, *_ in built:
        node = ET.SubElement(goods, "GoodService")
        for tag, text in fields.items():
            ET.SubElement(node, tag).text = text
    ET.indent(root, "\t")
    return ET.tostring(root, encoding="utf-8", xml_declaration=True) + b"\n", summary


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Buat XML faktur keluaran kode 04 dari draf yang selesai ditinjau.")
    parser.add_argument("draf", type=Path)
    parser.add_argument("xml", type=Path, help="Lokasi XML baru di luar repositori")
    parser.add_argument("--tanggal", required=True, help="Tanggal faktur, YYYY-MM-DD")
    parser.add_argument("--nama-pembeli", required=True)
    parser.add_argument("--alamat-pembeli", required=True)
    parser.add_argument("--email-pembeli", default="")
    parser.add_argument("--idtku-penjual", help="22 digit; bawaan NPWP + 000000")
    parser.add_argument("--idtku-pembeli", help="22 digit; bawaan NPWP + 000000")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--harga-termasuk-ppn", dest="inclusive", action="store_true")
    mode.add_argument("--harga-belum-ppn", dest="inclusive", action="store_false")
    args = parser.parse_args(argv)
    try:
        if args.xml.suffix.lower() != ".xml":
            raise ValueError("Gunakan ekstensi .xml untuk hasil.")
        draft = json.loads(args.draf.read_text(encoding="utf-8-sig"))
        content, summary = build_xml(
            draft, invoice_date=date.fromisoformat(args.tanggal), buyer_name=args.nama_pembeli,
            buyer_address=args.alamat_pembeli, buyer_email=args.email_pembeli,
            seller_branch=args.idtku_penjual, buyer_branch=args.idtku_pembeli,
            inclusive=args.inclusive)
        with args.xml.open("xb") as target:
            target.write(content)
    except FileExistsError:
        print(f"Gagal membuat XML: file sudah ada: {args.xml.name}", file=sys.stderr)
        return 1
    except (OSError, ValueError) as error:
        print(f"Gagal membuat XML: {error}", file=sys.stderr)
        return 1
    print(f"{summary['barang']} barang. DPP {summary['dpp']}, PPN {summary['ppn']}.")
    if not summary["subtotal_diperiksa"]:
        print("Subtotal faktur tidak terbaca. Cocokkan jumlah barang secara manual.")
    print("Cocokkan DPP dan PPN dengan faktur asli, lalu periksa hasil impor di Coretax.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
