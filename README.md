# import-coretax
Proyek untuk membuat file XML pajak keluaran dari dokumen invoice.


## Status
Prototipe lokal membaca teks PDF dan mengusulkan kandidat referensi serta kode satuan untuk ditinjau. Belum membuat atau memvalidasi XML Coretax dan belum siap untuk pelaporan.

## Tujuan
Mengubah dokumen invoice menjadi data faktur pajak keluaran untuk ditinjau pengguna dan diekspor ke XML sesuai format Coretax DJP yang berlaku.

## Alur yang direncanakan
1. Baca invoice dalam format yang disepakati.
2. Ekstrak data dan tampilkan hasil untuk koreksi manual; jangan menebak nilai yang tidak tersedia.
3. Validasi field, detail barang atau jasa, angka dan kode terhadap template DJP versi terkini.
4. Buat XML dan periksa sebelum impor. Pengunggahan dan tanda tangan tetap dilakukan pengguna di Coretax.

## Pengembangan
Uji beragam layout invoice dan validasi terhadap template DJP terbaru diperlukan sebelum pembuatan XML. Gunakan contoh fiktif untuk pengujian; jangan masukkan invoice atau identitas pajak nyata ke repositori publik.

## Referensi
Panduan DJP: https://www.pajak.go.id/id/coretaxpedia/step-by-step-xml
Panduan ini menjelaskan template Faktur Keluaran, konversi ke XML, impor, dan tanda tangan di Coretax. Periksa template dan aturan terbaru sebelum penggunaan.


## Prototipe: tinjau PDF
Dependensi: Python dan pypdf (diuji dengan versi 7.1.0). Instal dengan `py -m pip install -r requirements.txt`.
Jalankan: `py invoice_review.py "C:\path\invoice.pdf" --unit pcs`
Hasil JSON di layar memuat teks per halaman, kandidat referensi, halaman tanpa teks, dan saran satuan yang diberikan lewat `--unit` (dapat diulang).
Hasil adalah usulan, bukan data tervalidasi. Nomor referensi dan satuan harus diperiksa; satuan yang tidak dikenal menghasilkan null.
PDF scan memerlukan OCR dan PDF terenkripsi belum didukung. Kandidat barang hanya untuk tabel teks dengan header dikenal dan pemisah konsisten (|, tab, atau dua spasi); urutan kolom boleh berbeda.
Baris tanpa header, multiline, atau berstruktur lain bisa terlewat. Periksa semua kandidat dan seluruh invoice, termasuk jumlah dan satuan. Kode barang tetap null hingga cocok dengan referensi terverifikasi; nominal, pajak, dan XML belum dibuat otomatis.
Teks dan hasil dapat memuat data rahasia. Simpan di luar repositori publik dan jangan unggah invoice atau output nyata.
Uji: `py -B -m unittest -v` (memakai data fiktif dan PDF sementara).
Satuan berasal dari REF-General workbook DJP Sample Faktur PK Template v1.6.1; periksa versi terbaru di https://pajak.go.id/id/kenali-coretax/spt-tahunan/template-xml.
