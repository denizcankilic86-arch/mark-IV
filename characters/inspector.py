# characters/inspector.py
import json
import os
import time
from config.settings import (
    DYNAMIC_SETTINGS, MUFETTIS_NOT_DOSYASI, MIN_BACKTEST_WIN_RATE,
    SILAH_REJIM_UYUMU, MIN_MUTASYON_ORNEK_SAYISI, MUTASYON_MIN_ARALIK_SANIYE
)


class InspectorAgent:
    """
    ajan b (müfettiş) - çoklu evren matris versiyonu:
    her coini ve her indikatörü bağımsız yargılar. hangi paritede hangi indikatörün
    daha iyi çalıştığını (tp/sl oranını) izler, başarısı düşen indikatörü eler,
    kazanan indikatörün parametrelerini canlı mutasyona uğratır.

    [DÜZELTME NOTU 1] "parite_afet_optimum_silahı_sec" typo'su düzeltildi
    (doğrusu: pariteye_ozel_optimum_silahı_sec).
    [DÜZELTME NOTU 2] karneyi_guncelle() artık OrderManager tarafından
    gerçekten çağrılıyor.

    [YENİ 1] Silah seçimi artık SADECE geçmiş tp/sl oranına değil, o anki
    piyasa rejimine (trend/yatay) hangi indikatörün mantıken daha uygun
    olduğuna da bakıyor (SILAH_REJIM_UYUMU çarpanı). Böylece "geçmişte
    tesadüfen 2 kez tuttu" diye trend piyasasında mean-reversion indikatörü
    seçilmesi gibi mantıksız durumların önüne geçiliyor.

    [YENİ 2] Aşırı uyum (overfitting) koruması: mutasyon artık HER döngüde
    (pratikte her saniye) değil, sadece (a) o coin/indikatör setinde yeterli
    örnek biriktiğinde (MIN_MUTASYON_ORNEK_SAYISI) VE (b) son mutasyondan
    yeterli süre geçtiğinde (MUTASYON_MIN_ARALIK_SANIYE) tetikleniyor.
    Eskiden bu throttling yoktu; başarı oranı hedefin altında kaldığı sürece
    (ki başlangıçta hep öyledir) parametreler her saniye buka buka gidiyordu.
    """

    def __init__(self):
        self.parite_karne_havuzu = {}
        self.son_mutasyon_zamani = {}  # {parite: unix_zaman}

    def karneyi_guncelle(self, parite, kullanilan_indikator, sonuc):
        """Bir pozisyon kapandığında telsizden gelen veriyle indikatörün puanını günceller."""
        if parite not in self.parite_karne_havuzu:
            self.parite_karne_havuzu[parite] = {
                "RSI": {"tp": 1, "sl": 1},
                "BOLLINGER": {"tp": 1, "sl": 1},
                "MACD": {"tp": 1, "sl": 1},
                "STOCH_RSI": {"tp": 1, "sl": 1}
            }

        if kullanilan_indikator in self.parite_karne_havuzu[parite]:
            if sonuc == "TP":
                self.parite_karne_havuzu[parite][kullanilan_indikator]["tp"] += 1
            elif sonuc == "SL":
                self.parite_karne_havuzu[parite][kullanilan_indikator]["sl"] += 1

        self.notlari_dosyaya_yaz()

    def _toplam_ornek_sayisi(self, parite):
        """Bu paritede şu ana kadar toplam kaç TP+SL örneği biriktiğini sayar."""
        if parite not in self.parite_karne_havuzu:
            return 0
        toplam = 0
        for skor in self.parite_karne_havuzu[parite].values():
            # her indikatör 1/1 ile başladığı için başlangıç değerlerini çıkarıyoruz
            toplam += (skor["tp"] - 1) + (skor["sl"] - 1)
        return toplam

    def pariteye_ozel_optimum_silahı_sec(self, parite, piyasa_tipi="YATAY"):
        """
        Yatırımcıya (ajan a) o coinde şu an en yüksek "uyumlu başarıya" sahip
        indikatörü fırlatır. Skor = geçmiş başarı oranı * rejim uyum çarpanı.
        """
        if parite not in self.parite_karne_havuzu:
            return "RSI"

        rejim = "trend" if "TREND" in piyasa_tipi.upper() or piyasa_tipi.upper() in (
            "AYI_ALTLAR_EZİLİYOR", "ALCOIN_BOĞASI") else "yatay"

        en_iyi_silah = "RSI"
        en_yuksek_skor = -1.0

        for indikator, skor in self.parite_karne_havuzu[parite].items():
            basari_orani = skor["tp"] / (skor["tp"] + skor["sl"])
            rejim_carpani = SILAH_REJIM_UYUMU.get(indikator, {}).get(rejim, 1.0)
            uyumlu_skor = basari_orani * rejim_carpani
            if uyumlu_skor > en_yuksek_skor:
                en_yuksek_skor = uyumlu_skor
                en_iyi_silah = indikator

        return en_iyi_silah

    def performansi_yargila_ve_mutasyon_tetikle(self, parite, guncel_basari_orani, piyasa_tipi, adx_degeri):
        """
        [MATRİS MUTASYONU]
        Coine ve o anki trend gücüne (adx) bakarak rsi ve stop çarpanlarını büker.
        Artık throttled: minimum örnek sayısı ve minimum zaman aralığı şartı var.
        """
        if guncel_basari_orani >= MIN_BACKTEST_WIN_RATE:
            return

        # [YENİ] Yeterli örnek yoksa mutasyona hiç girme (aşırı uyum koruması)
        if self._toplam_ornek_sayisi(parite) < MIN_MUTASYON_ORNEK_SAYISI:
            return

        # [YENİ] Son mutasyondan bu yana yeterli süre geçmediyse bekle
        simdi = time.time()
        son_zaman = self.son_mutasyon_zamani.get(parite, 0)
        if simdi - son_zaman < MUTASYON_MIN_ARALIK_SANIYE:
            return
        self.son_mutasyon_zamani[parite] = simdi

        if parite not in DYNAMIC_SETTINGS:
            DYNAMIC_SETTINGS[parite] = {
                "RSI_LONG_GIRIS": 30.0,
                "RSI_SHORT_GIRIS": 70.0,
                "ATR_STOP_CARPAN": 1.5,
                "AKTIF_SILAH": "RSI"
            }

        DYNAMIC_SETTINGS[parite]["AKTIF_SILAH"] = self.pariteye_ozel_optimum_silahı_sec(parite, piyasa_tipi)

        if adx_degeri > 25.0:  # güçlü trend piyasası
            if DYNAMIC_SETTINGS[parite]["RSI_LONG_GIRIS"] > 20.0:
                DYNAMIC_SETTINGS[parite]["RSI_LONG_GIRIS"] -= 0.5
            if DYNAMIC_SETTINGS[parite]["ATR_STOP_CARPAN"] < 3.0:
                DYNAMIC_SETTINGS[parite]["ATR_STOP_CARPAN"] += 0.1

        elif adx_degeri <= 20.0:  # yatay testere piyasası
            if DYNAMIC_SETTINGS[parite]["RSI_LONG_GIRIS"] < 35.0:
                DYNAMIC_SETTINGS[parite]["RSI_LONG_GIRIS"] += 0.5
            if DYNAMIC_SETTINGS[parite]["ATR_STOP_CARPAN"] > 1.2:
                DYNAMIC_SETTINGS[parite]["ATR_STOP_CARPAN"] -= 0.05

        self.notlari_dosyaya_yaz()

    def notlari_dosyaya_yaz(self):
        try:
            os.makedirs(os.path.dirname(MUFETTIS_NOT_DOSYASI), exist_ok=True)
            with open(MUFETTIS_NOT_DOSYASI, "w", encoding="utf-8") as f:
                json.dump(self.parite_karne_havuzu, f, indent=4, ensure_ascii=False)
        except Exception:
            pass