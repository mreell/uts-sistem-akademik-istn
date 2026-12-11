# AI Usage Log & OPAR - Modul KRS (Minggu 5-6)

## 1. Objective (Tujuan)
Membangun REST API Modul Kartu Rencana Studi (KRS) menggunakan FastAPI & SQLAlchemy dengan validasi Chain of Responsibility (batas 24 SKS, prasyarat nilai >= C, anti double enrollment, deteksi bentrok jadwal), State Machine (DRAFT -> SUBMITTED -> APPROVED/REVISION), serta Property-Based Testing menggunakan Pytest dan Hypothesis.

## 2. Prompting & Iterasi
- Merancang skema database relasional (`matakuliah`, `krs`, `krs_detail`, `prerequisite`, dan `riwayat_nilai` dengan composite index).
- Mengimplementasikan pola desain Chain of Responsibility pada `validators.py` agar proses berhenti seketika saat satu aturan gagal.
- Menerapkan State Machine pada `krs_service.py` untuk mencegah transisi status melompat langsung dari `DRAFT` ke `APPROVED`.
- Membuat 1.000 kombinasi pengujian acak SKS menggunakan `@given` dari library `hypothesis` pada `test_krs.py`.

## 3. Action & Verification
- Menguji seluruh skenario positif dan negatif (gagal prasyarat, jadwal bentrok, double enrollment, lompat status) melalui Swagger UI (`/docs`) dan `pytest`.
- Memverifikasi hasil penyimpanan data serta relasi tabel langsung di `krs.db` menggunakan SQLite Viewer.

## 4. Result
Seluruh endpoint berfungsi sesuai spesifikasi, validasi menolak input yang melanggar aturan bisnis dengan pesan error yang jelas, dan 5 suite pengujian (termasuk 1.000 kombinasi random Hypothesis) lulus (`PASSED`).