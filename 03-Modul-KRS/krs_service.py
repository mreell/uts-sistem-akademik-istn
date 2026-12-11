from sqlalchemy.orm import Session
from fastapi import HTTPException, status
from models import KRS, KRSDetail, KRSStatus, MataKuliah
from validators import build_validation_chain, ValidationResult

# Aturan transisi State Machine yang diizinkan
ALLOWED_TRANSITIONS = {
    KRSStatus.DRAFT: [KRSStatus.SUBMITTED],
    KRSStatus.SUBMITTED: [KRSStatus.APPROVED, KRSStatus.REVISION],
    KRSStatus.REVISION: [KRSStatus.SUBMITTED],
    KRSStatus.APPROVED: []
}

class KRSManagerService:
    def __init__(self, db: Session):
        self.db = db
        self.validator_chain = build_validation_chain()

    def get_or_create_krs(self, nim: str) -> KRS:
        krs = self.db.query(KRS).filter(KRS.nim == nim).first()
        if not krs:
            krs = KRS(nim=nim, status=KRSStatus.DRAFT)
            self.db.add(krs)
            self.db.commit()
            self.db.refresh(krs)
        return krs

    def _ensure_editable(self, krs: KRS):
        if krs.status not in [KRSStatus.DRAFT, KRSStatus.REVISION]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"KRS tidak dapat diubah karena berstatus {krs.status.value}."
            )

    def transition_state(self, krs: KRS, target_status: KRSStatus):
        allowed = ALLOWED_TRANSITIONS.get(krs.status, [])
        if target_status not in allowed:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Transisi status tidak valid: tidak boleh mengubah {krs.status.value} langsung ke {target_status.value}."
            )
        krs.status = target_status

    def add_course(self, nim: str, kode_mk: str) -> KRS:
        krs = self.get_or_create_krs(nim)
        self._ensure_editable(krs)

        mk = self.db.query(MataKuliah).filter(MataKuliah.kode_mk == kode_mk).first()
        if not mk:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Mata kuliah dengan kode {kode_mk} tidak ditemukan."
            )

        # Jalankan Chain of Responsibility Validation
        validation: ValidationResult = self.validator_chain.validate(krs, mk, self.db)
        if not validation.passed:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=validation.message
            )

        detail = KRSDetail(krs_id=krs.id, matakuliah_id=mk.id)
        self.db.add(detail)
        self.db.commit()
        self.db.refresh(krs)
        return krs

    def remove_course(self, nim: str, kode_mk: str) -> KRS:
        krs = self.get_or_create_krs(nim)
        self._ensure_editable(krs)

        detail_to_remove = next(
            (d for d in krs.details if d.matakuliah.kode_mk == kode_mk),
            None
        )
        if not detail_to_remove:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Mata kuliah {kode_mk} tidak ditemukan dalam KRS mahasiswa {nim}."
            )

        self.db.delete(detail_to_remove)
        self.db.commit()
        self.db.refresh(krs)
        return krs

    def validate_krs(self, nim: str) -> ValidationResult:
        krs = self.get_or_create_krs(nim)
        if not krs.details:
            return ValidationResult(False, "KRS masih kosong, minimal ambil 1 mata kuliah.")
        total_sks = sum(d.matakuliah.sks for d in krs.details)
        if total_sks > 24:
            return ValidationResult(False, f"Total SKS ({total_sks}) melebihi batas maksimal 24 SKS.")
        return ValidationResult(True, f"KRS valid dengan total {total_sks} SKS.")

    def submit_krs(self, nim: str) -> KRS:
        krs = self.get_or_create_krs(nim)
        val = self.validate_krs(nim)
        if not val.passed:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=val.message)

        self.transition_state(krs, KRSStatus.SUBMITTED)
        self.db.commit()
        self.db.refresh(krs)
        return krs

    def approve_krs(self, nim: str, dosen_pa_id: str) -> KRS:
        krs = self.get_or_create_krs(nim)
        self.transition_state(krs, KRSStatus.APPROVED)
        krs.dosen_pa_id = dosen_pa_id
        krs.catatan_revisi = None
        self.db.commit()
        self.db.refresh(krs)
        return krs

    def reject_krs(self, nim: str, dosen_pa_id: str, catatan_revisi: str) -> KRS:
        krs = self.get_or_create_krs(nim)
        self.transition_state(krs, KRSStatus.REVISION)
        krs.dosen_pa_id = dosen_pa_id
        krs.catatan_revisi = catatan_revisi
        self.db.commit()
        self.db.refresh(krs)
        return krs