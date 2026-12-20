import tempfile
import unittest
from pathlib import Path
from goods_reference import load_reference, search_reference

HEADER = "Goods/Services, Section, Chapter, Group, English, Bahasa\n"

class ReferenceTests(unittest.TestCase):
    def test_search_and_skips(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "ref.csv"
            path.write_text(HEADER + 'A,01,02,03,"Paper, white",Kertas putih\n' + 'A,01,02,03,"bad"quote,x\n' + 'B,04,05,06,Paper service,Jasa kertas\n' + 'A,too,few\n' + 'A,1,2,3,extra,kolom,more\n', encoding="utf-8")
            rows, skipped = load_reference([path])
            self.assertEqual([r["baris_akhir"] for r in rows], [2, 4])
            self.assertEqual([(s["awal"], s["akhir"]) for s in skipped], [(3, 3), (5, 5), (6, 6)])
            self.assertEqual(len(search_reference(rows, "KERTAS putih", "A")), 1)
            self.assertEqual(len(search_reference(rows, "paper", "B")), 1)
            self.assertEqual(search_reference(rows, "paper", "Z"), [])
            with self.assertRaises(ValueError):
                search_reference(rows, " ")
    def test_multiline_and_invalid_header(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "ref.csv"
            path.write_text(HEADER + 'A,1,2,3,"multi\nline",teks\n', encoding="utf-8-sig")
            rows, skipped = load_reference([path])
            self.assertEqual(skipped, [])
            self.assertEqual(rows[0]["baris_akhir"], 3)
            self.assertEqual(rows[0]["English"].splitlines(), ["multi", "line"])
            path.write_text("wrong,header\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                load_reference([path])
    def test_trailing_spaces_and_recovery(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "ref.csv"
            path.write_text(HEADER + '"A","01","02","03","quoted","barang" \t\n' + 'A,1,2,3,"inside ""quote""   \nnext",teks\n' + 'A,1,2,3,"oops"bad,"unterminated\n' + '"B","1","2","3","after","jasa" \n', encoding="utf-8")
            rows, skipped = load_reference([path])
            self.assertEqual([r["baris_akhir"] for r in rows], [2, 4, 6])
            self.assertEqual(rows[1]["English"].splitlines(), ['inside "quote"   ', "next"])
            self.assertEqual([(s["awal"], s["akhir"]) for s in skipped], [(5, 5)])