from fastapi import FastAPI, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import func
from datetime import datetime, timezone

from database import engine, Base, get_db, SessionLocal
import models
from models import CalonMahasiswa, ProgramStudi, JalurMasuk
from schemas import CalonMahasiswaCreate, CalonMahasiswaResponse

Base.metadata.create_all(bind=engine)

# Auto-seed data master saat aplikasi menyala jika tabel masih kosong
def init_master_data():
    db = SessionLocal()
    try:
        if not db.query(ProgramStudi).first():
            db.add_all([
                ProgramStudi(id=1, kode="001", nama="Teknik Informatika", fakultas="Fasilkom"),
                ProgramStudi(id=2, kode="002", nama="Sistem Informasi", fakultas="Fasilkom")
            ])
        if not db.query(JalurMasuk).first():
            db.add_all([
                JalurMasuk(id=1, nama_jalur="SNBP"),
                JalurMasuk(id=2, nama_jalur="SNBT"),
                JalurMasuk(id=3, nama_jalur="Mandiri")
            ])
        db.commit()
    finally:
        db.close()

init_master_data()

app = FastAPI(
    title="Sistem Penerimaan Mahasiswa Baru (PMB) API",
    description="REST API Modul PMB dengan Generator NIM Otomatis",
    version="1.0.0"
)

def generate_nim(tahun: int, kode_prodi: str, db: Session) -> str:
    """
    Generate NIM format: [Tahun:4][Kode Prodi:3][Running Number:4]
    Contoh: 20260010001
    """
    prefix = f"{tahun}{kode_prodi}"
    # Cari NIM terakhir dengan prefix tahun & kode prodi yang sama (sequential & aman)
    last_maba = (
        db.query(CalonMahasiswa)
        .filter(CalonMahasiswa.nim.like(f"{prefix}%"))
        .order_by(CalonMahasiswa.nim.desc())
        .with_for_update()
        .first()
    )
    if last_maba and last_maba.nim:
        last_seq = int(last_maba.nim[-4:])
        next_seq = last_seq + 1
    else:
        next_seq = 1
    return f"{prefix}{next_seq:04d}"

@app.post("/api/pmb/register", response_model=CalonMahasiswaResponse, status_code=status.HTTP_201_CREATED, summary="Register Mahasiswa")
def register_mahasiswa(payload: CalonMahasiswaCreate, db: Session = Depends(get_db)):
    existing_email = db.query(CalonMahasiswa).filter(CalonMahasiswa.email == payload.email).first()
    if existing_email:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email sudah terdaftar."
        )
    
    prodi = db.query(ProgramStudi).filter(ProgramStudi.id == payload.program_studi_id).first()
    if not prodi:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Program studi tidak ditemukan."
        )

    jalur = db.query(JalurMasuk).filter(JalurMasuk.id == payload.jalur_masuk_id).first()
    if not jalur:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Jalur masuk tidak ditemukan."
        )

    db_maba = CalonMahasiswa(
        nama_lengkap=payload.nama_lengkap,
        email=payload.email,
        phone=payload.phone,
        tanggal_lahir=payload.tanggal_lahir,
        alamat=payload.alamat,
        program_studi_id=payload.program_studi_id,
        jalur_masuk_id=payload.jalur_masuk_id,
        status="pending"
    )
    db.add(db_maba)
    db.commit()
    db.refresh(db_maba)
    return db_maba

@app.get("/api/pmb/status/{id}", response_model=CalonMahasiswaResponse, summary="Get Status Pendaftaran")
def get_status_pendaftaran(id: int, db: Session = Depends(get_db)):
    maba = db.query(CalonMahasiswa).filter(CalonMahasiswa.id == id).first()
    if not maba:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Calon mahasiswa tidak ditemukan."
        )
    return maba

@app.put("/api/pmb/approve/{id}", response_model=CalonMahasiswaResponse, summary="Approve Pendaftaran")
def approve_pendaftaran(id: int, db: Session = Depends(get_db)):
    maba = db.query(CalonMahasiswa).filter(CalonMahasiswa.id == id).first()
    if not maba:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Calon mahasiswa tidak ditemukan."
        )
    
    # Idempotent: hanya generate NIM jika belum punya NIM
    if not maba.nim:
        prodi = db.query(ProgramStudi).filter(ProgramStudi.id == maba.program_studi_id).first()
        kode_prodi = prodi.kode if prodi else "000"
        tahun = datetime.now().year
        
        maba.nim = generate_nim(tahun=tahun, kode_prodi=kode_prodi, db=db)
        maba.status = "approved"
        maba.approved_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(maba)
        
    return maba

@app.get("/api/pmb/stats", summary="Get Pmb Stats")
def get_pmb_stats(db: Session = Depends(get_db)):
    total = db.query(func.count(CalonMahasiswa.id)).scalar()
    pending = db.query(func.count(CalonMahasiswa.id)).filter(CalonMahasiswa.status == "pending").scalar()
    approved = db.query(func.count(CalonMahasiswa.id)).filter(CalonMahasiswa.status == "approved").scalar()
    rejected = db.query(func.count(CalonMahasiswa.id)).filter(CalonMahasiswa.status == "rejected").scalar()
    
    return {
        "total_pendaftar": total,
        "pending": pending,
        "approved": approved,
        "rejected": rejected
    }