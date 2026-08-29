"""
Yedek (fallback) veri modülü.
KGM PDF'leri okunamazsa bu veriler kullanılır.
"""
from __future__ import annotations
from typing import Dict, List


def _ucret_liste(*fiyatlar: float) -> List[Dict]:
    """(s1, s2, s3, s4, s5, s6) → 6 sınıf ücret listesi"""
    return [{"arac_sinifi": i + 1, "ucret": f} for i, f in enumerate(fiyatlar)]


# ── Köprü yedek verileri ──────────────────────────────────────────
KOPRU_YEDEK = {
    "O1-O2": {
        "otoyol_id": "O1-O2",
        "otoyol_ad": "15 Temmuz Şehitler ve Fatih Sultan Mehmet Köprüleri",
        "tip": "kopru", "isletmeci": "KGM",
        "gecerlilik_tarihi": "01/01/2026",
        "ucretler": _ucret_liste(59, 75, 168, 333, 440, 25),
    },
    "O5-Kopru": {
        "otoyol_id": "O5-Kopru",
        "otoyol_ad": "Osmangazi Köprüsü",
        "tip": "kopru", "isletmeci": "Otoyol A.Ş.",
        "gecerlilik_tarihi": "01/01/2026",
        "ucretler": _ucret_liste(995, 1590, 1890, 2505, 3165, 695),
    },
    "O7-Kopru": {
        "otoyol_id": "O7-Kopru",
        "otoyol_ad": "Yavuz Sultan Selim Köprüsü",
        "tip": "kopru", "isletmeci": "ICA",
        "gecerlilik_tarihi": "01/01/2026",
        "ucretler": _ucret_liste(35, 54, 70, 115, 150, 200),
    },
    "O6-Kopru": {
        "otoyol_id": "O6-Kopru",
        "otoyol_ad": "1915 Çanakkale Köprüsü",
        "tip": "kopru", "isletmeci": "ÇOK A.Ş.",
        "gecerlilik_tarihi": "01/01/2026",
        "ucretler": _ucret_liste(585, 840, 1320, 2100, 2695, 3510),
    },
}


# ── Otoyol yedek matris verileri ───────────────────────────────────
def _cikis(ad: str, *fiyatlar: float) -> Dict:
    return {"istasyon": ad, "ucretler": _ucret_liste(*fiyatlar)}


OTOYOL_YEDEK = {
    "O32": {
        "otoyol_id": "O32",
        "otoyol_ad": "İzmir - Çeşme Otoyolu",
        "tip": "otoyol", "isletmeci": "KGM",
        "gecerlilik_tarihi": "01/01/2026",
        "istasyonlar": ["Seferihisar (Güzelbahçe)", "Urla", "Karaburun", "Zeytinler", "Alaçatı", "Çeşme"],
        "giris_cikis": {
            "Seferihisar (Güzelbahçe)": [_cikis("Çeşme", 53, 56, 102, 115, 148, 20)],
            "Urla": [_cikis("Seferihisar (Güzelbahçe)", 49, 53, 56, 69, 115, 20), _cikis("Çeşme", 53, 56, 102, 115, 148, 20)],
            "Karaburun": [_cikis("Seferihisar (Güzelbahçe)", 49, 56, 59, 73, 115, 20), _cikis("Urla", 49, 53, 56, 69, 115, 20), _cikis("Çeşme", 53, 56, 65, 102, 115, 20)],
            "Zeytinler": [_cikis("Seferihisar (Güzelbahçe)", 53, 56, 65, 102, 115, 20), _cikis("Urla", 49, 56, 65, 102, 115, 20), _cikis("Karaburun", 49, 53, 56, 73, 115, 20), _cikis("Çeşme", 53, 56, 65, 102, 115, 20)],
            "Alaçatı": [_cikis("Seferihisar (Güzelbahçe)", 53, 56, 102, 115, 148, 20), _cikis("Urla", 53, 56, 56, 102, 115, 20), _cikis("Karaburun", 49, 56, 65, 102, 115, 20), _cikis("Zeytinler", 49, 53, 56, 73, 115, 20), _cikis("Çeşme", 53, 56, 102, 115, 148, 20)],
            "Çeşme": [_cikis("Seferihisar (Güzelbahçe)", 53, 56, 102, 115, 148, 20), _cikis("Urla", 53, 56, 102, 115, 148, 20), _cikis("Karaburun", 53, 56, 65, 102, 115, 20), _cikis("Zeytinler", 49, 56, 65, 102, 115, 20), _cikis("Alaçatı", 49, 53, 56, 69, 115, 20), _cikis("Çeşme", 53, 56, 102, 115, 148, 20)],
        },
    },
    "O4": {
        "otoyol_id": "O4",
        "otoyol_ad": "Anadolu Otoyolu (Çamlıca - Akıncı)",
        "tip": "otoyol", "isletmeci": "KGM",
        "gecerlilik_tarihi": "01/01/2026",
        "istasyonlar": ["Çamlıca", "Samandıra", "Sultanbeyli", "Mecidiye", "Kurtköy", "Orhanlı", "Ş.Pınar", "Gebze", "Körfez", "İzmit", "Sapanca", "Adapazarı", "Akyazı", "Hendek", "Düzce", "Kaynaşlı", "Bolu", "Gerede", "Akıncı"],
        "giris_cikis": {
            "Çamlıca": [_cikis("Akıncı", 338, 390, 522, 675, 811, 136)],
            "Samandıra": [_cikis("Çamlıca", 40, 45, 65, 102, 115, 15), _cikis("Akıncı", 305, 358, 522, 663, 798, 123)],
            "Sultanbeyli": [_cikis("Çamlıca", 40, 45, 56, 73, 115, 15), _cikis("Samandıra", 40, 45, 49, 69, 115, 15), _cikis("Akıncı", 305, 358, 522, 663, 798, 123)],
        },
    },
    "O31": {
        "otoyol_id": "O31",
        "otoyol_ad": "İzmir - Aydın Otoyolu",
        "tip": "otoyol", "isletmeci": "KGM",
        "gecerlilik_tarihi": "01/01/2026",
        "istasyonlar": ["Işıkkent", "Aydın Batı"],
        "giris_cikis": {
            "Işıkkent": [_cikis("Aydın Batı", 95, 135, 160, 205, 260, 340)],
            "Aydın Batı": [_cikis("Işıkkent", 95, 135, 160, 205, 260, 340)],
        },
    },
    "O3": {
        "otoyol_id": "O3",
        "otoyol_ad": "Avrupa Otoyolu (Mahmutbey - Edirne)",
        "tip": "otoyol", "isletmeci": "KGM",
        "gecerlilik_tarihi": "01/01/2026",
        "istasyonlar": ["Mahmutbey", "Edirne"],
        "giris_cikis": {
            "Mahmutbey": [_cikis("Edirne", 195, 280, 330, 420, 540, 705)],
            "Edirne": [_cikis("Mahmutbey", 195, 280, 330, 420, 540, 705)],
        },
    },
    "O31A": {
        "otoyol_id": "O31A",
        "otoyol_ad": "Aydın - Denizli Otoyolu",
        "tip": "otoyol", "isletmeci": "KGM",
        "gecerlilik_tarihi": "01/01/2026",
        "istasyonlar": ["Aydın", "Denizli"],
        "giris_cikis": {
            "Aydın": [_cikis("Denizli", 75, 105, 125, 160, 205, 270)],
            "Denizli": [_cikis("Aydın", 75, 105, 125, 160, 205, 270)],
        },
    },
    "O21": {
        "otoyol_id": "O21",
        "otoyol_ad": "Ankara - Niğde Otoyolu",
        "tip": "otoyol", "isletmeci": "KGM",
        "gecerlilik_tarihi": "01/01/2026",
        "istasyonlar": ["Ankara", "Niğde"],
        "giris_cikis": {
            "Ankara": [_cikis("Niğde", 165, 240, 280, 360, 460, 600)],
            "Niğde": [_cikis("Ankara", 165, 240, 280, 360, 460, 600)],
        },
    },
    "O21-O51": {
        "otoyol_id": "O21-O51",
        "otoyol_ad": "Çukurova Otoyolu (Niğde - Mersin - Adana)",
        "tip": "otoyol", "isletmeci": "KGM",
        "gecerlilik_tarihi": "01/01/2026",
        "istasyonlar": ["Niğde", "Mersin", "Adana Batı"],
        "giris_cikis": {},
    },
    "O52": {
        "otoyol_id": "O52",
        "otoyol_ad": "Çukurova Otoyolu (Adana - Gaziantep)",
        "tip": "otoyol", "isletmeci": "KGM",
        "gecerlilik_tarihi": "01/01/2026",
        "istasyonlar": ["Adana Doğu", "Gaziantep Batı"],
        "giris_cikis": {
            "Adana Doğu": [_cikis("Gaziantep Batı", 135, 195, 230, 295, 375, 490)],
            "Gaziantep Batı": [_cikis("Adana Doğu", 135, 195, 230, 295, 375, 490)],
        },
    },
    "O52-Sanliurfa": {
        "otoyol_id": "O52-Sanliurfa",
        "otoyol_ad": "Çukurova Otoyolu (Gaziantep - Şanlıurfa)",
        "tip": "otoyol", "isletmeci": "KGM",
        "gecerlilik_tarihi": "01/01/2026",
        "istasyonlar": ["Gaziantep Doğu", "Şanlıurfa"],
        "giris_cikis": {
            "Gaziantep Doğu": [_cikis("Şanlıurfa", 65, 95, 110, 140, 180, 235)],
            "Şanlıurfa": [_cikis("Gaziantep Doğu", 65, 95, 110, 140, 180, 235)],
        },
    },
    "O33": {
        "otoyol_id": "O33",
        "otoyol_ad": "Menemen - Aliağa - Çandarlı Otoyolu",
        "tip": "otoyol", "isletmeci": "KGM",
        "gecerlilik_tarihi": "01/01/2026",
        "istasyonlar": ["Menemen", "Aliağa", "Çandarlı"],
        "giris_cikis": {},
    },
    "O5": {
        "otoyol_id": "O5",
        "otoyol_ad": "Gebze - Orhangazi - İzmir Otoyolu",
        "tip": "otoyol", "isletmeci": "Otoyol A.Ş.",
        "gecerlilik_tarihi": "01/01/2026",
        "istasyonlar": ["Gebze", "Orhangazi", "İzmir"],
        "giris_cikis": {},
    },
    "O7": {
        "otoyol_id": "O7",
        "otoyol_ad": "Kuzey Marmara Otoyolu (Tamamı)",
        "tip": "otoyol", "isletmeci": "ICA",
        "gecerlilik_tarihi": "01/01/2026",
        "istasyonlar": ["Kınalı", "Odayeri", "YSS Köprüsü", "Kurtköy", "Akyazı"],
        "giris_cikis": {},
    },
    "O7-Avrupa": {
        "otoyol_id": "O7-Avrupa",
        "otoyol_ad": "Kuzey Marmara Avrupa (Kınalı - Odayeri)",
        "tip": "otoyol", "isletmeci": "ICA",
        "gecerlilik_tarihi": "01/01/2026",
        "istasyonlar": ["Kınalı", "Odayeri"],
        "giris_cikis": {},
    },
    "O7-Anadolu": {
        "otoyol_id": "O7-Anadolu",
        "otoyol_ad": "Kuzey Marmara Anadolu (Kurtköy - Akyazı)",
        "tip": "otoyol", "isletmeci": "ICA",
        "gecerlilik_tarihi": "01/01/2026",
        "istasyonlar": ["Kurtköy", "Akyazı"],
        "giris_cikis": {},
    },
    "O6": {
        "otoyol_id": "O6",
        "otoyol_ad": "Malkara - Çanakkale Otoyolu",
        "tip": "otoyol", "isletmeci": "ÇOK A.Ş.",
        "gecerlilik_tarihi": "01/01/2026",
        "istasyonlar": ["Malkara", "Çanakkale"],
        "giris_cikis": {},
    },
}


def yedek_getir(otoyol_id: str) -> Dict | None:
    """Otoyol/köprü için yedek veriyi döndür"""
    if otoyol_id in KOPRU_YEDEK:
        return KOPRU_YEDEK[otoyol_id]
    return OTOYOL_YEDEK.get(otoyol_id)
