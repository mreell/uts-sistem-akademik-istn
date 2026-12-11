import pytest
from datetime import time
from fastapi.testclient import TestClient
from hypothesis import given, settings, strategies as st

from database import Base, engine, SessionLocal, get_db
from main import app, init_krs_master_data
from models import MataKuliah, KRS, KRSDetail
from validators import SKSValidator

def override_get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

app.dependency_overrides[get_db] = override_get_db
client = TestClient(app)

@pytest.fixture(scope="module", autouse=True)
def setup_test_db():
    Base.metadata.create_all(bind=engine)
    init_krs_master_data()
    yield
    Base.metadata.drop_all(bind=engine)

# 1. Test Prasyarat Tidak Terpenuhi (NIM 20260010002 nilai Kalkulus I = D)
def test_add_course_without_prerequisite_fails():
    res = client.post("/api/krs/add-course", json={
        "nim": "20260010002",
        "kode_mk": "IF102"  # Kalkulus II butuh Kalkulus I >= C
    })
    assert res.status_code == 400
    assert "Prasyarat tidak terpenuhi: Kalkulus I" in res.json()["detail"]

# 2. Test Jadwal Bentrok
def test_schedule_conflict_fails():
    # Ambil Kalkulus I (Senin 08:00 - 10:30)
    res1 = client.post("/api/krs/add-course", json={
        "nim": "20260010001",
        "kode_mk": "IF101"
    })
    assert res1.status_code == 201 or res1.status_code == 200

    # Coba ambil Struktur Data (Senin 09:00 - 11:30 -> Bentrok)
    res2 = client.post("/api/krs/add-course", json={
        "nim": "20260010001",
        "kode_mk": "IF201"
    })
    assert res2.status_code == 400
    assert "Jadwal bentrok" in res2.json()["detail"]

# 3. Test Double Enrollment
def test_double_enrollment_fails():
    res = client.post("/api/krs/add-course", json={
        "nim": "20260010001",
        "kode_mk": "IF101"
    })
    assert res.status_code == 400
    assert "Double enrollment" in res.json()["detail"]

# 4. Test State Machine (Tidak boleh DRAFT -> APPROVED langsung)
def test_state_machine_skip_forbidden():
    res_skip = client.put("/api/krs/20260010001/approve", json={"dosen_pa_id": "DSN01"})
    assert res_skip.status_code == 400
    assert "Transisi status tidak valid" in res_skip.json()["detail"]

    # Alur valid: DRAFT -> SUBMITTED -> APPROVED
    res_sub = client.post("/api/krs/20260010001/submit")
    assert res_sub.status_code == 200
    assert res_sub.json()["status"] == "SUBMITTED"

    res_app = client.put("/api/krs/20260010001/approve", json={"dosen_pa_id": "DSN01"})
    assert res_app.status_code == 200
    assert res_app.json()["status"] == "APPROVED"

# 5. Property-Based Testing (Hypothesis - 1000 kombinasi random course SKS 1-4)
@settings(max_examples=1000)
@given(sks_list=st.lists(st.integers(min_value=1, max_value=4), min_size=1, max_size=15))
def test_total_sks_never_exceeds_limit(sks_list):
    validator = SKSValidator()
    krs_simulasi = KRS(nim="999999")
    total_accepted_sks = 0

    for idx, sks_val in enumerate(sks_list):
        mk = MataKuliah(
            id=idx + 1,
            kode_mk=f"MK{idx:03d}",
            nama_mk=f"Matkul {idx}",
            sks=sks_val,
            hari="Senin",
            jam_mulai=time(8, 0),
            jam_selesai=time(10, 0)
        )
        result = validator._check(krs_simulasi, mk, db=None)
        if result.passed:
            krs_simulasi.details.append(KRSDetail(matakuliah=mk))
            total_accepted_sks += sks_val

    # Invariant property: Apapun kombinasi matkulnya, total SKS tidak akan pernah melebihi 24
    assert total_accepted_sks <= 24

    # 6. Test Challenge (+10%): Rekomendasi Jadwal Optimal CSP (Prioritas Wajib > Pilihan, Bebas Bentrok)
def test_krs_recommendation_csp():
    res = client.post("/api/krs/recommend", json={
        "nim": "20260010001",
        "desired_kode_mk": ["IF101", "IF207", "IF102", "IF202", "IF206"],
        "max_sks": 24
    })
    assert res.status_code == 200
    data = res.json()
    recommended_codes = [mk["kode_mk"] for mk in data["recommended_courses"]]
    
    # IF101 (Wajib, Senin 08:00) harus menang melawan IF207 (Pilihan, Senin 08:00)
    assert "IF101" in recommended_codes
    assert "IF207" not in recommended_codes
    assert data["total_sks_rekomendasi"] <= 24