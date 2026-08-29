"""
Otoyol Geçiş Ücretleri API - Giriş/Çıkış istasyon bazlı fiyat sorgulama
"""
from __future__ import annotations
import logging
from datetime import datetime
from typing import Optional

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from app.config import OTOYOL_PDF_MAP
from app.models import UcretBilgisi, CikisBilgisi, GirisCikisBilgisi, OtoyolDetay, OtoyolOzet, ApiYanit, OtoyolListesiYanit
from app.scraper import pdf_indir_ve_ayikla
from app.data import yedek_getir
from app.cache import onbellek

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Otoyol Geçiş Ücretleri API v1",
    description="""
Türkiye'deki ücretli otoyol ve köprülerin güncel geçiş ücretleri.

## Özellikler
- **19 otoyol ve köprü** için güncel ücretler
- **Giriş-çıkış istasyonu** bazlı fiyat sorgulama (otoyollar için)
- **6 araç sınıfı** desteği
- KGM resmi PDF'lerinden otomatik veri çekimi
""",
    version="1.0.0",
    docs_url="/docs",
)

app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])


async def _veri_getir(otoyol_id: str) -> dict | None:
    """KGM PDF'ten veya yedekten veri getir"""
    for no, bilgi in OTOYOL_PDF_MAP.items():
        if bilgi["kod"] == otoyol_id:
            sonuc = await pdf_indir_ve_ayikla(no)
            if sonuc and _dogrula(sonuc):
                return sonuc
            break
    return yedek_getir(otoyol_id)


def _normalize(s: str) -> str:
    """Türkçe karakterleri ASCII'ye çevir, lower-case yap"""
    tr_map = {
        'ç': 'c', 'Ç': 'c', 'ğ': 'g', 'Ğ': 'g', 'ı': 'i', 'İ': 'i',
        'ö': 'o', 'Ö': 'o', 'ş': 's', 'Ş': 's', 'ü': 'u', 'Ü': 'u',
    }
    result = ''
    for ch in s:
        result += tr_map.get(ch, ch)
    return result.lower()


def _eslesme(aranan: str, hedef: str) -> bool:
    """Türkçe karakter normalizasyonlu eşleşme"""
    a = _normalize(aranan)
    h = _normalize(hedef)
    return a == h or a in h or h in a


def _dogrula(v: dict) -> bool:
    if v["tip"] == "kopru":
        u = v.get("ucretler", [])
        return len(u) == 6 and {x["arac_sinifi"] for x in u} == {1, 2, 3, 4, 5, 6}
    else:
        gc = v.get("giris_cikis", {})
        return len(gc) >= 1


@app.get("/", response_model=ApiYanit)
async def ana_sayfa():
    return ApiYanit(basarili=True, mesaj="Otoyol Geçiş Ücretleri API v1 - /docs", veri={
        "otoyollar": "/api/v1/otoyollar",
        "detay": "/api/v1/otoyol/{id}",
        "istasyonlar": "/api/v1/otoyol/{id}/istasyonlar",
        "cikislar": "/api/v1/otoyol/{id}/cikislar?giris=...",
        "ucret": "/api/v1/ucret?otoyol_id=..&arac_sinifi=1&giris=..&cikis=..",
       "arac_siniflari": "/api/v1/arac-siniflari",
    })


@app.get("/api/v1/otoyollar", response_model=OtoyolListesiYanit)
async def otoyol_listesi(tip: Optional[str] = Query(None, description="'otoyol' veya 'kopru'")):
    ozetler = []
    for no, bilgi in OTOYOL_PDF_MAP.items():
        oid = bilgi["kod"]
        cached = onbellek.get(f"pdf_{no}")
        v = cached if cached and _dogrula(cached) else yedek_getir(oid)
        if not v:
            continue
        if tip and v["tip"] != tip:
            continue
        en_dusuk = None
        if v["tip"] == "kopru" and v.get("ucretler"):
            en_dusuk = v["ucretler"][0]["ucret"]
        elif v.get("giris_cikis"):
            ilk_giris = list(v["giris_cikis"].values())
            if ilk_giris and ilk_giris[0]:
                en_dusuk = ilk_giris[0][0]["ucretler"][0]["ucret"]

        ozetler.append(OtoyolOzet(
            otoyol_id=oid, otoyol_ad=v["otoyol_ad"], tip=v["tip"],
            isletmeci=v["isletmeci"],
            istasyon_sayisi=len(v.get("istasyonlar", [])),
            en_dusuk_ucret=en_dusuk,
        ))
    ozetler.sort(key=lambda x: (x.tip != "kopru", x.otoyol_ad))
    return OtoyolListesiYanit(basarili=True, toplam=len(ozetler), otoyollar=ozetler,
                              son_guncelleme=datetime.now().strftime("%d/%m/%Y %H:%M"))


@app.get("/api/v1/otoyol/{otoyol_id}", response_model=ApiYanit)
async def otoyol_detay(otoyol_id: str):
    v = await _veri_getir(otoyol_id)
    if not v:
        raise HTTPException(404, f"'{otoyol_id}' bulunamadı.")

    detay = {
        "otoyol_id": v["otoyol_id"], "otoyol_ad": v["otoyol_ad"],
        "tip": v["tip"], "isletmeci": v["isletmeci"],
        "gecerlilik_tarihi": v["gecerlilik_tarihi"],
    }

    if v["tip"] == "kopru":
        detay["ucretler"] = [UcretBilgisi(**u).model_dump() for u in v.get("ucretler", [])]
    else:
        detay["istasyonlar"] = v.get("istasyonlar", [])
        detay["giris_cikis"] = [
            GirisCikisBilgisi(giris=g, cikislar=[
                CikisBilgisi(istasyon=c["istasyon"], ucretler=[UcretBilgisi(**u) for u in c["ucretler"]])
                for c in cikislar
            ]).model_dump()
            for g, cikislar in v.get("giris_cikis", {}).items()
        ]

    return ApiYanit(basarili=True, mesaj=f"{v['otoyol_ad']} detayları.", veri=detay)


@app.get("/api/v1/otoyol/{otoyol_id}/istasyonlar", response_model=ApiYanit)
async def istasyon_listesi(otoyol_id: str):
    v = await _veri_getir(otoyol_id)
    if not v:
        raise HTTPException(404, f"'{otoyol_id}' bulunamadı.")
    if v["tip"] != "otoyol":
        raise HTTPException(400, f"'{otoyol_id}' bir köprüdür, istasyonu yoktur.")

    istasyonlar = v.get("istasyonlar", [])
    giris_yapilabilen = list(v.get("giris_cikis", {}).keys())

    return ApiYanit(basarili=True, mesaj=f"{len(istasyonlar)} istasyon.",
                    veri={"istasyonlar": istasyonlar, "giris_yapilabilen": giris_yapilabilen})


@app.get("/api/v1/otoyol/{otoyol_id}/cikislar", response_model=ApiYanit)
async def cikis_listesi(otoyol_id: str, giris: str = Query(..., description="Giriş istasyonu adı")):
    v = await _veri_getir(otoyol_id)
    if not v:
        raise HTTPException(404, f"'{otoyol_id}' bulunamadı.")
    if v["tip"] != "otoyol":
        raise HTTPException(400, "Bu bir köprü, giriş-çıkış sorgulanamaz.")

    gc = v.get("giris_cikis", {})

    # Tam eşleşme dene, yoksa normalize ederek
    if giris not in gc:
        for k in gc:
            if _eslesme(giris, k):
                giris = k
                break
        else:
            raise HTTPException(404, f"'{giris}' girişi bulunamadı. Mevcut: {list(gc.keys())}")

    cikislar = [CikisBilgisi(istasyon=c["istasyon"], ucretler=[UcretBilgisi(**u) for u in c["ucretler"]])
                for c in gc[giris]]

    return ApiYanit(basarili=True, mesaj=f"'{giris}' girişinden çıkılabilecek {len(cikislar)} istasyon.",
                    veri={"giris": giris, "cikislar": [c.model_dump() for c in cikislar]})


@app.get("/api/v1/ucret", response_model=ApiYanit)
async def ucret_sorgula(
    otoyol_id: str = Query(..., description="Otoyol/köprü ID'si"),
    arac_sinifi: int = Query(1, ge=1, le=6, description="Araç sınıfı (1-6)"),
    giris: Optional[str] = Query(None, description="Giriş istasyonu (otoyol için zorunlu)"),
    cikis: Optional[str] = Query(None, description="Çıkış istasyonu (otoyol için zorunlu)"),
):
    v = await _veri_getir(otoyol_id)
    if not v:
        raise HTTPException(404, f"'{otoyol_id}' bulunamadı.")

    if v["tip"] == "kopru":
        for u in v.get("ucretler", []):
            if u["arac_sinifi"] == arac_sinifi:
                return ApiYanit(basarili=True,
                    mesaj=f"{v['otoyol_ad']} - {arac_sinifi}. Sınıf: {u['ucret']:.2f} TL",
                    veri={"otoyol_id": v["otoyol_id"], "otoyol_ad": v["otoyol_ad"],
                          "tip": "kopru", "arac_sinifi": arac_sinifi, "ucret_tl": u["ucret"],
                          "gecerlilik_tarihi": v["gecerlilik_tarihi"]})
        raise HTTPException(404, f"{arac_sinifi}. sınıf ücreti bulunamadı.")

    # Otoyol: giriş-çıkış zorunlu
    if not giris or not cikis:
        raise HTTPException(400, "Otoyol sorgularında 'giris' ve 'cikis' parametreleri zorunludur.")

    gc = v.get("giris_cikis", {})

    # Giriş eşleştir (normalize)
    giris_key = giris
    if giris_key not in gc:
        for k in gc:
            if _eslesme(giris, k):
                giris_key = k
                break
        else:
            raise HTTPException(404, f"'{giris}' girişi bulunamadı.")

    # Çıkış eşleştir (normalize)
    for c in gc[giris_key]:
        if _eslesme(cikis, c["istasyon"]):
            for u in c["ucretler"]:
                if u["arac_sinifi"] == arac_sinifi:
                    return ApiYanit(basarili=True,
                        mesaj=f"{giris_key} → {c['istasyon']} - {arac_sinifi}. Sınıf: {u['ucret']:.2f} TL",
                        veri={"otoyol_id": v["otoyol_id"], "otoyol_ad": v["otoyol_ad"],
                              "tip": "otoyol", "giris": giris_key, "cikis": c["istasyon"],
                              "arac_sinifi": arac_sinifi, "ucret_tl": u["ucret"],
                              "gecerlilik_tarihi": v["gecerlilik_tarihi"]})

    mevcut = [c["istasyon"] for c in gc[giris_key]]
    raise HTTPException(404, f"'{cikis}' çıkışı bulunamadı. '{giris_key}' için mevcut çıkışlar: {mevcut}")


@app.get("/api/v1/arac-siniflari", response_model=ApiYanit)
async def arac_siniflari():
    from app.config import ARAC_SINIFLARI
    return ApiYanit(basarili=True, mesaj="Araç sınıfları.",
                    veri={"arac_siniflari": [{"sinif": k, "aciklama": v} for k, v in ARAC_SINIFLARI.items()]})


@app.get("/api/v1/cache/clear", response_model=ApiYanit)
async def onbellek_temizle():
    onbellek.clear()
    return ApiYanit(basarili=True, mesaj="Önbellek temizlendi.")


@app.on_event("startup")
async def baslangic():
    logger.info("KGM verileri çekiliyor...")
    for no in OTOYOL_PDF_MAP:
        await pdf_indir_ve_ayikla(no)
    logger.info("Başlangıç yüklemesi tamam.")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=8080, reload=True)
