from datetime import time
from fastapi import FastAPI, Depends
from sqlalchemy.orm import Session
from database import engine, Base, get_db, SessionLocal
from models import MataKuliah, Prerequisite, RiwayatNilai, KRS, JenisMK
from schemas import (
    KRSResponse,
    CourseActionRequest,
    ApproveKRSRequest,
    RejectKRSRequest,
    MataKuliahSchema,
    RecommendationRequest,
    RecommendationResponse
)
from krs_service import KRSManagerService
from recommender import recommend_optimal_schedule
from typing import List

Base.metadata.create_all(bind=engine)

def init_krs_master_data():
    db = SessionLocal()
    try:
        if not db.query(MataKuliah).first():
            mk1 = MataKuliah(id=1, kode_mk="IF101", nama_mk="Kalkulus I", sks=4, jenis_mk=JenisMK.WAJIB, hari="Senin", jam_mulai=time(8, 0), jam_selesai=time(10, 30))
            mk2 = MataKuliah(id=2, kode_mk="IF102", nama_mk="Kalkulus II", sks=4, jenis_mk=JenisMK.WAJIB, hari="Selasa", jam_mulai=time(8, 0), jam_selesai=time(10, 30))
            mk3 = MataKuliah(id=3, kode_mk="IF201", nama_mk="Struktur Data", sks=4, jenis_mk=JenisMK.WAJIB, hari="Senin", jam_mulai=time(9, 0), jam_selesai=time(11, 30)) # Bentrok dengan Kalkulus I
            mk4 = MataKuliah(id=4, kode_mk="IF202", nama_mk="Basis Data", sks=4, jenis_mk=JenisMK.WAJIB, hari="Rabu", jam_mulai=time(10, 0), jam_selesai=time(12, 30))
            mk5 = MataKuliah(id=5, kode_mk="IF203", nama_mk="Pemrograman Web", sks=4, jenis_mk=JenisMK.WAJIB, hari="Kamis", jam_mulai=time(8, 0), jam_selesai=time(10, 30))
            mk6 = MataKuliah(id=6, kode_mk="IF204", nama_mk="Sistem Operasi", sks=4, jenis_mk=JenisMK.WAJIB, hari="Jumat", jam_mulai=time(8, 0), jam_selesai=time(10, 30))
            mk7 = MataKuliah(id=7, kode_mk="IF205", nama_mk="Jaringan Komputer", sks=4, jenis_mk=JenisMK.WAJIB, hari="Sabtu", jam_mulai=time(8, 0), jam_selesai=time(10, 30))
            mk8 = MataKuliah(id=8, kode_mk="IF206", nama_mk="Kecerdasan Buatan", sks=3, jenis_mk=JenisMK.PILIHAN, hari="Sabtu", jam_mulai=time(13, 0), jam_selesai=time(15, 0))
            mk9 = MataKuliah(id=9, kode_mk="IF207", nama_mk="Game Development", sks=3, jenis_mk=JenisMK.PILIHAN, hari="Senin", jam_mulai=time(8, 0), jam_selesai=time(10, 0)) # Bentrok dgn Kalkulus I (Wajib)

            db.add_all([mk1, mk2, mk3, mk4, mk5, mk6, mk7, mk8, mk9])
            db.flush()

            db.add(Prerequisite(mk_id=2, prereq_mk_id=1))

            db.add_all([
                RiwayatNilai(nim="20260010001", kode_mk="IF101", nilai_huruf="B"),
                RiwayatNilai(nim="20260010002", kode_mk="IF101", nilai_huruf="D")
            ])
            db.commit()
    finally:
        db.close()

init_krs_master_data()

app = FastAPI(
    title="Sistem Kartu Rencana Studi (KRS) API",
    description="REST API Modul KRS dengan Validation Chain, State Machine, dan CSP Recommendation AI",
    version="1.0.0"
)

def _format_krs_response(krs: KRS) -> dict:
    total_sks = sum(d.matakuliah.sks for d in krs.details)
    return {
        "id": krs.id,
        "nim": krs.nim,
        "semester": krs.semester,
        "status": krs.status,
        "total_sks": total_sks,
        "dosen_pa_id": krs.dosen_pa_id,
        "catatan_revisi": krs.catatan_revisi,
        "details": krs.details
    }

@app.get("/api/krs/matakuliah", response_model=List[MataKuliahSchema], summary="Daftar Mata Kuliah Tersedia")
def list_matakuliah(db: Session = Depends(get_db)):
    return db.query(MataKuliah).all()

@app.get("/api/krs/{nim}", response_model=KRSResponse, summary="Lihat KRS Mahasiswa")
def get_krs(nim: str, db: Session = Depends(get_db)):
    service = KRSManagerService(db)
    krs = service.get_or_create_krs(nim)
    return _format_krs_response(krs)

@app.post("/api/krs/add-course", response_model=KRSResponse, summary="Tambah Mata Kuliah ke KRS")
def add_course(payload: CourseActionRequest, db: Session = Depends(get_db)):
    service = KRSManagerService(db)
    krs = service.add_course(payload.nim, payload.kode_mk)
    return _format_krs_response(krs)

@app.post("/api/krs/remove-course", response_model=KRSResponse, summary="Hapus Mata Kuliah dari KRS")
def remove_course(payload: CourseActionRequest, db: Session = Depends(get_db)):
    service = KRSManagerService(db)
    krs = service.remove_course(payload.nim, payload.kode_mk)
    return _format_krs_response(krs)

@app.post("/api/krs/{nim}/submit", response_model=KRSResponse, summary="Submit KRS (DRAFT -> SUBMITTED)")
def submit_krs(nim: str, db: Session = Depends(get_db)):
    service = KRSManagerService(db)
    krs = service.submit_krs(nim)
    return _format_krs_response(krs)

@app.put("/api/krs/{nim}/approve", response_model=KRSResponse, summary="Approve KRS oleh Dosen PA")
def approve_krs(nim: str, payload: ApproveKRSRequest, db: Session = Depends(get_db)):
    service = KRSManagerService(db)
    krs = service.approve_krs(nim, payload.dosen_pa_id)
    return _format_krs_response(krs)

@app.put("/api/krs/{nim}/reject", response_model=KRSResponse, summary="Tolak KRS untuk Revisi")
def reject_krs(nim: str, payload: RejectKRSRequest, db: Session = Depends(get_db)):
    service = KRSManagerService(db)
    krs = service.reject_krs(nim, payload.dosen_pa_id, payload.catatan_revisi)
    return _format_krs_response(krs)

@app.post("/api/krs/recommend", response_model=RecommendationResponse, summary="Challenge: Rekomendasi Jadwal KRS Optimal (CSP)")
def recommend_krs_schedule(payload: RecommendationRequest, db: Session = Depends(get_db)):
    return recommend_optimal_schedule(
        nim=payload.nim,
        desired_kode_mk=payload.desired_kode_mk,
        db=db,
        max_sks=payload.max_sks
    )