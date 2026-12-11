from pydantic import BaseModel, ConfigDict
from typing import List, Optional
from datetime import time
from models import KRSStatus, JenisMK

class MataKuliahSchema(BaseModel):
    kode_mk: str
    nama_mk: str
    sks: int
    jenis_mk: JenisMK
    hari: str
    jam_mulai: time
    jam_selesai: time

    model_config = ConfigDict(from_attributes=True)

class KRSDetailSchema(BaseModel):
    id: int
    matakuliah: MataKuliahSchema

    model_config = ConfigDict(from_attributes=True)

class KRSResponse(BaseModel):
    id: int
    nim: str
    semester: str
    status: KRSStatus
    total_sks: int
    dosen_pa_id: Optional[str] = None
    catatan_revisi: Optional[str] = None
    details: List[KRSDetailSchema] = []

    model_config = ConfigDict(from_attributes=True)

class CourseActionRequest(BaseModel):
    nim: str
    kode_mk: str

class ApproveKRSRequest(BaseModel):
    dosen_pa_id: str

class RejectKRSRequest(BaseModel):
    dosen_pa_id: str
    catatan_revisi: str

class RecommendationRequest(BaseModel):
    nim: str
    desired_kode_mk: List[str]
    max_sks: int = 24

class RecommendationResponse(BaseModel):
    nim: str
    total_sks_rekomendasi: int
    jumlah_mk_wajib: int
    jumlah_mk_pilihan: int
    recommended_courses: List[MataKuliahSchema]
    excluded_notes: List[str]