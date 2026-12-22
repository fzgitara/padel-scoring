# Padel Auto-Scoring

Menghitung skor padel dari rekaman kamera. Masih prototipe: skor otomatis **belum jalan**.

| Bagian | Status |
|---|---|
| Aturan skor (`rules.py`) | Jadi: golden point, advantage, tie-break, super tie-break, undo |
| Anotasi poin (`annotations.py`) | Jadi |
| Kalibrasi lapangan (`calibration.py`, `pick_corners.py`) | Jadi, belum dicoba di rekaman asli |
| Deteksi bola dan pemain (`detect.py`) | Prototipe, memakai YOLO11m bawaan |
| Lintasan bola dan pantulan (`ball.py`) | Prototipe |
| Pukulan, bola masuk/keluar, pemenang poin | Belum ada |

## Tes

```bash
uv run pytest -q
```

## Mencoba di video

Deteksi 5 detik mulai detik ke-640, lalu gambar lintasan bola (kuning) dan pantulan (merah):

```bash
export PYTHONPATH=src
uv run --with ultralytics python -m padel.detect match.mov 640 5 clip.json
uv run python -m padel.render match.mov clip.json hasil.mp4
```

Bobot model terunduh otomatis saat pertama kali dijalankan.

## Batasan

- Untuk klip pendek sekitar 5 detik, belum untuk satu pertandingan.
- Ambang jarak di `ball.py` disetel untuk video 4K 30 fps.
- Bola yang jatuh dari net bisa terbaca sebagai pantulan.
- Bola yang dimainkan belum dibedakan dari bola lain yang bergerak.
- Akurasi belum diukur karena belum ada rekaman yang dianotasi.

Cara merekam: [docs/recording-protocol.md](docs/recording-protocol.md).

## Lisensi model

`detect.py` memakai [Ultralytics YOLO](https://github.com/ultralytics/ultralytics) yang berlisensi AGPL-3.0, jadi sengaja tidak dimasukkan ke dependensi proyek. Bagian lain hanya membaca JSON hasil deteksi, sehingga modelnya bisa diganti.
