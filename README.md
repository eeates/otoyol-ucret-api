# 🛣️ Otoyol Geçiş Ücretleri API / Turkish Highway Toll API

[🇹🇷 Türkçe](#türkçe) | [🇬🇧 English](#english)

---

## 🇹🇷 Türkçe

Türkiye'deki **ücretli otoyol ve köprülerin** güncel geçiş ücretlerini sorgulayan REST API.

📡 **Veri Kaynağı:** [KGM (Karayolları Genel Müdürlüğü)](https://www.kgm.gov.tr) resmi PDF tarifeleri  
⚡ **Önbellek:** 24 saat bellek içi cache  
🔄 **Otomatik Güncelleme:** Uygulama başlangıcında tüm KGM PDF'leri indirilir ve ayrıştırılır  

### 🚀 Hızlı Başlangıç

```bash
# 1. Repo'yu klonla
git clone https://github.com/kullanici/otoyol-ucret-api.git
cd otoyol-ucret-api

# 2. Sanal ortam oluştur ve bağımlılıkları kur
python -m venv .venv
.venv\Scripts\activate  # Windows
# source .venv/bin/activate  # Linux/Mac
pip install -r requirements.txt

# 3. Başlat
python -m uvicorn app.main:app --host 0.0.0.0 --port 8080
```

🌐 API şimdi **http://localhost:8080** adresinde çalışıyor.  
📖 Swagger UI: **http://localhost:8080/docs**

---

### 📊 Desteklenen Otoyol ve Köprüler (19 adet)

| ID | Ad | Tip | İşletmeci |
|----|-----|-----|-----------|
| `O1-O2` | 15 Temmuz Şehitler ve FSM Köprüleri | Köprü | KGM |
| `O5-Kopru` | Osmangazi Köprüsü | Köprü | Otoyol A.Ş. |
| `O7-Kopru` | Yavuz Sultan Selim Köprüsü | Köprü | ICA |
| `O6-Kopru` | 1915 Çanakkale Köprüsü | Köprü | ÇOK A.Ş. |
| `O4` | Anadolu Otoyolu (Çamlıca - Akıncı) | Otoyol | KGM |
| `O3` | Avrupa Otoyolu (Mahmutbey - Edirne) | Otoyol | KGM |
| `O32` | İzmir - Çeşme Otoyolu | Otoyol | KGM |
| `O31` | İzmir - Aydın Otoyolu | Otoyol | KGM |
| `O31A` | Aydın - Denizli Otoyolu | Otoyol | KGM |
| `O5` | Gebze - Orhangazi - İzmir Otoyolu | Otoyol | Otoyol A.Ş. |
| `O7` | Kuzey Marmara Otoyolu (Tamamı) | Otoyol | ICA |
| `O7-Avrupa` | Kuzey Marmara Avrupa (Kınalı - Odayeri) | Otoyol | ICA |
| `O7-Anadolu` | Kuzey Marmara Anadolu (Kurtköy - Akyazı) | Otoyol | ICA |
| `O21` | Ankara - Niğde Otoyolu | Otoyol | KGM |
| `O21-O51` | Çukurova Otoyolu (Niğde - Mersin - Adana) | Otoyol | KGM |
| `O52` | Çukurova Otoyolu (Adana - Gaziantep) | Otoyol | KGM |
| `O52-Sanliurfa` | Çukurova Otoyolu (Gaziantep - Şanlıurfa) | Otoyol | KGM |
| `O33` | Menemen - Aliağa - Çandarlı Otoyolu | Otoyol | KGM |
| `O6` | Malkara - Çanakkale Otoyolu | Otoyol | ÇOK A.Ş. |

---

### 🔗 API Endpoint'leri

#### Köprü Ücreti Sorgulama
```http
GET /api/v1/ucret?otoyol_id=O1-O2&arac_sinifi=1
```
**Yanıt:**
```json
{
  "basarili": true,
  "mesaj": "15 Temmuz Şehitler Köprüsü - 1. Sınıf: 59.00 TL",
  "veri": {
    "otoyol_id": "O1-O2",
    "otoyol_ad": "15 Temmuz Şehitler ve Fatih Sultan Mehmet Köprüleri",
    "tip": "kopru",
    "arac_sinifi": 1,
    "ucret_tl": 59.0,
    "gecerlilik_tarihi": "01/01/2026"
  }
}
```

#### Otoyol Giriş-Çıkış Ücreti Sorgulama
```http
GET /api/v1/ucret?otoyol_id=O32&giris=Urla&cikis=Seferihisar&arac_sinifi=1
```
**Yanıt:**
```json
{
  "basarili": true,
  "mesaj": "URLA → SEFERİHİSAR (GÜZELBAHÇE) - 1. Sınıf: 49.00 TL",
  "veri": {
    "otoyol_id": "O32",
    "otoyol_ad": "İzmir - Çeşme Otoyolu",
    "giris": "URLA",
    "cikis": "SEFERİHİSAR (GÜZELBAHÇE)",
    "arac_sinifi": 1,
    "ucret_tl": 49.0
  }
}
```

#### İstasyon Listesi
```http
GET /api/v1/otoyol/O32/istasyonlar
```

#### Girişe Göre Çıkış Listesi
```http
GET /api/v1/otoyol/O32/cikislar?giris=Urla
```

#### Tüm Otoyol/Köprü Listesi
```http
GET /api/v1/otoyollar
GET /api/v1/otoyollar?tip=kopru    # Sadece köprüler
GET /api/v1/otoyollar?tip=otoyol   # Sadece otoyollar
```

#### Detaylı Bilgi
```http
GET /api/v1/otoyol/O4         # Anadolu Otoyolu tüm giriş-çıkış matrisi
```

#### Diğer
```http
GET /api/v1/arac-siniflari    # Araç sınıfları
GET /api/v1/cache/clear       # Önbelleği temizle (yeni veri çek)
GET /api/v1/cache/status      # Önbellek durumu
```

---

### 🚗 Araç Sınıfları

| Sınıf | Açıklama |
|-------|----------|
| 1 | Otomobil, Kamyonet (dingil mesafesi < 3.20m) |
| 2 | Minibüs |
| 3 | Otobüs |
| 4 | Kamyon (2 akslı) |
| 5 | Kamyon (3 akslı) |
| 6 | Kamyon (4 ve üzeri akslı) |

---

### 🏗️ Mimari

```
otoyolUcretApi/
├── app/
│   ├── main.py       # FastAPI uygulaması (endpoint'ler)
│   ├── scraper.py    # KGM PDF kazıma modülü
│   │                  #   - Köprü: basit sınıf→ücret
│   │                  #   - Otoyol: istasyon matrisi
│   ├── config.py     # 19 otoyol/köprü konfigürasyonu
│   ├── data.py       # Yedek statik veri
│   ├── models.py     # Pydantic modelleri
│   └── cache.py      # 24 saat bellek içi önbellek
├── requirements.txt
└── README.md
```

**Çalışma Mantığı:**
1. Başlangıçta 19 KGM PDF'si indirilir ve ayrıştırılır
2. Köprüler için basit sınıf→ücret eşlemesi yapılır
3. Otoyollar için istasyon × sınıf matrisi çıkarılır
4. Her istekte önce önbellek (24 saat) kontrol edilir
5. PDF verisi geçersizse yedek statik veri kullanılır

---

### ⚠️ Bilinen Kısıtlamalar

- KGM PDF'leri her giriş istasyonu için sadece **solundaki istasyonlara** ve **en sağdaki son istasyona** olan ücretleri içerir. Ara istasyonlar arası bazı güzergahlar sorgulanamayabilir.
- Tarifeler KGM tarafından güncellendiğinde, API yeniden başlatılmalı veya `/api/v1/cache/clear` çağrılmalıdır.
- Bazı işletmeci şirketlerin (Otoyol A.Ş., ICA) kendi güncel fiyatları KGM tarifesinden farklılık gösterebilir.

---

## 🇬🇧 English

A REST API that returns current toll prices for **toll highways and bridges in Turkey**.

📡 **Data Source:** [KGM (General Directorate of Highways)](https://www.kgm.gov.tr) official PDF tariff documents  
⚡ **Caching:** 24-hour in-memory cache  
🔄 **Auto-Update:** All KGM PDFs are downloaded and parsed on startup  

### 🚀 Quick Start

```bash
git clone https://github.com/user/otoyol-ucret-api.git
cd otoyol-ucret-api
python -m venv .venv
source .venv/bin/activate  # Linux/Mac
# .venv\Scripts\activate   # Windows
pip install -r requirements.txt
python -m uvicorn app.main:app --host 0.0.0.0 --port 8080
```

🌐 API running at **http://localhost:8080**  
📖 Swagger UI at **http://localhost:8080/docs**

### 🔗 API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/v1/ucret?otoyol_id=..&arac_sinifi=1` | Bridge toll query |
| `GET` | `/api/v1/ucret?otoyol_id=..&giris=A&cikis=B&arac_sinifi=1` | Highway entry→exit toll |
| `GET` | `/api/v1/otoyollar` | List all highways & bridges |
| `GET` | `/api/v1/otoyol/{id}` | Detailed info with full matrix |
| `GET` | `/api/v1/otoyol/{id}/istasyonlar` | List all stations |
| `GET` | `/api/v1/otoyol/{id}/cikislar?giris=X` | Valid exits for an entry |
| `GET` | `/api/v1/arac-siniflari` | Vehicle classes |
| `GET` | `/api/v1/cache/clear` | Clear cache |

### 🚗 Vehicle Classes

| Class | Description |
|-------|-------------|
| 1 | Car, Pickup (axle distance < 3.20m) |
| 2 | Minibus |
| 3 | Bus |
| 4 | Truck (2 axles) |
| 5 | Truck (3 axles) |
| 6 | Truck (4+ axles) |

### 🏗️ Architecture

- **FastAPI** for the REST API
- **pypdf** for PDF text extraction
- **httpx** for async HTTP requests
- **In-memory cache** with 24h TTL
- **Fallback static data** when PDF parsing fails

---

## 📄 Lisans / License

MIT
