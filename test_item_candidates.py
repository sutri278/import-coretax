import unittest
from item_candidates import item_candidates

class ItemCandidateTests(unittest.TestCase):
    def test_reordered_pipe_columns_and_total(self):
        pages = ["Qty | Unit | Description\n2 | pcs | Widget A\n7 | kg | Total\n8 | kg | Not an item"]
        items = item_candidates(pages)
        self.assertEqual(len(items), 1)
        self.assertEqual((items[0]["nama"], items[0]["jumlah_teks"], items[0]["satuan_teks"]), ("Widget A", "2", "pcs"))
        self.assertEqual((items[0]["halaman"], items[0]["baris"]), (1, 2))

    def test_spaces_tabs_and_missing_header(self):
        pages = ["Nama Barang  Qty  Satuan\nBaut  1,5  kg", "Washer  7  pcs", "UOM\tQuantity\tDescription\npcs\t4\tPlate"]
        items = item_candidates(pages)
        self.assertEqual([item["nama"] for item in items], ["Baut", "Plate"])
        self.assertEqual([item["halaman"] for item in items], [1, 3])
        self.assertEqual(items[0]["jumlah_teks"], "1,5")
        self.assertEqual(items[1]["satuan_teks"], "pcs")

    def test_invalid_and_ambiguous_rows(self):
        pages = ["Item | Qty | Qty\nBolt | 2 | 3", "Item | Qty\nBolt | unknown\nNut | 4"]
        items = item_candidates(pages)
        self.assertEqual(len(items), 1)
        self.assertEqual((items[0]["nama"], items[0]["satuan_teks"]), ("Nut", ""))
    def test_cli_keeps_code_unset(self):
        import io, json
        from unittest.mock import patch
        from contextlib import redirect_stdout
        import invoice_review
        out = io.StringIO()
        with patch("sys.argv", ["invoice_review.py", "dummy.pdf"]):
            with patch("invoice_review.extract_pdf", return_value=["Item | Qty | Unit\nBolt | 2 | pcs"]), redirect_stdout(out):
                self.assertEqual(invoice_review.main(), 0)
                result = json.loads(out.getvalue())
                self.assertEqual(result["kandidat_barang"][0]["nama"], "Bolt")
                self.assertIsNone(result["kandidat_barang"][0]["kode_barang"])
