# import-coretax
Proyek untuk membuat file XML pajak keluaran dari dokumen invoice.


## Status
Prototipe lokal membaca teks PDF dan mengusulkan kandidat referensi serta kode satuan untuk ditinjau. Dapat membuat XML faktur keluaran kode 04 dari draf yang selesai ditinjau. Hasilnya belum diuji impor ke Coretax dan belum siap untuk pelaporan tanpa pemeriksaan.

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

## Prototipe: pencarian referensi barang/jasa
Cari kata pada CSV lokal (UTF-8 dengan atau tanpa BOM), misalnya di PowerShell:

`py goods_reference.py "kertas" "C:\path\barang.csv" "C:\path\jasa.csv" --jenis A --limit 10`

`--jenis A` membatasi barang dan `--jenis B` jasa; tanpa opsi mencari keduanya. Semua kata harus cocok tanpa membedakan huruf besar/kecil. Hasil JSON menyertakan sumber dan nomor baris akhir.

Ini hanya pencarian teks, bukan penetapan atau validasi kode Coretax. Pilih dan periksa kode lengkap pada referensi DJP terbaru secara manual.

CSV harus memiliki kolom Goods/Services, Section, Chapter, Group, English, Bahasa. Baris dengan kutip CSV tidak valid atau jumlah kolom salah dilewati dan dilaporkan di `baris_dilewati` sebagai rentang baris fisik.
Kutip tak tertutup dapat menghabiskan beberapa baris, sehingga hasil bisa tidak lengkap. Periksa rentang yang dilewati pada sumber dan perbaiki sumber sebelum mengandalkan pencarian. Jangan menyimpulkan tidak ada kode hanya karena tidak ada hasil.

Jalankan uji: `py -m unittest discover -v`.

## Kebutuhan fasilitas (belum diimplementasikan)
Faktur dengan fasilitas, misalnya kawasan berikat atau kawasan bebas, dapat memerlukan dokumen dari customer. Jenis dan syarat dokumen harus diverifikasi pada aturan DJP yang berlaku untuk transaksi terkait. Rencanakan input dan tinjauan manual; jangan menetapkan fasilitas atau dokumen otomatis dari nama customer.

## Prototipe: draf tinjauan lokal
Simpan JSON keluaran invoice_review, lalu buat draf baru (perintah menolak menimpa file yang sudah ada):

`py invoice_review.py invoice.pdf | Set-Content -Encoding utf8 hasil.json`
`py review_draft.py buat hasil.json draf.json`
`py review_draft.py periksa draf.json`

Draf menyimpan ekstraksi dan usulan asli. Edit `nilai` pada referensi dan tiap barang sesuai tinjauan manusia, lalu ubah status dari `belum_ditinjau` ke `ditinjau`. Kandidat tidak otomatis diterima.
Perintah periksa hanya memeriksa bentuk dasar dan menghitung status; bukan validasi kelengkapan, pajak, kode, atau kesiapan impor. Tidak membuat XML.
Tinjau seluruh invoice, termasuk baris yang mungkin tidak terdeteksi. Ekstraksi dan draf dapat berisi data rahasia; simpan di luar repositori publik.
Draf versi 2 menyediakan `npwp.pembuat_faktur` (pembuat/pemungut) dan `npwp.lawan_transaksi`. Isi `nilai` masing-masing sebagai teks dalam tanda kutip agar nol awal terjaga; jika belum diketahui, biarkan `null` dan `belum_ditinjau`. Setelah memeriksa sumber dan pihaknya, pengguna dapat mengubah `status` menjadi `ditinjau`. NPWP kosong tidak dapat ditandai ditinjau. Pemeriksaan ini bukan validasi NPWP atau format Coretax, dan belum menghasilkan XML. Draf versi 1 tidak memiliki bagian NPWP; buat draf baru dari hasil ekstraksi untuk menggunakan versi 2.

## Prototipe: tinjau faktur Accurate
Untuk PDF teks dengan tata letak tabel penjualan Accurate (No, Nama Barang, Qty, @Harga, Disc, Jumlah, Satuan, PO.No.):

`py tinjau_accurate.py "C:\path\faktur.pdf" "C:\path\draf.json" --html "C:\path\tinjauan.html"`

Sumber boleh berupa PDF atau JSON keluaran invoice_review. Hasilnya draf versi 2 dan, dengan `--html`, halaman tinjauan yang bekerja tanpa internet. File yang sudah ada tidak ditimpa.
Di halaman tinjauan, cocokkan nomor faktur, NPWP, dan tiap barang dengan faktur asli, pilih kode satuan, lalu tandai ditinjau. Unduh draf sebelum menutup halaman karena tidak ada penyimpanan otomatis.
Program memeriksa urutan nomor, kuantitas x harga, dan subtotal, lalu menampilkan peringatan jika berbeda. Angka harus berformat Indonesia (titik ribuan, koma desimal). Satu file untuk satu faktur; baris dengan diskon dan baris tanpa nomor PO belum didukung.
Langkah ini belum memvalidasi pajak atau membuat XML. Simpan draf dan halaman HTML di luar repositori karena memuat data faktur.

## Prototipe: buat XML faktur keluaran
Setelah semua bagian draf versi 2 ditandai ditinjau:

`py buat_xml.py "C:\path\draf.json" "C:\path\faktur.xml" --tanggal 2025-02-02 --nama-pembeli "Pembeli Contoh" --alamat-pembeli "Alamat contoh" --harga-termasuk-ppn`

Gunakan `--harga-belum-ppn` jika harga pada faktur belum memuat PPN; salah satu wajib dipilih. ID TKU bawaan adalah NPWP 16 digit ditambah `000000`; ubah dengan `--idtku-penjual` atau `--idtku-pembeli`. `--email-pembeli` opsional.
Hanya untuk kode transaksi 04, barang (bukan jasa), pembeli ber-NPWP, tanpa diskon dan tanpa PPnBM. DPP nilai lain dihitung 11/12 dari DPP dengan tarif 12%. Kode barang yang kosong ditulis `000000`.
Program menolak draf yang belum selesai ditinjau, NPWP selain 16 digit, satuan tidak dikenal, serta selisih kuantitas x harga atau subtotal. File yang sudah ada tidak ditimpa.
Struktur mengikuti template XML DJP v1.4 dan referensi v1.6.1 (diperiksa 20 Desember 2026). Cocokkan DPP dan PPN dengan faktur asli, dan pastikan kode transaksi serta tarif masih berlaku sebelum impor.

## Pembaruan
Pembaruan proyek ini bertanggal 20 Desember 2026. Coretax dan referensi DJP dapat berubah; periksa sumber resmi dan versi terbaru sebelum digunakan.
Proyek ini belum memeriksa atau memperbarui perubahan secara otomatis.

## Hak cipta
Copyright (c) 2026 sutri278 untuk kode proyek. Data dan dokumen referensi DJP tidak termasuk dalam klaim ini.
