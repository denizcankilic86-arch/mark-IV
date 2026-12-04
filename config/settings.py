# config/settings.py
import os

# --- ÇALIŞMA MODLARI ---
# TRUE: Simüle işlemler, sanal bakiye (GERÇEK VERİYLE, SAHTE PARAYLA). FALSE: Gerçek para (PRO Mod)
TEST_MODE = True

# --- ÇOKLU EVREN PARİTE LİSTESİ (10 BÜYÜK KALE) ---
POPULER_PARITELER = [
    "btcusdt", "ethusdt", "solusdt", "bnbusdt", "adausdt",
    "xrpusdt", "dotusdt", "avaxusdt", "linkusdt", "dogeusdt"
]

TARGET_SYMBOL = "BTCUSDT"

# --- TARGETS (KUTSAL HEDEFİMİZ) ---
MIN_BACKTEST_WIN_RATE = 90.0

# --- RİSK / POZİSYON BÜYÜKLÜĞÜ ---
SANAL_BASLANGIC_BAKIYESI = 1000.0
ISLEM_BUTCESI = 50.0       # Bir işleme ayrılabilecek ÜST SINIR marjin (USD)
MIN_ISLEM_BUTCESI = 10.0   # Bakiye küçülse bile bir işleme ayrılacak ALT SINIR marjin (USD)
KALDIRAC = 5                # Kaldıraç çarpanı

# [YENİ] Pozisyon büyüklüğü artık bakiyeye göre ÖLÇEKLENİYOR.
# gercek_butce = clamp(bakiye * MAX_ISLEM_BUTCESI_ORANI, MIN_ISLEM_BUTCESI, ISLEM_BUTCESI)
# Böylece bakiye büyüdükçe pozisyonlar büyür, küçüldükçe küçülür (sabit $50 yerine).
MAX_ISLEM_BUTCESI_ORANI = 0.05  # Tek işlem marjini, bakiyenin %5'i olsun (ISLEM_BUTCESI'ni geçmemek kaydıyla)

# [YENİ] Likidasyon güvenliği: SL mesafesi hiçbir zaman teorik likidasyon mesafesinin
# şu oranından fazlasını kapsamasın (5x kaldıraçta teorik likidasyon ~%20 harekettir,
# SL bunun çok altında, örn. %16'sında tetiklenmeli - aksi halde SL'e gelmeden
# likide olma riski var, özellikle kaldıraç ileride artırılırsa kritik olur).
LIKIDASYON_GUVENLIK_KATSAYISI = 0.8

# --- KOMİSYON / SLIPPAGE MODELİ (YENİ) ---
# Binance vadeli işlemde tipik taker komisyonu ~%0.04-0.05 (hesap seviyesine göre değişir).
# Round-trip (giriş+çıkış) maliyeti bu yüzden ~2 katı kadar oluyor.
TAKER_KOMISYON_ORANI = 0.0004      # %0.04 - her giriş/çıkış işleminde notional üzerinden kesilir
TAHMINI_SLIPPAGE_YUZDE = 0.0005    # %0.05 - gerçek dolum fiyatının sinyal fiyatından sapması (aleyhe yönde varsayılır)

# [YENİ] Bir işlem, ancak TP1 hedefi round-trip komisyon+slippage maliyetinin en az
# şu katı kadar net kâr bırakıyorsa açılır. Aksi halde "küçük işlem komisyonda erir" -
# bot o sinyali atlar.
MIN_KOMISYON_KARSILAMA_KATSAYISI = 3.0

# --- KORELASYON / TOPLAM MARUZİYET LİMİTİ (YENİ) ---
# 10 coin bağımsız değerlendiriliyor ama çoğu altcoin BTC ile birlikte hareket eder.
# Aynı yönde (LONG ya da SHORT) açık pozisyonların TOPLAM notional'i, bakiyenin şu
# oranını geçemez - böylece tek bir makro harekette tüm pozisyonlar birden gitmez.
MAX_NET_MARUZIYET_ORANI = 0.6  # bakiyenin %60'ı

# --- MUTASYON GÜVENLİK PAYI (AŞIRI UYUM / OVERFITTING KORUMASI) (YENİ) ---
# Eskiden müfettiş, başarı oranı hedefin altında olduğu HER döngüde (pratikte her
# saniye) parametreleri büküyordu - bu hem anlamsız bir gürültüydü hem de aşırı uyum
# riski taşıyordu. Artık iki güvenlik payı var:
MIN_MUTASYON_ORNEK_SAYISI = 10     # bir coin/indikatör en az bu kadar TP+SL örneğine sahip olmadan silah değişimi yapılmaz
MUTASYON_MIN_ARALIK_SANIYE = 300   # aynı paritede iki mutasyon arasında en az bu kadar süre geçmeli (5dk)

# --- TRAILING STOP (YENİ) ---
# TP1 alındıktan sonra SL sadece breakeven'da sabit kalmıyor; fiyat lehe gittikçe
# ATR biriminin şu katı kadar geriden takip ediyor (kârı kilitlemek için).
TRAILING_ATR_CARPAN = 0.8

# --- ÇOKLU ZAMAN DİLİMİ ONAYI (YENİ) ---
# Ayrı bir 15m/1h REST çağrısı yapmak yerine (ekstra sunucu/borsa yükü olmasın diye),
# zaten elimizde olan 1 dakikalık mum havuzundan iki EMA ile "üst zaman dilimi eğilimi"
# yaklaşık olarak çıkarılıyor. Bu tam bir 1h mumu değildir ama ek ağ isteği gerektirmez.
UST_ZAMAN_DILIMI_EMA_KISA = 20
UST_ZAMAN_DILIMI_EMA_UZUN = 60

# --- SİLAH SEÇİMİNDE PİYASA REJİMİ ÖNCELİĞİ (YENİ) ---
# Müfettiş artık sadece geçmiş TP/SL oranına değil, o anki piyasa rejimine
# (trend mi yatay mı) hangi indikatörün mantıken daha uygun olduğuna da bakıyor.
# fit > 1.0  -> bu rejimde bu silah avantajlı, fit < 1.0 -> dezavantajlı
SILAH_REJIM_UYUMU = {
    "RSI":        {"trend": 0.85, "yatay": 1.15},
    "BOLLINGER":  {"trend": 0.85, "yatay": 1.20},
    "MACD":       {"trend": 1.25, "yatay": 0.75},
    "STOCH_RSI":  {"trend": 0.80, "yatay": 1.25},
}

# --- SUNUCU / AĞ YÜKÜ AYARLARI ---
# Piyasa rejimi (dominans) ve ping gibi dış kaynaklı veriler her saniye değil,
# bu periyotlarla (saniye) yenilenir. Bu, gereksiz dış istekleri ve CPU yükünü önler.
DOMINANS_YENILEME_SANIYE = 60
PING_OLCUM_YENILEME_SANIYE = 600  # zaten rapor periyoduyla senkron

# --- MİNİMUM STOP MESAFESİ ---
# ATR çok düşük çıktığında (düşük oynaklık / yetersiz mum geçmişi), SL/TP
# giriş fiyatına yapışıp anlamsız derecede dar aralıklar oluşabiliyordu.
# Bu yüzden stop mesafesi, fiyatın en az şu yüzdesi kadar olmak zorunda:
MIN_STOP_MESAFESI_YUZDE = 0.004  # %0.4 - ATR bundan küçükse bu taban kullanılır

# --- MATRİS MUTASYON HAVUZU (MÜFETTİŞİN DEĞİŞTİREBİLECEĞİ BAŞLANGIÇ AYARLARI) ---
DYNAMIC_SETTINGS = {
    "PİYASA_TİPİ": "BİLİNMİYOR",
    "RSI_PERIOD": 14,
    "ATR_PERIOD": 14,
    "ATR_STOP_CARPAN": 1.5,
    "RSI_LONG_GIRIS": 30.0,
    "RSI_SHORT_GIRIS": 70.0,
}

# --- [YENİ] COIN OYNAKLIK SINIFLARI VE SINIF BAZLI RSI EŞİKLERİ ---
# Sorun: BTC/ETH/BNB gibi büyük coinler yüzdesel olarak çok daha dar bantta
# hareket eder; hepsine aynı RSI 30/70 eşiğini uygulamak bu coinlerde neredeyse
# hiç sinyal üretilmemesine yol açıyordu. Çözüm: her coin, oynaklığına göre bir
# sınıfa atanıyor, her sınıfın kendi (daha gerçekçi) RSI eşiği var. Kaliteyi
# korumak için zaten oynak olan coinlerin eşiği gevşetilmedi, sadece durgun
# büyük coinlerinki daraltıldı (50'ye yaklaştırıldı) ki daha kolay tetiklensin.
PARITE_OYNAKLIK_SINIFI = {
    "btcusdt": "DUSUK", "ethusdt": "DUSUK", "bnbusdt": "DUSUK",
    "solusdt": "ORTA", "adausdt": "ORTA", "dotusdt": "ORTA", "linkusdt": "ORTA",
    "xrpusdt": "YUKSEK", "avaxusdt": "YUKSEK", "dogeusdt": "YUKSEK",
}

RSI_SINIF_ESIKLERI = {
    "DUSUK":  {"long": 40.0, "short": 60.0},   # BTC/ETH/BNB - dar bantta hareket eder, eşik 50'ye yakın
    "ORTA":   {"long": 32.0, "short": 68.0},   # orijinal davranışa yakın
    "YUKSEK": {"long": 28.0, "short": 72.0},   # zaten oynak, gereksiz sık tetiklenmesin diye biraz sıkı
}

# Her paritenin DYNAMIC_SETTINGS girdisini, sınıfına uygun eşiklerle BAŞTAN
# dolduruyoruz. Böylece mutasyon sistemi henüz devreye girmeden (ilk 10 işlem
# birikmeden) bile her coin kendi doğasına uygun bir eşikle işlem arar.
for _parite in POPULER_PARITELER:
    _sinif = PARITE_OYNAKLIK_SINIFI.get(_parite, "ORTA")
    _esikler = RSI_SINIF_ESIKLERI[_sinif]
    DYNAMIC_SETTINGS[_parite] = {
        "RSI_LONG_GIRIS": _esikler["long"],
        "RSI_SHORT_GIRIS": _esikler["short"],
        "ATR_STOP_CARPAN": 1.5,
        "AKTIF_SILAH": "RSI",
    }

# --- [YENİ] TANI / DEBUG SEVİYESİ ---
# "TAM"    : her aday sinyalde hangi katmanın (komisyon, yapı, konfluens, hacim,
#            emir defteri, üst trend) elediğini tek tek basar - ilk kurulum ve
#            sorun giderme için iyi, ama işlem sıklaştıkça konsolu doldurur.
# "SESSIZ" : sadece 10 dakikalık özet rapor + gerçek işlem açılış/kapanışları
#            görünür; tek tek eleme mesajları basılmaz.
# "KAPALI" : hiçbir ekstra tanı çıktısı yok, sadece işlem bildirimleri.
# Not: hangi seviyede olursan ol, açık pozisyonların anlık durumu her zaman
# logs/bot_durumu.json dosyasında güncel tutulur (bkz. execution/durum_kaydi.py) -
# terminal ne kadar kayarsa kaysın oradan bakılabilir.
DEBUG_SEVIYESI = "SESSIZ"

# --- [YENİ] ÇOK KATMANLI ONAY SİSTEMİ (KARAR MOTORU) ---
# Deneyimli bir yatırımcının işlem açmadan önce izlediği sırayı taklit eder:
# 1) yapı/ortalama-destek-direnç yakınlığı, 2) birden fazla indikatörün
# çoğunlukla aynı yönde onay vermesi (konfluens), 3) hacim teyidi,
# 4) en son emir defteri (order book) baskısı. Her katman bir öncekini
# geçen sinyali daha da eler - "tek gösterge yeter" mantığından çıkıp
# çok daha seçici ama daha sağlıklı bir işlem kurgusuna geçiliyor.
ONAY_KATMANLARI_AKTIF = True  # False yapılırsa eski (tek indikatör) davranışa dönülür

DESTEK_DIRENC_LOOKBACK = 50          # kaç mumluk pencerede destek/direnç aranacak
DESTEK_DIRENC_YAKINLIK_YUZDE = 0.006  # fiyat, seviyeye bu yüzdeden daha yakınsa "yakın" sayılır
ORTALAMA_YAKINLIK_PERIYODU = 20       # yapı onayında bakılan EMA periyodu

KONFLUENS_INDIKATORLERI = ["RSI", "MACD", "BOLLINGER"]  # sabit üçlü - hepsine değil sadece bunlara bakılır
KONFLUENS_MIN_ONAY_SAYISI = 2          # 3 indikatörden en az kaçı aynı yönde olmalı

HACIM_ONAY_KATSAYISI = 1.3            # güncel mum hacmi, ortalamanın en az bu katı olmalı
HACIM_ORTALAMA_PERIYODU = 20

EMIR_DEFTERI_DERINLIK = 20            # order book'ta bakılacak seviye sayısı
EMIR_DEFTERI_DENGESIZLIK_ESIGI = 1.2  # bid/ask (veya tersi) oranı bu kattan fazla olmalı

# --- [YENİ] ÇIKIŞTA DESTEK/DİRENÇ FARKINDALIĞI ---
# TP2 hedefi, ATR'den daha uzaksa ama araya bilinen bir destek/direnç
# giriyorsa, TP2 o seviyenin gerisinde tutulur (bilinen bir engelin
# ötesini hedeflemek yerine, deneyimli bir yatırımcı gibi ondan önce kâr almak).
CIKISTA_DESTEK_DIRENC_FARKINDALIGI = True

# --- DOSYA YOLLARI ---
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HAFIZA_LOG_DOSYASI = os.path.join(BASE_DIR, "logs", "transaction_history.csv")
MUFETTIS_NOT_DOSYASI = os.path.join(BASE_DIR, "logs", "inspector_notes.json")
BOT_DURUM_DOSYASI = os.path.join(BASE_DIR, "logs", "bot_durumu.json")