import pytest
from fastapi.testclient import TestClient
from database import Base, engine, SessionLocal, get_db
from main import app
import models

def override_get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

app.dependency_overrides[get_db] = override_get_db
client = TestClient(app)

@pytest.fixture(scope="module", autouse=True)
def setup_database():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    if not db.query(models.ProgramStudi).filter_by(id=1).first():
        db.add(models.ProgramStudi(id=1, kode="001", nama="Teknik Informatika", fakultas="Fasilkom"))
    if not db.query(models.JalurMasuk).filter_by(id=1).first():
        db.add(models.JalurMasuk(id=1, nama_jalur="SNBP"))
    db.commit()
    db.close()
    yield
    Base.metadata.drop_all(bind=engine)

def test_register_success():
    response = client.post("/api/pmb/register", json={
        "nama_lengkap": "Budi Santoso",
        "email": "budi@example.com",
        "phone": "081234567890",
        "tanggal_lahir": "2005-01-01T00:00:00",
        "alamat": "Jl. Merdeka No. 1",
        "program_studi_id": 1,
        "jalur_masuk_id": 1
    })
    assert response.status_code == 201
    assert response.json()["email"] == "budi@example.com"
    assert response.json()["status"] == "pending"

def test_register_duplicate_email():
    response = client.post("/api/pmb/register", json={
        "nama_lengkap": "Budi Duplikat",
        "email": "budi@example.com",
        "phone": "089876543210",
        "tanggal_lahir": "2005-01-01T00:00:00",
        "alamat": "Jl. Merdeka No. 2",
        "program_studi_id": 1,
        "jalur_masuk_id": 1
    })
    assert response.status_code == 409

def test_invalid_phone_format():
    response = client.post("/api/pmb/register", json={
        "nama_lengkap": "Andi Salah Nomor",
        "email": "andi@example.com",
        "phone": "12345",  # Bukan format HP Indonesia
        "tanggal_lahir": "2005-01-01T00:00:00",
        "alamat": "Jl. Sudirman",
        "program_studi_id": 1,
        "jalur_masuk_id": 1
    })
    assert response.status_code == 400

def test_approve_generate_nim_sequential_and_idempotent():
    # Approve pendaftar 1 (Budi, id=1)
    res_app_1 = client.put("/api/pmb/approve/1")
    assert res_app_1.status_code == 200
    nim_1 = res_app_1.json()["nim"]
    assert nim_1.endswith("0010001")  # Kode prodi 001 + urutan 0001

    # Approve ulang pendaftar 1 (Idempotent check)
    res_app_1_again = client.put("/api/pmb/approve/1")
    assert res_app_1_again.status_code == 200
    assert res_app_1_again.json()["nim"] == nim_1

    # Register & approve pendaftar 2 untuk memastikan NIM sequential (0002)
    res_reg_2 = client.post("/api/pmb/register", json={
        "nama_lengkap": "Siti Aminah",
        "email": "siti@example.com",
        "phone": "081234567891",
        "tanggal_lahir": "2005-05-05T00:00:00",
        "alamat": "Jl. Kebon Jeruk",
        "program_studi_id": 1,
        "jalur_masuk_id": 1
    })
    maba_2_id = res_reg_2.json()["id"]
    res_app_2 = client.put(f"/api/pmb/approve/{maba_2_id}")
    assert res_app_2.status_code == 200
    assert res_app_2.json()["nim"].endswith("0010002")

def test_get_status_and_stats():
    res_status = client.get("/api/pmb/status/1")
    assert res_status.status_code == 200
    assert res_status.json()["status"] == "approved"

    res_stats = client.get("/api/pmb/stats")
    assert res_stats.status_code == 200
    assert res_stats.json()["approved"] == 2