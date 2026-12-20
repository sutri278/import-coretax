# Copyright (c) 2026 sutri278
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from review_draft import check_draft, make_draft

class TestReviewDraft(unittest.TestCase):
    def test_unreviewed_candidates_are_preserved(self):
        source = {"kandidat_barang": [{"nama": "Kertas", "jumlah_teks": "2"}], "kandidat_referensi": ["INV-1"]}
        draft = make_draft(source)
        self.assertEqual(draft["ekstraksi"], source)
        self.assertEqual(draft["barang"][0]["usulan"], source["kandidat_barang"][0])
        self.assertIsNone(draft["barang"][0]["nilai"])
        self.assertEqual(check_draft(draft), 4)

    def test_status_and_bad_data(self):
        draft = make_draft({"kandidat_barang": []})
        self.assertEqual(check_draft(draft), 3)
        draft["referensi"]["status"] = "ditinjau"
        self.assertEqual(check_draft(draft), 2)
        draft["referensi"]["status"] = "otomatis"
        with self.assertRaises(ValueError):
            check_draft(draft)
        with self.assertRaises(ValueError):
            make_draft({"kandidat_barang": [None]})

    def test_cli_bom_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as folder:
            src = Path(folder) / "input.json"
            dst = Path(folder) / "draft.json"
            src.write_text(json.dumps({"kandidat_barang": []}), encoding="utf-8-sig")
            cmd = [sys.executable, str(Path(__file__).with_name("review_draft.py")), "buat", str(src), str(dst)]
            first = subprocess.run(cmd, capture_output=True, text=True)
            self.assertEqual(first.returncode, 0, first.stderr)
            original = dst.read_bytes()
            second = subprocess.run(cmd, capture_output=True, text=True)
            self.assertNotEqual(second.returncode, 0)
            self.assertEqual(dst.read_bytes(), original)
    def test_manual_npwp(self):
        draft = make_draft({"kandidat_barang": []})
        npwp = draft["npwp"]
        self.assertEqual(set(npwp), {"pembuat_faktur", "lawan_transaksi"})
        self.assertIsNone(npwp["pembuat_faktur"]["nilai"])
        npwp["pembuat_faktur"]["status"] = "ditinjau"
        with self.assertRaises(ValueError):
            check_draft(draft)
        npwp["pembuat_faktur"]["nilai"] = "0012345678901234"
        self.assertEqual(check_draft(draft), 2)
        self.assertEqual(npwp["pembuat_faktur"]["nilai"], "0012345678901234")
        npwp["lawan_transaksi"]["nilai"] = 123
        with self.assertRaises(ValueError):
            check_draft(draft)
        npwp["lawan_transaksi"]["nilai"] = "   "
        with self.assertRaises(ValueError):
            check_draft(draft)
        del draft["npwp"]
        with self.assertRaises(ValueError):
            check_draft(draft)
        draft["versi"] = 1
        self.assertEqual(check_draft(draft), 1)