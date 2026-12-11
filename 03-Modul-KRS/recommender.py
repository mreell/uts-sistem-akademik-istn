from typing import List, Tuple
from sqlalchemy.orm import Session
from models import MataKuliah, JenisMK
from validators import get_unmet_prerequisites

def is_schedule_conflict(mk1: MataKuliah, mk2: MataKuliah) -> bool:
    if mk1.hari.lower() != mk2.hari.lower():
        return False
    return (mk1.jam_mulai < mk2.jam_selesai) and (mk1.jam_selesai > mk2.jam_mulai)

def recommend_optimal_schedule(
    nim: str,
    desired_kode_mk: List[str],
    db: Session,
    max_sks: int = 24
) -> dict:
    """
    Constraint Satisfaction Problem (CSP) Solver untuk rekomendasi jadwal KRS optimal:
    - Filter prasyarat terpenuhi (>= C)
    - Constraint 1: Tidak ada jadwal bentrok
    - Constraint 2: Total SKS <= max_sks (24)
    - Objective: Maksimalkan jumlah MK Wajib terlebih dahulu, lalu total SKS ideal
    """
    candidates: List[MataKuliah] = []
    excluded_reasons: List[str] = []

    # 1. Domain Filtering: Cek keberadaan MK & Prasyarat
    unique_codes = list(dict.fromkeys(desired_kode_mk))
    for kode in unique_codes:
        mk = db.query(MataKuliah).filter(MataKuliah.kode_mk == kode).first()
        if not mk:
            excluded_reasons.append(f"{kode}: Mata kuliah tidak ditemukan.")
            continue

        unmet = get_unmet_prerequisites(nim, mk.id, db)
        if unmet:
            excluded_reasons.append(f"{mk.kode_mk} ({mk.nama_mk}): Prasyarat belum lulus ({', '.join(unmet)}).")
            continue

        candidates.append(mk)

    # Urutkan kandidat agar MK WAJIB diprioritaskan lebih awal dalam pencarian CSP
    candidates.sort(key=lambda m: (0 if m.jenis_mk == JenisMK.WAJIB else 1, -m.sks))

    best_combination: List[MataKuliah] = []
    best_score: Tuple[int, int] = (-1, -1)  # (jumlah_mk_wajib, total_sks)

    # 2. CSP Backtracking Search
    def backtrack(index: int, current_selection: List[MataKuliah], current_sks: int, wajib_count: int):
        nonlocal best_combination, best_score

        score = (wajib_count, current_sks)
        if score > best_score:
            best_score = score
            best_combination = list(current_selection)

        if index >= len(candidates):
            return

        mk = candidates[index]

        # Cek Constraint SKS & Constraint Jadwal Bentrok
        if current_sks + mk.sks <= max_sks:
            conflict = any(is_schedule_conflict(mk, chosen) for chosen in current_selection)
            if not conflict:
                current_selection.append(mk)
                backtrack(
                    index + 1,
                    current_selection,
                    current_sks + mk.sks,
                    wajib_count + (1 if mk.jenis_mk == JenisMK.WAJIB else 0)
                )
                current_selection.pop()

        # Opsi tanpa mengambil kandidat pada index ini
        backtrack(index + 1, current_selection, current_sks, wajib_count)

    backtrack(0, [], 0, 0)

    selected_codes = {m.kode_mk for m in best_combination}
    for mk in candidates:
        if mk.kode_mk not in selected_codes:
            excluded_reasons.append(
                f"{mk.kode_mk} ({mk.nama_mk} - {mk.jenis_mk.value}): Tidak terpilih karena bentrok jadwal atau batas {max_sks} SKS."
            )

    return {
        "nim": nim,
        "total_sks_rekomendasi": sum(m.sks for m in best_combination),
        "jumlah_mk_wajib": sum(1 for m in best_combination if m.jenis_mk == JenisMK.WAJIB),
        "jumlah_mk_pilihan": sum(1 for m in best_combination if m.jenis_mk == JenisMK.PILIHAN),
        "recommended_courses": best_combination,
        "excluded_notes": excluded_reasons
    }