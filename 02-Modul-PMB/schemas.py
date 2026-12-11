from pydantic import BaseModel, ConfigDict, field_validator
from datetime import datetime
from typing import Optional
import re
from fastapi import HTTPException, status

class CalonMahasiswaCreate(BaseModel):
    nama_lengkap: str
    email: str
    phone: str
    tanggal_lahir: datetime
    alamat: str
    program_studi_id: int
    jalur_masuk_id: int

    @field_validator("email")
    @classmethod
    def validate_email(cls, v: str) -> str:
        email_regex = r"^[\w\.-]+@[\w\.-]+\.\w+$"
        if not re.match(email_regex, v):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Format email tidak valid."
            )
        return v

    @field_validator("phone")
    @classmethod
    def validate_indonesian_phone(cls, v: str) -> str:
        # Format nomor HP Indonesia: diawali 08 atau +628, panjang 10-14 digit
        phone_regex = r"^(?:\+62|0)8[1-9][0-9]{7,11}$"
        if not re.match(phone_regex, v):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Format nomor HP harus menggunakan format Indonesia yang valid (contoh: 081234567890)."
            )
        return v

class CalonMahasiswaResponse(BaseModel):
    id: int
    nama_lengkap: str
    email: str
    phone: str
    tanggal_lahir: datetime
    alamat: str
    program_studi_id: int
    jalur_masuk_id: int
    status: str
    nim: Optional[str] = None
    created_at: Optional[datetime] = None
    approved_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)