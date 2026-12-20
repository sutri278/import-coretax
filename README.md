# import-coretax
Proyek untuk membuat file XML pajak keluaran dari dokumen invoice.


## Status
Proyek masih tahap perencanaan. Belum ada pembaca invoice, generator XML, atau validasi Coretax; belum siap digunakan untuk pelaporan.

## Tujuan
Mengubah dokumen invoice menjadi data faktur pajak keluaran untuk ditinjau pengguna dan diekspor ke XML sesuai format Coretax DJP yang berlaku.

## Alur yang direncanakan
1. Baca invoice dalam format yang disepakati.
2. Ekstrak data dan tampilkan hasil untuk koreksi manual; jangan menebak nilai yang tidak tersedia.
3. Validasi field, detail barang atau jasa, angka dan kode terhadap template DJP versi terkini.
4. Buat XML dan periksa sebelum impor. Pengunggahan dan tanda tangan tetap dilakukan pengguna di Coretax.

## Pengembangan
Format invoice dan contoh XML perlu dikonfirmasi sebelum implementasi. Gunakan contoh fiktif untuk pengujian; jangan memasukkan invoice atau identitas pajak nyata ke repositori publik.

## Referensi
Panduan DJP: https://www.pajak.go.id/id/coretaxpedia/step-by-step-xml
Panduan ini menjelaskan template Faktur Keluaran, konversi ke XML, impor, dan tanda tangan di Coretax. Periksa template dan aturan terbaru sebelum penggunaan.
