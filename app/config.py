"""
Uygulama yapılandırması
"""
import os
from pathlib import Path

# Proje kök dizini
BASE_DIR = Path(__file__).resolve().parent.parent

# KGM PDF URL'leri için temel URL
KGM_BASE_URL = "https://www.kgm.gov.tr"
KGM_PDF_BASE = f"{KGM_BASE_URL}/SiteCollectionDocuments/KGMdocuments/Otoyollar/OtoyolKopruUcret/2026Gecis_Ucret"

# Önbellek süresi (saniye) - 24 saat
CACHE_TTL = 86400

# PDF dosyaları ve karşılık geldikleri otoyol/köprü listesi
OTOYOL_PDF_MAP = {
    "1": {
        "dosya": "1-15Temmuz-FSM.pdf",
        "ad": "15 Temmuz Şehitler ve Fatih Sultan Mehmet Köprüleri",
        "kod": "O1-O2",
        "tip": "kopru",
        "isletmeci": "KGM",
    },
    "2": {
        "dosya": "2-Osmangazi.pdf",
        "ad": "Osmangazi Köprüsü",
        "kod": "O5-Kopru",
        "tip": "kopru",
        "isletmeci": "Otoyol A.Ş.",
    },
    "3": {
        "dosya": "3-YSSKoprusu.pdf",
        "ad": "Yavuz Sultan Selim Köprüsü",
        "kod": "O7-Kopru",
        "tip": "kopru",
        "isletmeci": "ICA",
    },
    "4": {
        "dosya": "4-1915Canakkale.pdf",
        "ad": "1915 Çanakkale Köprüsü",
        "kod": "O6-Kopru",
        "tip": "kopru",
        "isletmeci": "ÇOK A.Ş.",
    },
    "5": {
        "dosya": "5-AnadoluOtoyoluCamlica-Akinci.pdf",
        "ad": "Anadolu Otoyolu (Çamlıca - Akıncı)",
        "kod": "O4",
        "tip": "otoyol",
        "isletmeci": "KGM",
    },
    "6": {
        "dosya": "6-Izmir-Cesme.pdf",
        "ad": "İzmir - Çeşme Otoyolu",
        "kod": "O32",
        "tip": "otoyol",
        "isletmeci": "KGM",
    },
    "7": {
        "dosya": "7-Izmir-Aydin.pdf",
        "ad": "İzmir - Aydın Otoyolu",
        "kod": "O31",
        "tip": "otoyol",
        "isletmeci": "KGM",
    },
    "8": {
        "dosya": "8-CukurovaOtoyoluAdana-Gaziantep.pdf",
        "ad": "Çukurova Otoyolu (Adana - Gaziantep)",
        "kod": "O52",
        "tip": "otoyol",
        "isletmeci": "KGM",
    },
    "9": {
        "dosya": "9-CukurovaOtoyoluGaziantep-Sanliurfa.pdf",
        "ad": "Çukurova Otoyolu (Gaziantep - Şanlıurfa)",
        "kod": "O52-Sanliurfa",
        "tip": "otoyol",
        "isletmeci": "KGM",
    },
    "10": {
        "dosya": "10-CukurovaOtoyoluNigde-Mersin-Adana.pdf",
        "ad": "Çukurova Otoyolu (Niğde - Mersin - Adana)",
        "kod": "O21-O51",
        "tip": "otoyol",
        "isletmeci": "KGM",
    },
    "11": {
        "dosya": "11-AvrupaOtoyoluMahmutbey-Edirne.pdf",
        "ad": "Avrupa Otoyolu (Mahmutbey - Edirne)",
        "kod": "O3",
        "tip": "otoyol",
        "isletmeci": "KGM",
    },
    "12": {
        "dosya": "12-Gebze-Orhangazi-Izmir.pdf",
        "ad": "Gebze - Orhangazi - İzmir Otoyolu",
        "kod": "O5",
        "tip": "otoyol",
        "isletmeci": "Otoyol A.Ş.",
    },
    "13": {
        "dosya": "13-YSSKuzeyCevreYolu.pdf",
        "ad": "Yavuz Sultan Selim Köprüsü ve Kuzey Çevre Otoyolu",
        "kod": "O7",
        "tip": "otoyol",
        "isletmeci": "ICA",
    },
    "14": {
        "dosya": "14-KMOAvrupaKinali-Odayeri.pdf",
        "ad": "Kuzey Marmara Avrupa (Kınalı - Odayeri) Otoyolu",
        "kod": "O7-Avrupa",
        "tip": "otoyol",
        "isletmeci": "ICA",
    },
    "15": {
        "dosya": "15-KMOAnadoluKurtkoy-Akyazi.pdf",
        "ad": "Kuzey Marmara Anadolu (Kurtköy - Akyazı) Otoyolu",
        "kod": "O7-Anadolu",
        "tip": "otoyol",
        "isletmeci": "ICA",
    },
    "16": {
        "dosya": "16-Menemen-Aliaga-Candarli.pdf",
        "ad": "Menemen - Aliağa - Çandarlı Otoyolu",
        "kod": "O33",
        "tip": "otoyol",
        "isletmeci": "KGM",
    },
    "17": {
        "dosya": "17-Ankara-Nigde.pdf",
        "ad": "Ankara - Niğde Otoyolu",
        "kod": "O21",
        "tip": "otoyol",
        "isletmeci": "KGM",
    },
    "18": {
        "dosya": "18-Malkara-Canakkale.pdf",
        "ad": "Malkara - Çanakkale (1915 Çanakkale Köprüsü dahil) Otoyolu",
        "kod": "O6",
        "tip": "otoyol",
        "isletmeci": "ÇOK A.Ş.",
    },
    "19": {
        "dosya": "19-Aydin-Denizli.pdf",
        "ad": "Aydın - Denizli Otoyolu",
        "kod": "O31A",
        "tip": "otoyol",
        "isletmeci": "KGM",
    },
}

# Araç sınıfları
ARAC_SINIFLARI = {
    1: "1. Sınıf (Otomobil, Kamyonet - dingil mesafesi < 3.20m)",
    2: "2. Sınıf (Minibüs)",
    3: "3. Sınıf (Otobüs)",
    4: "4. Sınıf (Kamyon - 2 akslı)",
    5: "5. Sınıf (Kamyon - 3 akslı)",
    6: "6. Sınıf (Kamyon - 4 ve üzeri akslı)",
}
