"""
KGM PDF'lerinden otoyol ücret matrisini kazıma modülü

Format:
- Köprüler: SINIF → ÜCRET (basit)
- Otoyollar: İSTASYON × SINIF matrisi
  Her giriş istasyonu için: [sol istasyonlar..., son istasyon] fiyatları
"""
import io
import re
import logging
from typing import Dict, List, Optional, Tuple

import httpx
from pypdf import PdfReader

from app.config import KGM_PDF_BASE, OTOYOL_PDF_MAP
from app.cache import onbellek

logger = logging.getLogger(__name__)


def _pdf_metnini_cikar(pdf_icerik: bytes) -> str:
    """PDF'ten metin çıkar ve görünmez karakterleri temizle"""
    try:
        reader = PdfReader(io.BytesIO(pdf_icerik))
        metin = ""
        for sayfa in reader.pages:
            t = sayfa.extract_text()
            if t:
                metin += t + "\n"
        for ch in ["\u200b", "\u200c", "\u200d", "\ufeff"]:
            metin = metin.replace(ch, "")
        return metin
    except Exception as e:
        logger.error(f"PDF metin çıkarma hatası: {e}")
        return ""


def _fiyat_parse(f: str) -> float:
    """'1.590,00' veya '59,00' → 1590.0"""
    return float(f.replace(".", "").replace(",", "."))


def _parse_kopru(metin: str) -> Optional[List[Dict]]:
    """
    Köprü PDF'i ayrıştır: basit SINIF→ÜCRET eşlemesi
    
    Format 1 (tablo): 1  AÇIKLAMA  59,00  8,75  (güncel + eski ücret)
    Format 2 (basit): 1 995,00 ₺
    """
    ucretler = []
    satirlar = metin.strip().split("\n")

    # Format 1: İki fiyatlı (güncel + eski)
    for satir in satirlar:
        m = re.match(
            r"^\s*(\d)\s+(.+?)\s+(\d{1,3}(?:[\.,]\d{3})*[\.,]\d{2})\s+(\d{1,3}(?:[\.,]\d{3})*[\.,]\d{2})",
            satir,
        )
        if m:
            sinif = int(m.group(1))
            if 1 <= sinif <= 6:
                ucretler.append({"arac_sinifi": sinif, "ucret": _fiyat_parse(m.group(3))})

    if len(ucretler) >= 3:
        return _benzersiz(ucretler)

    # Format 2: Tek fiyatlı
    ucretler = []
    for satir in satirlar:
        m = re.match(r"^\s*(\d)\s+(\d{1,3}(?:\.\d{3})*,\d{2})", satir)
        if m:
            sinif = int(m.group(1))
            if 1 <= sinif <= 6:
                ucretler.append({"arac_sinifi": sinif, "ucret": _fiyat_parse(m.group(2))})

    return _benzersiz(ucretler) if len(ucretler) >= 3 else None


def _parse_otoyol_matris(metin: str) -> Optional[Dict]:
    """
    Otoyol PDF'indeki istasyon × sınıf matrisini ayrıştır.
    
    İstasyon isimleri header'dan değil, matris satırlarındaki
    büyük harfle başlayan satırlardan çıkarılır.
    """
    satirlar = metin.strip().split("\n")

    # "SINIF" başlık satırını bul
    baslik_idx = -1
    for i, satir in enumerate(satirlar):
        if re.search(r"SINIF|Sınıf|sınıf", satir):
            baslik_idx = i
            break
    if baslik_idx < 0:
        return None

    # 2. Her giriş istasyonu için fiyat satırlarını ayrıştır
    matris = {}
    istasyon_sirasi = []
    mevcut_istasyon = None
    
    for i in range(baslik_idx + 1, len(satirlar)):
        satir = satirlar[i].strip()
        if not satir:
            continue

        # İstasyon adı satırı mı?
        # Büyük harfle başlayan, rakamla başlamayan, fiyat içermeyen satır
        if re.match(r"^[A-ZÇĞİÖŞÜ]", satir) and not re.match(r"^\d", satir) and not re.search(r"\d+,\d{2}\s*$", satir):
            # İstasyon adını temizle: "SAMANDIRA 3,200 km" → "Samandıra"
            # veya "SEFERİHİSAR" → "Seferihisar"
            ad = re.split(r"\s+\d", satir)[0].strip()  # " km" veya mesafeden öncesini al
            ad = re.sub(r"\s*\(.*?\)\s*$", "", ad).strip()  # sondaki parantezi temizle
            
            # Önceki istasyonun parantezli devamı mı?
            if satir.startswith("(") and mevcut_istasyon:
                mevcut_istasyon = mevcut_istasyon + " " + satir
                if istasyon_sirasi:
                    istasyon_sirasi[-1] = mevcut_istasyon
                continue
            
            mevcut_istasyon = ad
            if ad not in istasyon_sirasi:
                istasyon_sirasi.append(ad)
            continue

        # "SEFERİHİSAR (GÜZELBAHÇE)" gibi iki satırlı isimler
        if satir.startswith("(G") and mevcut_istasyon:
            mevcut_istasyon = mevcut_istasyon + " " + satir
            if istasyon_sirasi:
                istasyon_sirasi[-1] = mevcut_istasyon
            continue

        # Fiyat satırı: "1 49,00 53,00" veya "1 53,00"
        m = re.match(r"^\s*(\d)\s+([\d\.,\s]+)$", satir)
        if m and mevcut_istasyon:
            sinif = int(m.group(1))
            if 1 <= sinif <= 6:
                fiyatlar_str = m.group(2)
                fiyatlar = re.findall(r"(\d{1,3}(?:\.\d{3})*,\d{2})", fiyatlar_str)
                
                if mevcut_istasyon not in matris:
                    matris[mevcut_istasyon] = {}
                if sinif not in matris[mevcut_istasyon]:
                    matris[mevcut_istasyon][sinif] = []
                
                for f in fiyatlar:
                    matris[mevcut_istasyon][sinif].append(_fiyat_parse(f))

    return {"istasyonlar": istasyon_sirasi, "matris": matris}


def _matris_to_cikislar(matris_veri: Dict) -> Dict[str, List[Dict]]:
    """
    Ham matris verisini giriş→çıkış formatına dönüştür.
    İstasyon sırası matris'in key sırasına göre belirlenir.
    """
    matris = matris_veri["matris"]
    # Matris key'lerini PDF'teki sıraya göre kullan (eklenme sırası)
    istasyonlar = list(matris.keys())
    
    if len(istasyonlar) < 2:
        # Header'dan gelen istasyonları dene
        istasyonlar = matris_veri.get("istasyonlar", [])
        # Sadece matriste olanları filtrele
        istasyonlar = [s for s in istasyonlar if s in matris]
    
    son_idx = len(istasyonlar) - 1
    sonuc = {}
    
    for giris_idx, giris_adi in enumerate(istasyonlar):
        if giris_adi not in matris:
            continue
        
        cikislar = []
        # Çıkış istasyonları: [0, 1, ..., giris_idx-1, son_idx]
        cikis_indeksleri = list(range(giris_idx)) + [son_idx]
        cikis_indeksleri = list(dict.fromkeys(cikis_indeksleri))
        
        for cikis_pos, cikis_idx in enumerate(cikis_indeksleri):
            if cikis_idx >= len(istasyonlar):
                continue
            cikis_adi = istasyonlar[cikis_idx]
            
            ucretler = []
            for sinif in range(1, 7):
                sinif_verisi = matris.get(giris_adi, {}).get(sinif, [])
                if cikis_pos < len(sinif_verisi):
                    ucret = sinif_verisi[cikis_pos]
                else:
                    ucret = None
                ucretler.append({"arac_sinifi": sinif, "ucret": ucret})
            
            if all(u["ucret"] is not None for u in ucretler):
                cikislar.append({"istasyon": cikis_adi, "ucretler": ucretler})
        
        if cikislar:
            sonuc[giris_adi] = cikislar
    
    return sonuc


def _benzersiz(ucretler: List[Dict]) -> List[Dict]:
    """Sınıfa göre benzersizleştir ve sırala"""
    benzersiz = {}
    for u in ucretler:
        if u["arac_sinifi"] not in benzersiz:
            benzersiz[u["arac_sinifi"]] = u
    return sorted(benzersiz.values(), key=lambda x: x["arac_sinifi"])


def _gecerlilik_tarihi_bul(metin: str) -> str:
    m = re.search(r"(\d{2}/\d{2}/\d{4})", metin)
    return m.group(1) if m else "Bilinmiyor"


async def pdf_indir_ve_ayikla(otoyol_no: str) -> Optional[Dict]:
    """PDF'i indir ve uygun formatta ayrıştır"""
    if otoyol_no not in OTOYOL_PDF_MAP:
        return None

    bilgi = OTOYOL_PDF_MAP[otoyol_no]
    pdf_url = f"{KGM_PDF_BASE}/{bilgi['dosya']}"
    cache_key = f"pdf_{otoyol_no}"
    
    cached = onbellek.get(cache_key)
    if cached:
        return cached

    try:
        async with httpx.AsyncClient(timeout=30.0, follow_redirects=True) as client:
            response = await client.get(pdf_url)
            response.raise_for_status()
            metin = _pdf_metnini_cikar(response.content)

        if not metin:
            return None

        gecerlilik = _gecerlilik_tarihi_bul(metin)
        temel = {
            "otoyol_id": bilgi["kod"],
            "otoyol_ad": bilgi["ad"],
            "tip": bilgi["tip"],
            "isletmeci": bilgi["isletmeci"],
            "gecerlilik_tarihi": gecerlilik,
        }

        if bilgi["tip"] == "kopru":
            ucretler = _parse_kopru(metin)
            if ucretler and len(ucretler) == 6:
                temel["ucretler"] = ucretler
                onbellek.set(cache_key, temel)
                return temel
        else:
            matris = _parse_otoyol_matris(metin)
            if matris and matris.get("istasyonlar"):
                cikislar = _matris_to_cikislar(matris)
                if cikislar:
                    temel["istasyonlar"] = matris["istasyonlar"]
                    temel["giris_cikis"] = cikislar
                    onbellek.set(cache_key, temel)
                    return temel

    except Exception as e:
        logger.error(f"PDF işleme hatası ({otoyol_no}): {e}")

    return None
