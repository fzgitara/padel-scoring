# Padel Auto-Scoring: Design Spec

Status: draft untuk direview. Belum ada kode.

## 1. Tujuan

Aplikasi yang memakai kamera untuk mendeteksi jalannya pertandingan padel dan menghitung skor otomatis.

- Pengguna pertama: klub padel milik Cecha, **1 lapangan**.
- Rencana jangka panjang: dijual ke klub lain.
- Dev machine: MacBook Pro M1 Pro, 16 GB.

### Kriteria sukses

1. Dari rekaman satu pertandingan penuh, sistem mengusulkan pemenang tiap poin dengan akurasi yang terukur (target di bagian 7).
2. Operator bisa mengoreksi skor dalam satu tap kalau AI salah, sehingga pertandingan tidak pernah "macet".
3. Skor tampil jelas di layar (TV lapangan atau layar perangkat).
4. Hasil tahap prototipe cukup untuk memutuskan bungkus akhir: iOS atau desktop (bagian 6).

### Di luar scope (YAGNI)

- Multi-lapangan, multi-kamera, cloud, akun pemain, leaderboard.
- Analitik (heatmap, statistik pukulan), highlight otomatis, streaming.
- Dukungan kamera apa saja. Hanya satu posisi kamera standar.

## 2. Asumsi dan hal yang belum pasti

Asumsi (koreksi kalau salah):
- Satu kamera tetap, elevasi tinggi di belakang salah satu baseline, melihat seluruh lapangan, 1080p/60fps.
- Pemain 2 lawan 2 (doubles). Singles tidak jadi target awal.
- Aturan skor yang dipakai klub: **perlu dikonfirmasi** (lihat bagian 8).

Risiko teknis terbesar (urut):
1. **Deteksi bola**: kecil, cepat, motion blur, kadang tersembunyi pemain.
2. **Deteksi bounce dan kontak dinding/kaca**: dari satu kamera hanya ada informasi 2D. Pantulan di lantai vs dinding harus disimpulkan dari lintasan.
3. **Aturan padel**: bola boleh memantul di dinding setelah memantul di lantai, sehingga "bounce kedua" dan "out" tidak sesederhana tenis.

## 3. Pendekatan

Sistem dipisah jadi modul dengan antarmuka sempit, supaya bisa dites sendiri dan dipindah platform.

```
video/kamera -> [Frame source]
                    |
             [Court calibration]  (homografi, 4 sudut lapangan)
                    |
        [Player detector]   [Ball tracker]
                    |             |
                 [Event detector] (bounce lantai, kontak dinding, hit pemain)
                    |
              [Rule engine]  <-- murni logika, tanpa CV
                    |
              [Match state]  -> UI scoreboard + koreksi manual
```

Prinsip:
- **Rule engine adalah modul murni** (input: event "poin untuk tim X", output: skor). Tidak bergantung pada CV, dites unit-test penuh. Rule engine plus input manual sudah berguna sebagai scoreboard, jadi ini juga jaring pengaman.
- **Model sebagai file ONNX**, bukan terikat framework, supaya bisa dikonversi ke Core ML kalau memilih iOS.
- Event detector menghasilkan **usulan** dengan skor keyakinan. Keyakinan rendah ditandai untuk dikonfirmasi operator.
- Kode sederhana; tanpa fallback atau backward compatibility kecuali dibutuhkan.

### Stack prototipe

- Python 3.12, OpenCV, Ultralytics YOLO (pemain), model pelacak bola (kandidat: TrackNet-style atau YOLO yang di-fine-tune), ONNX Runtime / PyTorch MPS di Mac.
- Pengujian: pytest. Semua eksperimen CV dijalankan pada **rekaman video**, bukan kamera live.
- UI belum dipilih sampai tahap 6.

## 4. Tahapan

Tiap tahap punya hasil yang bisa diperiksa. Lanjut ke tahap berikutnya hanya kalau tahap sebelumnya lolos.

**Tahap 0: Data.** Rekam 2-3 pertandingan (atau sesi latihan) pakai HP di tripod, posisi tetap, 1080p/60fps. Catat skor sebenarnya per poin secara manual sebagai ground truth. Hasil: dataset video plus berkas anotasi poin (timestamp, pemenang poin).

**Tahap 1: Rule engine.** Implementasi aturan skor padel sebagai modul murni dengan unit test. Hasil: skor yang benar untuk rangkaian poin apa pun, termasuk deuce/golden point, tie-break, dan set. Bisa dipakai sebagai scoreboard manual.

**Tahap 2: Kalibrasi lapangan.** Operator klik 4 sudut lapangan, sistem menghitung homografi sehingga posisi pixel bisa dipetakan ke koordinat lapangan. Hasil: overlay garis lapangan pada video yang cocok secara visual.

**Tahap 3: Deteksi pemain dan bola.** Deteksi 4 pemain dan lacak bola per frame. Hasil: lintasan bola dan posisi pemain di koordinat lapangan, diukur terhadap anotasi manual pada sampel frame.

**Tahap 4: Deteksi event.** Dari lintasan: bounce lantai (sisi mana), kontak dinding/kaca, pukulan pemain. Hasil: daftar event bertimestamp, dibandingkan dengan anotasi.

**Tahap 5: Poin otomatis.** Gabungkan event dengan aturan padel untuk mengusulkan pemenang poin, lalu kirim ke rule engine. Hasil: akurasi poin pada rekaman pertandingan penuh terhadap ground truth.

**Tahap 6: Keputusan bungkus dan UI.** Pilih iOS atau desktop berdasarkan data tahap 3-5 (bagian 6), lalu bangun UI scoreboard dan koreksi manual.

**Tahap 7: Real-time dan packaging.** Pastikan jalan live pada perangkat target, termasuk sesi 90 menit (panas, memori). Lisensi dan instalasi untuk klub lain.

## 5. Penanganan kesalahan

- AI salah atau ragu: operator mengoreksi satu poin (tambah, kurangi, tukar pemenang). Rule engine menghitung ulang dari riwayat poin, jadi koreksi tidak merusak state.
- Bola hilang beberapa frame: tidak langsung dianggap poin. Poin baru diusulkan setelah pola akhir rally yang konsisten (bola mati/bounce ganda/keluar).
- Kamera bergeser: kalibrasi perlu diulang. Sistem memberi peringatan kalau garis lapangan tidak lagi cocok.
- Semua keputusan AI dicatat bersama klip pendek, untuk menganalisis kesalahan dan memperbaiki model.

## 6. Kriteria memilih bungkus akhir (iOS vs desktop)

Diputuskan di Tahap 6, bukan sekarang. Model diekspor ke ONNX sehingga kedua jalur terbuka.

| Faktor | iOS (iPad/iPhone) | Desktop (Mac mini / PC GPU) |
|---|---|---|
| Hardware per lapangan | Satu perangkat (kamera+komputasi) | Kamera + komputer |
| Stack | Swift, Core ML, Vision (baru bagi Cecha) | Python + UI web (dikenal) |
| Sesi panjang | Risiko panas/throttling | Stabil |
| Distribusi | App Store, langganan | Installer + lisensi |
| Fleksibilitas | Satu kamera | Bisa multi-kamera, TV permanen |

Aturan keputusan (usulan):
- Jika model bola berjalan >= 30 fps di perangkat iOS yang realistis dan stabil pada 60+ menit, iOS menjadi pilihan utama untuk pasar klub kecil.
- Jika butuh resolusi/fps lebih tinggi atau lebih dari satu kamera, desktop.

### Target perangkat iOS (usulan, diverifikasi di Tahap 6)

Angka di bawah belum diukur. Batas sebenarnya ditentukan dari benchmark model bola di perangkat nyata.

- Device minimum: iPhone 13 atau lebih baru (A15+), atau iPad dengan chip A14+ (iPad Air 4+, iPad mini 6, iPad Pro).
- iPad lebih disarankan daripada iPhone untuk sesi 60-90 menit: thermal throttling lebih lambat, layar lebih besar untuk operator.
- Perangkat dicolok charger selama pertandingan.
- OS minimum: iOS/iPadOS 17.
- Pertanyaan yang harus dijawab benchmark: apakah perangkat minimum menjaga >= 30 fps selama 60+ menit dengan model bola terpilih. Jika tidak, naikkan batas device.

## 7. Target akurasi (usulan awal, ditetapkan ulang setelah Tahap 0)

- Pemain terdeteksi: >= 95% frame.
- Bola terdeteksi: ukur dulu di Tahap 3; target ditetapkan dari hasil nyata, bukan ditebak sekarang.
- Pemenang poin yang benar tanpa koreksi: target awal >= 85% pada pertandingan pilot. Sisanya harus bisa dikoreksi satu tap.
- Latency skor tampil setelah poin selesai: <= 3 detik.

## 8. Pertanyaan terbuka

1. Aturan skor di klub: golden point (satu poin menentukan di 40-40) atau advantage? Best of 3 set, dengan super tie-break di set ketiga atau set penuh?
2. Posisi kamera yang realistis di klub: di mana bisa dipasang, dan setinggi apa?
3. Apakah kualitas rekaman HP dari posisi itu mencukupi, atau butuh kamera lain (cek di Tahap 0)?
4. Singles perlu didukung di versi awal?
5. Data pertandingan boleh dipakai untuk melatih model (izin pemain di klub)?

## 9. Pengujian

- Rule engine: unit test dengan tabel kasus (deuce, golden point, tie-break, ganti server, set dan match selesai).
- Event detector dan poin otomatis: evaluasi terhadap anotasi manual pada rekaman Tahap 0; laporan akurasi per tahap, dijalankan lewat skrip.
- Tidak ada klaim akurasi tanpa angka dari rekaman nyata.
