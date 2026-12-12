# SMART LJK – SMPN 1 Mojosari
FastAPI + SQLite untuk manajemen ujian, kunci/rubrik dinamis, pembacaan OMR berbasis template, dan rekap hasil.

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
Windows: `.venv\Scripts\activate`, lalu set environment dengan PowerShell. Buka http://127.0.0.1:8000. Database SQLite dibuat otomatis. Set kredensial environment sebelum startup pertama; jangan gunakan default untuk server publik.

## Deployment
Start command ASGI: `uvicorn main:app --host 0.0.0.0 --port $PORT`. Set ADMIN_USER, ADMIN_PASSWORD, SESSION_SECRET, COOKIE_SECURE=1, aktifkan HTTPS, dan gunakan persistent disk untuk smart_ljk.db serta uploads.

## Kalibrasi OMR
Template ujian berupa JSON dengan koordinat relatif 0–1. Contoh:
```json
{"regions":[{"type":"PG","start":1,"count":2,"bubbles":[{"number":1,"option":"A","x":0.22,"y":0.31,"r":0.012},{"number":1,"option":"B","x":0.28,"y":0.31,"r":0.012}]}]}
```
Masukkan setiap bubble setiap nomor dalam daftar bubbles; buat region berbeda untuk PG/PGK/BS. Template asli LJK sekolah belum diberikan, sehingga koordinat harus dikalibrasi terhadap scan LJK sebenarnya dan diuji sebelum digunakan.

## Penskoran
Per nomor: max_score, correct_value, wrong_value, blank_value, penalty, weight. PGK method: all_or_nothing, partial, count, custom. Formula custom memakai benar, salah, kosong, nilai_benar, penalty, maks dan operator aritmetika dasar melalui AST terbatas.

## Batasan versi awal
OCR identitas belum diterapkan (input manual); PDF perlu dikonversi menjadi gambar per halaman; ekspor CSV tersedia, Excel XLSX belum. Akun guru dapat dibuat admin melalui POST /api/users, belum tersedia layar pengelolaan akun. OMR harus diverifikasi guru.
