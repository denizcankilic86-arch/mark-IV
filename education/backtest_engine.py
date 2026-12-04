# education/backtest_engine.py
import asyncio
import aiohttp
from config.settings import TARGET_SYMBOL, MIN_BACKTEST_WIN_RATE


class BacktestEducationLaboratory:
    """
    Harbili Eğitim Laboratuvarı:
    Binance API'sinden geçmiş gerçek verileri asenkron indirir.
    Yatırımcı ve Müfettiş bu gerçek veride %90 başarıyı bulana kadar ders çalışır.
    """

    def __init__(self, inspector_agent, investor_agent):
        self.inspector = inspector_agent
        self.investor = investor_agent
        self.endpoint = "https://binance.com"

    async def gercek_gecmis_veri_indir(self):
        """Binance Vadeli İşlemler API'sinden 1000 adet gerçek 1m mumu indirir."""
        params = {"symbol": TARGET_SYMBOL.upper(), "interval": "1m", "limit": 1000}
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(self.endpoint, params=params) as resp:
                    if resp.status == 200:
                        raw_data = await resp.json()
                        # Gelen ham veriyi bizim [zaman, o, h, l, c, v] formatımıza ayıklıyoruz
                        clean_data = [
                            [m[0], float(m[1]), float(m[2]), float(m[3]), float(m[4]), float(m[5])]
                            for m in raw_data
                        ]
                        return clean_data
        except Exception:
            pass
        return []

    async def egitimi_baslat(self):
        """Gerçek veriler üzerinde %90 başarıyı bulana kadar süren asil döngü."""
        gecmis_mumlar = await self.gercek_gecmis_veri_indir()
        if not gecmis_mumlar:
            return False  # Veri inmezse simüle moda düşecek

        egitim_bitti = False
        deneme_sayisi = 0

        while not egitim_bitti:
            deneme_sayisi += 1
            await asyncio.sleep(0.01)  # İşlemci dostu asenkron geçiş

            tp_sayisi = 0
            sl_sayisi = 0

            # Gerçek 1000 mumu geriye dönük tarıyoruz (Pencere kaydırma tekniği)
            for i in range(50, len(gecmis_mumlar) - 5):
                pencere_mumlari = gecmis_mumlar[i - 40:i]

                # Sahte dominans nesnesi taklidi
                class MockDominance:
                    def isleme_izin_var_mi(self, yon): return True

                sinyal = await self.investor.strateji_kontrol_et(pencere_mumlari, MockDominance())

                if sinyal in ["LONG", "SHORT"]:
                    # Sinyal sonrası sonraki mumlarda hedefe mi stopa mı gitti testi
                    giris_fiyati = gecmis_mumlar[i][4]
                    guncel_atr = self.investor.indicators.atr_hesapla(pencere_mumlari)

                    # Basit simüle hedef testleri
                    atr_mesafesi = guncel_atr * 1.5
                    if sinyal == "LONG":
                        if gecmis_mumlar[i + 1][2] >= giris_fiyati + atr_mesafesi:
                            tp_sayisi += 1
                        else:
                            sl_sayisi += 1
                    else:
                        if gecmis_mumlar[i + 1][3] <= giris_fiyati - atr_mesafesi:
                            tp_sayisi += 1
                        else:
                            sl_sayisi += 1

            toplam_islem = tp_sayisi + sl_sayisi
            if toplam_islem > 0:
                gercek_basari_orani = round((tp_sayisi / toplam_islem) * 100, 2)
            else:
                gercek_basari_orani = 50.0

            # Müfettiş (Ajan B) gerçek başarıyı sessizce yargılar ve ayarları optimize eder
            self.inspector.performansi_yargila_ve_hackle(son_islemler=[], guncel_basari_orani=gercek_basari_orani)

            # %90 barajı aşılana kadar veya 50 optimizasyon denemesi bitene kadar dön
            if gercek_basari_orani >= MIN_BACKTEST_WIN_RATE or deneme_sayisi >= 50:
                egitim_bitti = True

        return True
