# AI Usage Log - Desain Sistem Akademis dengan UML

## 1. Prompt Engineering & Iterasi

### Prompt 1 (Class Diagram Awal)
> "Anda adalah arsitek sistem. Buat class diagram UML untuk sistem akademik dengan User sebagai base class (Mahasiswa, Dosen, Admin, CalonMahasiswa), Course, Enrollment, Schedule, dan Grade dalam format Mermaid."

### Prompt 2 (Refactoring Prinsip SOLID)
> "Audit class diagram sebelumnya terhadap prinsip SOLID. Pisahkan logika validasi KRS (SKS, Prasyarat, Bentrok) dari class KRS agar tidak menjadi God Object menggunakan interface ValidationRule."

### Prompt 3 (Use Case Diagram)
> "Buat use case diagram untuk sistem akademik dengan aktor Mahasiswa, Dosen, Admin Akademik, dan Sistem PMB. Sertakan relasi <<include>> dan <<extend>> pada proses PMB, KRS, dan Input Nilai."

### Prompt 4 (Sequence Diagram PMB & Alternate Flow)
> "Buat sequence diagram Mermaid untuk proses pendaftaran mahasiswa baru (PMB) mulai dari pengisian biodata, pembayaran Virtual Account, hingga generate NIM otomatis beserta alternate flow jika berkas/pembayaran gagal."

### Prompt 5 (Sequence Diagram Validasi KRS)
> "Buat sequence diagram untuk validasi KRS: cek prasyarat >= C, cek total SKS <= 24, cek bentrok jadwal, serta alternate flow jika validasi gagal."

---

## 2. Perbandingan Hasil AI vs Revisi Manual

| Aspek Desain | Output Awal AI | Revisi Manual Mahasiswa | Alasan Revisi |
| :--- | :--- | :--- | :--- |
| **Struktur Class KRS** | Semua method validasi menumpuk di dalam `KRS` (*God Object*). | Memecah validasi ke interface `ValidationRule` (`SKSValidator`, `PrerequisiteValidator`). | Menerapkan *Single Responsibility* & *Open/Closed Principle* (SOLID). |
| **Relasi Class** | Semua relasi digambar dengan garis asosiasi biasa (`--`). | Membedakan *Composition* (`*--`) untuk `Mahasiswa-KRS` dan *Aggregation* (`o--`) untuk `Course-Schedule`. | Menunjukkan siklus hidup objek secara akurat (jika KRS dihapus, `Enrollment` ikut terhapus). |
| **Sequence Diagram** | Hanya menampilkan alur sukses (*happy path*). | Menambahkan blok `alt / else` (*alternate flow*) saat pembayaran gagal atau prasyarat tidak lulus. | Menangani *error handling* sesuai standar arsitektur sistem produksi. |