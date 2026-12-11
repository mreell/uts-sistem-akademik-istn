from database import SessionLocal
import models

db = SessionLocal()

# Mengisi data master Program Studi
if not db.query(models.ProgramStudi).filter_by(id=1).first():
    db.add(models.ProgramStudi(id=1, kode="001", nama="Teknik Informatika", fakultas="Fasilkom"))
    db.add(models.ProgramStudi(id=2, kode="002", nama="Sistem Informasi", fakultas="Fasilkom"))

# Mengisi data master Jalur Masuk
if not db.query(models.JalurMasuk).filter_by(id=1).first():
    db.add(models.JalurMasuk(id=1, nama_jalur="Reguler"))
    db.add(models.JalurMasuk(id=2, nama_jalur="Beasiswa"))

db.commit()
db.close()
print("Data master berhasil diisi!")