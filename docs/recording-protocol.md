# Protokol rekaman dan anotasi

## Merekam
- HP di tripod, **tidak digeser** selama satu rekaman. Tinggi dan posisi dicatat (foto setup).
- Di belakang salah satu baseline, setinggi mungkin, seluruh lapangan termasuk 4 sudut dan net terlihat.
- 1080p, 60 fps, orientasi landscape, kunci eksposur dan fokus jika bisa.
- Rekam 2-3 pertandingan (atau sesi 30+ menit) di cahaya berbeda jika memungkinkan. Simpan rekaman asli, jangan dikompres ulang.

## Menganotasi
- Satu file CSV per video, nama sama dengan video (`match1.mp4` -> `match1.csv`).
- Header: `time_s,winner`.
- `time_s`: detik sejak awal video saat poin berakhir. `winner`: 0 atau 1.
- Tim 0 adalah tim di sisi dekat kamera pada poin pertama (catat jika ganti sisi).
- Satu baris per poin, urut waktu.
