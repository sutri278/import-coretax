import io
import json
from pathlib import Path
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest.mock import patch

from accurate_table import extract_table
from review_draft import check_draft
from tinjau_accurate import main


HEADER = "Nomor Faktur\nSI.2000.01.00001\nNo Nama Barang Qty @Harga Disc JumlahSatuan PO.No.\n"
ROW = "1 Kertas contoh @10Roll 2 1.500,25 3.000,5Dus PO.2000.01.0001"
EXAMPLE = [HEADER + ROW + "\nSub Total 3.000,50\nPPN\n2 " + ROW]


class AccurateTableTests(unittest.TestCase):
    def test_parse_and_stop_at_total(self):
        result = extract_table(EXAMPLE)
        self.assertEqual(result["kandidat_referensi"], ["SI.2000.01.00001"])
        item, = result["kandidat_barang"]
        self.assertEqual(item["nama"], "Kertas contoh @10Roll")
        self.assertEqual((item["jumlah_teks"], item["harga_teks"], item["total_teks"]),
                         ("2", "1.500,25", "3.000,5"))
        self.assertEqual(item["satuan_teks"], "Dus")
        self.assertIsNone(item["saran_satuan"])
        self.assertIsNone(item["kode_barang"])
        self.assertTrue(item["perkalian_cocok"])
        self.assertTrue(result["pemeriksaan"]["subtotal_cocok"])
        self.assertEqual(result["pemeriksaan"]["peringatan"], [])

    def test_wrap_and_page_break(self):
        pages = [HEADER + ROW.replace(" @10Roll 2", "\n@10Roll\n2") +
                 "\n2 Klip kertas 1 3.000,00 3.000Dus PO.002",
                 HEADER + "@20Pcs\n3 Pita @5Roll 1 100,00 100Dus PO.003\nSub Total 6.100,50"]
        result = extract_table(pages)
        self.assertEqual(len(result["kandidat_referensi"]), 1)
        first, second, last = result["kandidat_barang"]
        self.assertEqual(len(first["sumber"]), 3)
        self.assertEqual(second["nama"], "Klip kertas @20Pcs")
        self.assertEqual(second["sumber"][-1], {"halaman": 2, "baris": 4})
        self.assertEqual(last["nomor"], 3)
        self.assertTrue(result["pemeriksaan"]["subtotal_cocok"])
        self.assertIn("Barang 2", result["pemeriksaan"]["peringatan"][0])

    def test_disallow_merging_different_invoices(self):
        with self.assertRaisesRegex(ValueError, "Pisahkan"):
            extract_table([HEADER + ROW, HEADER.replace("00001", "00002") + ROW])

    def test_orphan_pack_is_not_attached_without_same_reference(self):
        result = extract_table([HEADER + ROW.replace(" @10Roll", ""),
                                HEADER.split("\n", 2)[2] + "@10Roll\nSub Total 3.000,50"])
        self.assertEqual(result["kandidat_barang"][0]["nama"], "Kertas contoh")
        self.assertGreaterEqual(len(result["pemeriksaan"]["peringatan"]), 2)

    def test_mismatch_and_missing_item_are_visible(self):
        bad = ROW.replace("1 Kertas", "2 Kertas").replace("3.000,5", "3.001")
        parsed = extract_table([HEADER + bad + "\nSub Total 3.000,50"])
        self.assertFalse(parsed["kandidat_barang"][0]["perkalian_cocok"])
        self.assertFalse(parsed["pemeriksaan"]["urutan_cocok"])
        self.assertFalse(parsed["pemeriksaan"]["subtotal_cocok"])
        self.assertEqual(len(parsed["pemeriksaan"]["peringatan"]), 3)

    def test_reject_ambiguous_formats(self):
        for pages in ([], [None], [""], [ROW], [HEADER + ROW.replace("1.500,25", "1,500.25")],
                      [HEADER + ROW.replace("3.000,5", "100 2.900,5")],
                      [HEADER + ROW.replace(" PO.2000.01.0001", "")]):
            with self.subTest(pages=pages), self.assertRaises(ValueError):
                extract_table(pages)

    def test_partial_pages_and_missing_subtotal(self):
        result = extract_table(["", HEADER + ROW + "\n2 Tidak lengkap"])
        self.assertEqual(result["halaman_tanpa_teks"], [1])
        self.assertIsNone(result["pemeriksaan"]["subtotal_cocok"])
        self.assertTrue(any("baris 5" in w for w in result["pemeriksaan"]["peringatan"]))

    def test_json_input_output_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as temp, redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            src, dst, view = [Path(temp) / name for name in ("in.json", "out.json", "out.html")]
            attack = "</script><img src=x onerror=alert(1)>"
            src.write_text(json.dumps({"teks_halaman": [attack + "\n" + EXAMPLE[0]]}), encoding="utf-8-sig")
            args = list(map(str, (src, dst, "--html", view)))
            self.assertEqual(main(args), 0)
            draft = json.loads(dst.read_text(encoding="utf-8"))
            self.assertEqual(check_draft(draft), 4)
            self.assertIsNone(draft["barang"][0]["nilai"])
            html = view.read_text(encoding="utf-8")
            self.assertNotIn(attack, html)
            payload = html.split('id="data" type="application/json">')[1].split("</script>")[0]
            self.assertEqual(json.loads(payload)["draft"], draft)
            self.assertEqual(main(args), 1)
            self.assertEqual(main([str(dst), str(Path(temp)/"new.json")]), 1)
            self.assertEqual(dst.read_text(encoding="utf-8").strip(), json.dumps(draft, indent=2, ensure_ascii=False))

    def test_pdf_path(self):
        with tempfile.TemporaryDirectory() as temp, redirect_stdout(io.StringIO()):
            with patch("tinjau_accurate.extract_pdf", return_value=EXAMPLE) as read_pdf:
                dst = Path(temp) / "out.json"
                self.assertEqual(main(["dummy.PDF", str(dst)]), 0)
                read_pdf.assert_called_once_with(Path("dummy.PDF"))
                self.assertEqual(check_draft(json.loads(dst.read_text(encoding="utf-8"))), 4)
