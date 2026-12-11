from datetime import datetime, timezone
from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship
from database import Base

class ProgramStudi(Base):
    __tablename__ = "program_studi"

    id = Column(Integer, primary_key=True, index=True)
    kode = Column(String(3), unique=True, nullable=False)
    nama = Column(String(100), nullable=False)
    fakultas = Column(String(100), nullable=False)

    mahasiswa = relationship("CalonMahasiswa", back_populates="prodi")

class JalurMasuk(Base):
    __tablename__ = "jalur_masuk"

    id = Column(Integer, primary_key=True, index=True)
    nama_jalur = Column(String(50), unique=True, nullable=False)

    mahasiswa = relationship("CalonMahasiswa", back_populates="jalur")

class CalonMahasiswa(Base):
    __tablename__ = "calon_mahasiswa"

    id = Column(Integer, primary_key=True, index=True)
    nama_lengkap = Column(String(150), nullable=False)
    email = Column(String(100), unique=True, index=True, nullable=False)
    phone = Column(String(20), nullable=False)
    tanggal_lahir = Column(DateTime, nullable=False)
    alamat = Column(Text, nullable=False)
    
    program_studi_id = Column(Integer, ForeignKey("program_studi.id"), nullable=False)
    jalur_masuk_id = Column(Integer, ForeignKey("jalur_masuk.id"), nullable=False)
    
    status = Column(String(50), default="pending", nullable=False)
    nim = Column(String(20), unique=True, nullable=True)
    
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    approved_at = Column(DateTime, nullable=True)

    prodi = relationship("ProgramStudi", back_populates="mahasiswa")
    jalur = relationship("JalurMasuk", back_populates="mahasiswa")