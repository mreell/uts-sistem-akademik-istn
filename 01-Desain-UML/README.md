# Desain Sistem Informasi Akademik (UML & Architecture)

Repositori ini berisi rancangan arsitektur sistem akademik (PMB, KRS, Jadwal & Ruangan, Nilai & Transkrip) menggunakan diagram UML (Mermaid & PlantUML) yang divalidasi dan direfaktor berdasarkan prinsip SOLID.

## Struktur Repositori
- `diagrams/class-diagram.mmd` — Class Diagram lengkap (Inheritance, Composition, Aggregation, SOLID)
- `diagrams/usecase-diagram.puml` — Use Case Diagram (Aktor & relasi `<<include>>` / `<<extend>>`)
- `diagrams/sequence-pmb.mmd` — Sequence Diagram alur pendaftaran PMB & generate NIM
- `diagrams/sequence-krs.mmd` — Sequence Diagram alur validasi KRS berantai
- `prompts/ai-usage-log.md` — Dokumentasi Prompt Engineering & Analisis Revisi Manual
- `docs/ADR-architecture-decisions.pdf` — Architecture Decision Record (ADR)
- `docs/Final-UML-diagram.pdf` — Laporan Visual Final Seluruh Diagram UML