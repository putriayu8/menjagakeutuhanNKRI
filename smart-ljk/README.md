# SMART LJK – SMPN 1 Mojosari
Aplikasi FastAPI + SQLite untuk ujian, rubrik penskoran, OMR berbasis template, koreksi beberapa LJK sekaligus dan ekspor Excel.

## Instalasi
Python 3.10+:
```bash
cd smart-ljk
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
export ADMIN_USER=admin
export ADMIN_PASSWORD='GantiDenganPasswordKuat!'
export SESSION_SECRET='random-secret-panjang'
uvicorn main:app --reload
```
Windows: aktifkan `.venv\Scripts\activate`, atur environment melalui PowerShell. Buka http://127.0.0.1:8000. Database dibuat otomatis. Tetapkan password dan secret kuat sebelum startup pertama.

## Koreksi batch dan Excel
Pilih beberapa gambar LJK sekaligus (maksimum 100 file, 12 MB per file). Server memproses sesuai urutan multipart upload. Guru wajib mengisi nama/NISN/kelas, memeriksa jawaban OMR, lalu menyimpan. Hasil tersimpan dengan nomor urut dan nama file asal. Ekspor melalui `/api/export.xlsx`; baris Excel diurutkan menurut urutan penyimpanan/upload. CSV tersedia di `/api/export.csv`.

## Kalibrasi OMR
Template JSON menggunakan koordinat relatif 0–1. Contoh:
```json
{"regions":[{"type":"PG","start":1,"count":2,"bubbles":[{"number":1,"option":"A","x":0.22,"y":0.31,"r":0.012},{"number":1,"option":"B","x":0.28,"y":0.31,"r":0.012}]}]}
```
Isi seluruh posisi bubble untuk setiap nomor. Buat region terpisah sesuai blok jawaban. Foto yang dikirim memperlihatkan lembar identitas, pilihan mata pelajaran dan blok jawaban berbentuk lingkaran. Koordinat fisik belum dikalibrasi; diperlukan scan/foto lurus resolusi tinggi dan uji beberapa lembar terisi untuk memastikan akurasi. Jangan gunakan hasil OMR tanpa verifikasi.

## Rubrik
Per nomor: max_score, correct_value, wrong_value, blank_value, penalty, weight. PGK: all_or_nothing, partial, count, custom. Formula custom dibatasi AST dan operator aritmetika dasar.

## Batasan
Identitas belum di-OCR (input manual). Batch upload menerima gambar PNG/JPG/TIFF, belum PDF langsung. XLSX berisi identitas, file sumber, urutan, ujian/mapel dan nilai; detail respons per nomor belum ditambahkan ke spreadsheet.
