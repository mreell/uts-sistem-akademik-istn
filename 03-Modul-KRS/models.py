import enum
from datetime import datetime, timezone
from sqlalchemy import Column, DateTime, Enum, ForeignKey, Integer, String, Time, Index
from sqlalchemy.orm import relationship
from database import Base

class KRSStatus(str, enum.Enum):
    DRAFT = "DRAFT"
    SUBMITTED = "SUBMITTED"
    APPROVED = "APPROVED"
    REVISION = "REVISION"

class JenisMK(str, enum.Enum):
    WAJIB = "WAJIB"
    PILIHAN = "PILIHAN"

class MataKuliah(Base):
    __tablename__ = "matakuliah"

    id = Column(Integer, primary_key=True, index=True)
    kode_mk = Column(String(10), unique=True, index=True, nullable=False)
    nama_mk = Column(String(100), nullable=False)
    sks = Column(Integer, nullable=False)
    jenis_mk = Column(Enum(JenisMK), default=JenisMK.WAJIB, nullable=False)
    hari = Column(String(20), nullable=False)
    jam_mulai = Column(Time, nullable=False)
    jam_selesai = Column(Time, nullable=False)

class Prerequisite(Base):
    __tablename__ = "prerequisite"

    id = Column(Integer, primary_key=True, index=True)
    mk_id = Column(Integer, ForeignKey("matakuliah.id"), nullable=False, index=True)
    prereq_mk_id = Column(Integer, ForeignKey("matakuliah.id"), nullable=False, index=True)

    matakuliah = relationship("MataKuliah", foreign_keys=[mk_id])
    prereq_matakuliah = relationship("MataKuliah", foreign_keys=[prereq_mk_id])

class RiwayatNilai(Base):
    __tablename__ = "riwayat_nilai"

    id = Column(Integer, primary_key=True, index=True)
    nim = Column(String(20), index=True, nullable=False)
    kode_mk = Column(String(10), index=True, nullable=False)
    nilai_huruf = Column(String(2), nullable=False)

    __table_args__ = (
        Index("idx_riwayat_nim_mk", "nim", "kode_mk"),
    )

class KRS(Base):
    __tablename__ = "krs"

    id = Column(Integer, primary_key=True, index=True)
    nim = Column(String(20), unique=True, index=True, nullable=False)
    semester = Column(String(20), default="2026/2027-Ganjil", nullable=False)
    status = Column(Enum(KRSStatus), default=KRSStatus.DRAFT, nullable=False)
    dosen_pa_id = Column(String(20), nullable=True)
    catatan_revisi = Column(String(255), nullable=True)
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    details = relationship("KRSDetail", back_populates="krs", cascade="all, delete-orphan")

class KRSDetail(Base):
    __tablename__ = "krs_detail"

    id = Column(Integer, primary_key=True, index=True)
    krs_id = Column(Integer, ForeignKey("krs.id"), nullable=False)
    matakuliah_id = Column(Integer, ForeignKey("matakuliah.id"), nullable=False)

    krs = relationship("KRS", back_populates="details")
    matakuliah = relationship("MataKuliah")