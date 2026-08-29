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
import pdfplumber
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



def _hucre_temiz(hucre) -> Optional[str]:
    if hucre is None:
        return None
    return re.sub(r"\s+", " ", str(hucre)).strip() or None


def _istasyon_adi(hucre: str) -> str:
    ad = re.sub(r"\s*\([^)]*\)\s*", " ", hucre)
    return re.sub(r"\s+", " ", ad).strip()


def _gate_gecerli(adi: str) -> bool:
    """Gişe adı en az 3 harf içermeli; '1' gibi junk değerleri ve
    'Not: Ücretlere KDV dahildir.' gibi dipnot satırlarını eler."""
    up = adi.upper()
    if "KDV" in up or up.startswith("NOT") or "ÜCRETSİZ" in up:
        return False
    return bool(adi) and len(adi) >= 3 and sum(ch.isalpha() for ch in adi) >= 3


def _istasyon_gecerli(adi: str) -> bool:
    """İstasyon adı harf içermeli; '1' gibi sayısal ve dikey filigran
    (bütün heceleri ≤2 harf) değerleri eler."""
    if not adi or adi.isdigit():
        return False
    if not any(ch.isalpha() for ch in adi):
        return False
    tokens = adi.split()
    if tokens and all(len(t) <= 2 for t in tokens):
        return False
    return True


def _parse_otoyol_tablo(pdf_icerik: bytes) -> Optional[Dict]:
    """
    KGM ücret PDF'lerini pdfplumber tablo çıkarımıyla ayrıştırır.

    Tablo düzeni (gerçek PDF'lerden doğrulandı):
      - Başlık: 'İSTASYON' + 'SINIF' + ÇIKIŞ GİŞELERİ (tek satırda O-5,
        iki satırda O-4/O-7)
      - Değerler (satır=giriş istasyonu, kolon=çıkış gişesi):
          * kolon != giriş: giriş↔çıkış çift ücreti
          * giriş kendi kolonunda: tek-yön tablolarda (O-4/O-7) EN SON
            istasyona ücret; çift-yönlü kolonlu tablolarda (O-5) atlanır
      - O-5 gibi PDF'ler bölümlüdür; her bölüm kendi gişe listesiyle başlar
    """
    bolumler: List[Dict] = []
    tum_istasyonlar: List[str] = []

    gates: Optional[List[str]] = None
    satir_verileri: List[Tuple[str, int, Dict[str, float]]] = []

    def bolumu_kapat():
        nonlocal gates, satir_verileri
        if not gates or not satir_verileri:
            gates, satir_verileri = None, []
            return
        gates_f = [_istasyon_adi(g) for g in gates if _gate_gecerli(g)]
        if len(gates_f) < 2:
            gates, satir_verileri = None, []
            return
        tek_yon = len(set(gates_f)) == len(gates_f)
        son_gate = gates_f[-1]
        matris: Dict[str, Dict[int, Dict[str, float]]] = {}
        istasyonlar: List[str] = []
        for istasyon, sinif, hucreler in satir_verileri:
            if istasyon not in istasyonlar:
                istasyonlar.append(istasyon)
        for istasyon in istasyonlar:
            if istasyon not in gates_f:
                continue
            i = gates_f.index(istasyon)
            ciftler = matris.setdefault(istasyon, {}).setdefault(0, {})
            ciftler_s = matris[istasyon]
            for j, g in enumerate(gates_f):
                if j == i:
                    continue
                for ist2, sinif2, h2 in satir_verileri:
                    if ist2 != istasyon:
                        continue
                    for g_name, fee in h2.items():
                        if _istasyon_adi(g_name) == g:
                            ciftler_s.setdefault(sinif2, {})[g] = fee
            if tek_yon:
                # kendi kolonu = son istasyona ücret (son istasyon hariç)
                for ist2, sinif2, h2 in satir_verileri:
                    if ist2 == son_gate:
                        continue
                    if ist2 != istasyon:
                        continue
                    for g_name, fee in h2.items():
                        if _istasyon_adi(g_name) == istasyon:
                            ciftler_s.setdefault(sinif2, {})[son_gate] = fee
        if istasyonlar:
            bolumler.append({"istasyonlar": istasyonlar, "matris": matris})
            for ist in istasyonlar:
                if ist not in tum_istasyonlar:
                    tum_istasyonlar.append(ist)
        gates, satir_verileri = None, []

    try:
        with pdfplumber.open(io.BytesIO(pdf_icerik)) as pdf:
            for page in pdf.pages:
                for table in page.extract_tables():
                    if not table or max(len(r) for r in table) < 5:
                        continue
                    gate_bekleniyor = False
                    mevcut_istasyon: Optional[str] = None
                    for row in table:
                        cells = [_hucre_temiz(c) for c in row]
                        if len(cells) < 3:
                            continue
                        upper = [(c or "").upper() for c in cells]

                        if any("ÜCRETSİZ" in c for c in upper if c):
                            continue

                        ist_idx = next(
                            (i for i, c in enumerate(upper) if "İSTASYON" in c), None
                        )
                        sinif_idx = next(
                            (i for i, c in enumerate(upper) if "SINIF" in c), None
                        )

                        if ist_idx is not None and sinif_idx is not None:
                            bolumu_kapat()
                            aday = [
                                _istasyon_adi(c)
                                for i, c in enumerate(cells)
                                if i > sinif_idx and c and _gate_gecerli(_istasyon_adi(c))
                            ]
                            if len(aday) >= 2:
                                gates = aday
                                satir_verileri = []
                            else:
                                gates = None
                                gate_bekleniyor = True
                            continue

                        if gate_bekleniyor:
                            aday = [
                                _istasyon_adi(c)
                                for c in cells[3:]
                                if c and _gate_gecerli(_istasyon_adi(c))
                            ]
                            if len(aday) >= 2:
                                gates = aday
                                satir_verileri = []
                            gate_bekleniyor = False
                            continue

                        # İstasyon adı: önce kolon 1, boşsa kolon 0
                        istasyon_h = cells[1] or cells[0]
                        if istasyon_h and _istasyon_gecerli(_istasyon_adi(istasyon_h)):
                            mevcut_istasyon = _istasyon_adi(istasyon_h)

                        # Sınıf hücresi: kolon 1 veya 2'de 1-6
                        sinif_h = None
                        fee_start = None
                        for i in (1, 2):
                            if i < len(cells) and cells[i] in ("1", "2", "3", "4", "5", "6"):
                                sinif_h = cells[i]
                                fee_start = i + 1
                                break
                        if sinif_h is None or mevcut_istasyon is None:
                            continue
                        if not gates:
                            continue

                        hucreler: Dict[str, float] = {}
                        for i, c in enumerate(cells):
                            if i < fee_start or not c:
                                continue
                            gi = i - fee_start
                            if gi < 0 or gi >= len(gates):
                                continue
                            gate_adi = gates[gi]
                            if not _gate_gecerli(gate_adi):
                                continue
                            try:
                                hucreler[gate_adi] = _fiyat_parse(c)
                            except ValueError:
                                continue
                        if hucreler:
                            satir_verileri.append((mevcut_istasyon, int(sinif_h), hucreler))
    finally:
        bolumu_kapat()

    if not bolumler:
        return None
    return {"bolumler": bolumler, "istasyonlar": tum_istasyonlar}


def _bolumler_to_cikislar(tablo_veri: Dict) -> Dict[str, List[Dict]]:
    """
    Bölümlere ayrılmış çift (giriş↔çıkış) verisini giriş→çıkış listesine çevirir.
    """
    sonuc: Dict[str, List[Dict]] = {}
    for bolum in tablo_veri.get("bolumler", []):
        for giris_adi, sinif_map in bolum["matris"].items():
            cikislar_map = sonuc.setdefault(giris_adi, {})
            for cikis_adi in sorted(sinif_map.get(0, {}).keys()):
                pass
    # yeniden kur: sinif_map anahtarı 0 tek sözlük; sınıflara ayır
    sonuc = {}
    for bolum in tablo_veri.get("bolumler", []):
        for giris_adi, sinif_map in bolum["matris"].items():
            cikis_ada_to_ucretler = sonuc.setdefault(giris_adi, {})
            for sinif in range(1, 7):
                for cikis_adi, fee in sinif_map.get(sinif, {}).items():
                    cikis_ada_to_ucretler.setdefault(
                        cikis_adi, {s: None for s in range(1, 7)}
                    )[sinif] = fee
    sonuc_list = {}
    for giris_adi, cikislar_map in sonuc.items():
        cikislar = []
        for cikis_adi, ucretler in cikislar_map.items():
            if all(ucretler[s] is not None for s in range(1, 7)):
                cikislar.append(
                    {
                        "istasyon": cikis_adi,
                        "ucretler": [
                            {"arac_sinifi": s, "ucret": ucretler[s]}
                            for s in range(1, 7)
                        ],
                    }
                )
        if cikislar:
            cikislar.sort(key=lambda c: c["istasyon"])
            sonuc_list[giris_adi] = cikislar
    return sonuc_list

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
            # Birincil yöntem: pdfplumber tablo çıkarımı
            try:
                tablo = _parse_otoyol_tablo(response.content)
                if tablo:
                    cikislar = _bolumler_to_cikislar(tablo)
                    if cikislar:
                        temel["istasyonlar"] = tablo["istasyonlar"]
                        temel["giris_cikis"] = cikislar
                        onbellek.set(cache_key, temel)
                        return temel
            except Exception as e:
                logger.warning(
                    f"Tablo ayrıştırma başarısız ({otoyol_no}), metin yöntemi denenecek: {e}"
                )
            # Yedek yöntem: eski metin tabanlı ayrıştırma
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
