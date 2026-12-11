from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import List, Optional
from sqlalchemy.orm import Session
from models import KRS, MataKuliah, Prerequisite, RiwayatNilai

NILAI_BOBOT = {"A": 4, "B": 3, "C": 2, "D": 1, "E": 0}

@dataclass
class ValidationResult:
    passed: bool
    message: str = "OK"

class Validator(ABC):
    def __init__(self):
        self._next_validator: Optional["Validator"] = None

    def set_next(self, validator: "Validator") -> "Validator":
        self._next_validator = validator
        return validator

    def validate(self, krs: KRS, target_mk: MataKuliah, db: Session) -> ValidationResult:
        result = self._check(krs, target_mk, db)
        if not result.passed:
            return result
        if self._next_validator:
            return self._next_validator.validate(krs, target_mk, db)
        return ValidationResult(True, "Semua validasi KRS terpenuhi.")

    @abstractmethod
    def _check(self, krs: KRS, target_mk: MataKuliah, db: Session) -> ValidationResult:
        pass

class DuplicateValidator(Validator):
    def _check(self, krs: KRS, target_mk: MataKuliah, db: Session) -> ValidationResult:
        for detail in krs.details:
            if detail.matakuliah.kode_mk == target_mk.kode_mk:
                return ValidationResult(
                    False,
                    f"Double enrollment: Mata kuliah {target_mk.nama_mk} ({target_mk.kode_mk}) sudah ada di KRS."
                )
        return ValidationResult(True)

class SKSValidator(Validator):
    MAX_SKS = 24

    def _check(self, krs: KRS, target_mk: MataKuliah, db: Session) -> ValidationResult:
        current_sks = sum(d.matakuliah.sks for d in krs.details)
        if current_sks + target_mk.sks > self.MAX_SKS:
            return ValidationResult(
                False,
                f"Batas SKS terlampaui: Total SKS akan menjadi {current_sks + target_mk.sks} (Maksimal {self.MAX_SKS} SKS)."
            )
        return ValidationResult(True)

class PrerequisiteValidator(Validator):
    def _check(self, krs: KRS, target_mk: MataKuliah, db: Session) -> ValidationResult:
        unmet = get_unmet_prerequisites(krs.nim, target_mk.id, db)
        if unmet:
            nama_list = ", ".join(unmet)
            return ValidationResult(
                False,
                f"Prasyarat tidak terpenuhi: {nama_list}"
            )
        return ValidationResult(True)

class ConflictValidator(Validator):
    def _check(self, krs: KRS, target_mk: MataKuliah, db: Session) -> ValidationResult:
        for detail in krs.details:
            existing_mk = detail.matakuliah
            if existing_mk.hari.lower() == target_mk.hari.lower():
                # Cek irisan waktu: (StartA < EndB) and (EndA > StartB)
                if (target_mk.jam_mulai < existing_mk.jam_selesai) and (target_mk.jam_selesai > existing_mk.jam_mulai):
                    return ValidationResult(
                        False,
                        f"Jadwal bentrok dengan {existing_mk.nama_mk} ({existing_mk.hari}, {existing_mk.jam_mulai.strftime('%H:%M')}-{existing_mk.jam_selesai.strftime('%H:%M')})."
                    )
        return ValidationResult(True)

def get_unmet_prerequisites(nim: str, mk_id: int, db: Session) -> List[str]:
    """Query prasyarat dari matakuliah X dan cek apakah mahasiswa Y lulus (nilai >= C)."""
    prereqs = db.query(Prerequisite).filter(Prerequisite.mk_id == mk_id).all()
    unmet_list = []

    for p in prereqs:
        prereq_mk = p.prereq_matakuliah
        riwayat = (
            db.query(RiwayatNilai)
            .filter(RiwayatNilai.nim == nim, RiwayatNilai.kode_mk == prereq_mk.kode_mk)
            .first()
        )
        if not riwayat or NILAI_BOBOT.get(riwayat.nilai_huruf.upper(), 0) < NILAI_BOBOT["C"]:
            unmet_list.append(prereq_mk.nama_mk)

    return unmet_list

def build_validation_chain() -> Validator:
    """Merangkai Chain of Responsibility: SKS -> Prerequisite -> Conflict -> Duplicate"""
    sks_val = SKSValidator()
    prereq_val = PrerequisiteValidator()
    conflict_val = ConflictValidator()
    dup_val = DuplicateValidator()

    dup_val.set_next(sks_val).set_next(prereq_val).set_next(conflict_val)
    return dup_val