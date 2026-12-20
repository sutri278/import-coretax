import unittest
from invoice_review import load_units, suggest_unit, reference_candidates

class InvoiceReviewTests(unittest.TestCase):
    def test_unit_reference(self):
        units = load_units()
        self.assertEqual(len(units), 39)
        self.assertEqual(len({u["kode"] for u in units}), 39)
        self.assertEqual(suggest_unit(" PCS ")["kode"], "UM.0021")
        self.assertEqual(suggest_unit("kg")["kode"], "UM.0003")
        self.assertEqual(suggest_unit("lembar")["kode"], "UM.0020")
        self.assertIsNone(suggest_unit("satuan tidak"))

    def test_reference_candidates(self):
        source = "Invoice No: INV-001\nNo Faktur: FK/02\nInvoice No: INV-001"
        self.assertEqual(reference_candidates(source), ["INV-001", "FK/02"])
        self.assertEqual(reference_candidates("Invoice tanpa nomor"), [])

    def test_pdf_blank_and_encrypted(self):
        from tempfile import TemporaryDirectory
        from pathlib import Path
        from pypdf import PdfWriter
        from invoice_review import extract_pdf
        with TemporaryDirectory() as temp:
            path = Path(temp) / "blank.pdf"
            writer = PdfWriter()
            writer.add_blank_page(width=100, height=100)
            writer.write(path)
            self.assertEqual(extract_pdf(path), [""])
            encrypted = Path(temp) / "encrypted.pdf"
            writer.encrypt("test")
            writer.write(encrypted)
            with self.assertRaises(ValueError):
                extract_pdf(encrypted)
