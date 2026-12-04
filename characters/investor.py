# characters/investor.py
import asyncio
from config.settings import DYNAMIC_SETTINGS, UST_ZAMAN_DILIMI_EMA_KISA, UST_ZAMAN_DILIMI_EMA_UZUN, DEBUG_SEVIYESI
from matrix.indicators import TechnicalIndicators

class InvestorAgent:
    """
    ajan a (yatırımcı) - çoklu indikatör ve çoklu evren sürümü:
    sabit kurallara asla inanmaz. müfettişin (ajan b) her parite için
    belirlediği en verimli indikatörü (aktif silahı) kuşanır ve o coine özel
    kırılım parametrelerine göre asenkron sinyal avlar.

    [DÜZELTME NOTU] Eskiden mum sayısı 30'un altındayken tek başına "BEKLE"
    (2'li tuple değil, düz string) döndürülüyordu. Çağıran taraf
    `sinyal, silah_adi = await ...` şeklinde 2 değer beklediği için bu, ilk
    30 mum birikene kadar her denemede ValueError (unpacking hatası) veriyordu.
    Artık her yol tutarlı şekilde ("SINYAL", "SILAH") döndürüyor.

    [YENİ] Çoklu zaman dilimi onayı: sinyal üretildikten sonra, 1 dakikalık
    mum havuzundan çıkarılan bir "üst zaman dilimi eğilimi" ile çelişiyorsa
    (örn. üst trend net aşağıdayken LONG sinyali) işlem iptal edilir. Bu,
    1 dakikalık gürültüye (whipsaw) karşı basit bir filtre.
    """
    def __init__(self):
        self.indicators = TechnicalIndicators()
        self.current_position = None

    async def strateji_kontrol_et(self, parite, mum_verileri, dominans_matrix, aktif_silah):
        """
        [SEÇİCİ AVLANMA MOTORU]
        müfettişten gelen aktif_silah emrine göre ilgili indikatörün
        kırılım haritasına kilitlenir.
        """
        if not mum_verileri or len(mum_verileri) < 30:
            return "BEKLE", "YOK"

        # pariteye özel dinamik mutasyon ayarlarını güvenli havuzdan okuyoruz
        if parite not in DYNAMIC_SETTINGS:
            rsi_long_esigi = 30.0
            rsi_short_esigi = 70.0
        else:
            rsi_long_esigi = DYNAMIC_SETTINGS[parite].get("RSI_LONG_GIRIS", 30.0)
            rsi_short_esigi = DYNAMIC_SETTINGS[parite].get("RSI_SHORT_GIRIS", 70.0)

        anlik_fiyat = float(mum_verileri[-1][4])
        sinyal, silah = "BEKLE", "YOK"

        # RSI
        if aktif_silah == "RSI":
            guncel_rsi = self.indicators.rsi_hesapla(mum_verileri)
            if guncel_rsi <= rsi_long_esigi and dominans_matrix.isleme_izin_var_mi("LONG"):
                sinyal, silah = "LONG", "RSI"
            elif guncel_rsi >= rsi_short_esigi and dominans_matrix.isleme_izin_var_mi("SHORT"):
                sinyal, silah = "SHORT", "RSI"

        # BOLLİNGER BANTLARI
        elif aktif_silah == "BOLLINGER":
            ust_b, orta_b, alt_b = self.indicators.bollinger_bantlari_hesapla(mum_verileri)
            if anlik_fiyat <= alt_b and dominans_matrix.isleme_izin_var_mi("LONG"):
                sinyal, silah = "LONG", "BOLLINGER"
            elif anlik_fiyat >= ust_b and dominans_matrix.isleme_izin_var_mi("SHORT"):
                sinyal, silah = "SHORT", "BOLLINGER"

        # MACD MOMENTUM KESİŞMESİ
        elif aktif_silah == "MACD":
            macd_l, signal_l, hist = self.indicators.macd_hesapla(mum_verileri)
            if hist > 0 and (macd_l > signal_l) and dominans_matrix.isleme_izin_var_mi("LONG"):
                sinyal, silah = "LONG", "MACD"
            elif hist < 0 and (macd_l < signal_l) and dominans_matrix.isleme_izin_var_mi("SHORT"):
                sinyal, silah = "SHORT", "MACD"

        # STOCHASTIC RSI
        elif aktif_silah == "STOCH_RSI":
            k, d = self.indicators.stoch_rsi_hesapla(mum_verileri)
            if k < 20.0 and k > d and dominans_matrix.isleme_izin_var_mi("LONG"):
                sinyal, silah = "LONG", "STOCH_RSI"
            elif k > 80.0 and k < d and dominans_matrix.isleme_izin_var_mi("SHORT"):
                sinyal, silah = "SHORT", "STOCH_RSI"

        if sinyal == "BEKLE":
            return "BEKLE", "YOK"

        # [YENİ] Çoklu zaman dilimi (üst trend) filtresi
        ust_trend = self.indicators.ust_zaman_dilimi_trend_yonu(
            mum_verileri, UST_ZAMAN_DILIMI_EMA_KISA, UST_ZAMAN_DILIMI_EMA_UZUN
        )
        if sinyal == "LONG" and ust_trend == "ASAGI":
            if DEBUG_SEVIYESI == "TAM":
                print(f"[TANI] {parite.upper()}: {silah} LONG sinyali verdi ama ÜST TREND AŞAĞI, iptal edildi")
            return "BEKLE", "YOK"
        if sinyal == "SHORT" and ust_trend == "YUKARI":
            if DEBUG_SEVIYESI == "TAM":
                print(f"[TANI] {parite.upper()}: {silah} SHORT sinyali verdi ama ÜST TREND YUKARI, iptal edildi")
            return "BEKLE", "YOK"

        return sinyal, silah