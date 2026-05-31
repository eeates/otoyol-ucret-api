"""
Pydantic modelleri - API istek/yanıt şemaları
"""
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime


class UcretBilgisi(BaseModel):
    arac_sinifi: int = Field(description="Araç sınıfı (1-6)")
    arac_aciklama: str = Field(default="", description="Araç sınıfı açıklaması")
    ucret: float = Field(description="Geçiş ücreti (TL)")


class CikisBilgisi(BaseModel):
    istasyon: str = Field(description="Çıkış istasyonu adı")
    ucretler: List[UcretBilgisi] = Field(description="6 araç sınıfı için ücretler")


class GirisCikisBilgisi(BaseModel):
    giris: str = Field(description="Giriş istasyonu adı")
    cikislar: List[CikisBilgisi] = Field(description="Bu girişten çıkılabilecek istasyonlar")


class OtoyolDetay(BaseModel):
    otoyol_id: str
    otoyol_ad: str
    tip: str
    isletmeci: str
    gecerlilik_tarihi: str
    istasyonlar: Optional[List[str]] = Field(default=None, description="Tüm istasyon listesi (sadece otoyol)")
    ucretler: Optional[List[UcretBilgisi]] = Field(default=None, description="Tüm sınıf ücretleri (sadece köprü)")
    giris_cikis: Optional[List[GirisCikisBilgisi]] = Field(default=None, description="Giriş-çıkış matrisi (sadece otoyol)")
    son_guncelleme: datetime = Field(default_factory=datetime.now)


class OtoyolOzet(BaseModel):
    otoyol_id: str
    otoyol_ad: str
    tip: str
    isletmeci: str
    istasyon_sayisi: int = Field(default=0, description="İstasyon sayısı (otoyol için)")
    en_dusuk_ucret: Optional[float] = Field(default=None, description="1. sınıf için referans ücret")


class ApiYanit(BaseModel):
    basarili: bool
    mesaj: str
    veri: Optional[dict] = None
    timestamp: datetime = Field(default_factory=datetime.now)


class OtoyolListesiYanit(BaseModel):
    basarili: bool
    toplam: int
    otoyollar: List[OtoyolOzet]
    son_guncelleme: str
