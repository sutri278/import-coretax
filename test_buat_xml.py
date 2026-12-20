import copy
import io
import json
from contextlib import redirect_stderr, redirect_stdout
from datetime import date, timedelta
from pathlib import Path
import tempfile
import unittest
import xml.etree.ElementTree as ET

from buat_xml import build_xml, main
from review_draft import make_draft

SELLER, BUYER = "0000000000000017", "0000000000000025"
OPTIONS = {"invoice_date": date(2025, 2, 2), "buyer_name": "Pembeli Contoh",
           "buyer_address": "Alamat contoh", "inclusive": True}
HEADER = ("TaxInvoiceDate TaxInvoiceOpt TrxCode AddInfo CustomDoc CustomDocMonthYear RefDesc "
          "FacilityStamp SellerIDTKU BuyerTin BuyerDocument BuyerCountry BuyerDocumentNumber "
          "BuyerName BuyerAdress BuyerEmail BuyerIDTKU ListOfGoodService").split()
GOODS = ("Opt Code Name Unit Price Qty TotalDiscount TaxBase OtherTaxBase VATRate VAT "
         "STLGRate STLG").split()


def reviewed():
    draft = make_draft({"kandidat_barang": [{}], "pemeriksaan": {"subtotal_teks": "2.220,00"}})
    draft["referensi"]["nilai"] = "INV-001"
    draft["npwp"]["pembuat_faktur"]["nilai"] = SELLER
    draft["npwp"]["lawan_transaksi"]["nilai"] = BUYER
    draft["barang"][0]["nilai"] = {
        "nama": "Kertas & <contoh>", "jumlah_teks": "2", "harga_teks": "1.110,00",
        "total_teks": "2.220", "satuan_teks": "Dus", "kode_barang": None, "kode_satuan": "UM.0037"}
    for section in (draft["referensi"], *draft["npwp"].values(), *draft["barang"]):
        section["status"] = "ditinjau"
    return draft


class BuildXmlTests(unittest.TestCase):
    def test_structure_and_inclusive_amounts(self):
        content, summary = build_xml(reviewed(), **OPTIONS)
        root = ET.fromstring(content)
        self.assertEqual((root.tag, root.findtext("TIN")), ("TaxInvoiceBulk", SELLER))
        invoice = root.find("ListOfTaxInvoice/TaxInvoice")
        self.assertEqual([node.tag for node in invoice], HEADER)
        item = invoice.find("ListOfGoodService/GoodService")
        self.assertEqual([node.tag for node in item], GOODS)
        self.assertEqual(invoice.findtext("TaxInvoiceDate"), "2025-02-02")
        self.assertEqual(invoice.findtext("SellerIDTKU"), SELLER + "000000")
        self.assertEqual(invoice.findtext("BuyerIDTKU"), BUYER + "000000")
        self.assertEqual({k: item.findtext(k) for k in GOODS}, {
            "Opt": "A", "Code": "000000", "Name": "Kertas & <contoh>", "Unit": "UM.0037",
            "Price": "1000", "Qty": "2", "TotalDiscount": "0", "TaxBase": "2000",
            "OtherTaxBase": "1833.33", "VATRate": "12", "VAT": "220", "STLGRate": "0", "STLG": "0"})
        self.assertEqual((str(summary["dpp"]), str(summary["ppn"])), ("2000.00", "220.00"))

    def test_exclusive_amounts(self):
        content, _ = build_xml(reviewed(), **{**OPTIONS, "inclusive": False})
        item = ET.fromstring(content).find(".//GoodService")
        self.assertEqual([item.findtext(k) for k in ("Price", "TaxBase", "OtherTaxBase", "VAT")],
                         ["1110", "2220", "2035", "244.2"])

    def test_every_section_must_be_reviewed(self):
        for pick in (lambda d: d["referensi"], lambda d: d["npwp"]["lawan_transaksi"],
                     lambda d: d["barang"][0]):
            draft = reviewed()
            pick(draft)["status"] = "belum_ditinjau"
            with self.assertRaisesRegex(ValueError, "belum ditinjau"):
                build_xml(draft, **OPTIONS)

    def test_reject_bad_items(self):
        for key, value in (("jumlah_teks", "3"), ("harga_teks", "1,110.00"), ("total_teks", "0"),
                           ("kode_satuan", "UM.9999"), ("kode_satuan", None), ("nama", None),
                           ("kode_barang", "12"), ("nama", "baris\nbaru")):
            draft = reviewed()
            draft["barang"][0]["nilai"][key] = value
            with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                build_xml(draft, **OPTIONS)

    def test_reject_subtotal_difference_and_empty_items(self):
        draft = reviewed()
        draft["ekstraksi"]["pemeriksaan"]["subtotal_teks"] = "2.221"
        with self.assertRaisesRegex(ValueError, "subtotal"):
            build_xml(draft, **OPTIONS)
        draft = reviewed()
        draft["barang"] = []
        with self.assertRaises(ValueError):
            build_xml(draft, **OPTIONS)
        draft = reviewed()
        del draft["ekstraksi"]["pemeriksaan"]
        self.assertFalse(build_xml(draft, **OPTIONS)[1]["subtotal_diperiksa"])

    def test_tax_ids_and_header(self):
        for value in ("000000000000017", "0000000000000000", "abc"):
            draft = reviewed()
            draft["npwp"]["pembuat_faktur"]["nilai"] = value
            with self.subTest(value=value), self.assertRaises(ValueError):
                build_xml(draft, **OPTIONS)
        for change in ({"buyer_name": " "}, {"buyer_address": ""}, {"seller_branch": "1"},
                       {"invoice_date": date.today() + timedelta(days=2)}, {"inclusive": None}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                build_xml(reviewed(), **{**OPTIONS, **change})

    def test_input_is_not_changed(self):
        draft = reviewed()
        before = copy.deepcopy(draft)
        build_xml(draft, **OPTIONS)
        self.assertEqual(draft, before)

    def test_cli_writes_once(self):
        with tempfile.TemporaryDirectory() as temp, redirect_stdout(io.StringIO()), \
                redirect_stderr(io.StringIO()):
            src, dst = Path(temp) / "draf.json", Path(temp) / "hasil.xml"
            src.write_text(json.dumps(reviewed()), encoding="utf-8-sig")
            args = [str(src), str(dst), "--tanggal", "2025-02-02", "--nama-pembeli", "Pembeli Contoh",
                    "--alamat-pembeli", "Alamat contoh"]
            with self.assertRaises(SystemExit):
                main(args)  # The price basis must be explicit.
            self.assertEqual(main(args + ["--harga-termasuk-ppn"]), 0)
            original = dst.read_bytes()
            self.assertEqual(main(args + ["--harga-belum-ppn"]), 1)
            self.assertEqual(dst.read_bytes(), original)


if __name__ == "__main__":
    unittest.main()
