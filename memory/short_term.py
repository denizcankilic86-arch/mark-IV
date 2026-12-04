# memory/short_term.py
from collections import defaultdict


class ShortTermMemory:
    """
    Kısa Vadeli Hafıza:
    Botun son açtığı işlemleri anlık olarak RAM üzerinde parite BAZINDA takip eder.
    Bir paritede üst üste gelen zararları koklayarak SADECE O PARİTEDE
    yeni işlem açmayı durdurma kararı alabilir.

    [DÜZELTME NOTU] Eski sürümde tek bir global `recent_trades` listesi vardı.
    Yani BTCUSDT'de üst üste 3 zarar olduğunda, hiçbir ilgisi olmayan
    DOGEUSDT'nin de yeni işlem açması engelleniyordu. Şimdi her parite
    kendi frenini kendi yönetiyor.
    """

    def __init__(self, max_memory_size=20, ust_uste_zarar_limiti=3):
        self.recent_trades = defaultdict(list)  # {parite: [{"sonuc":..,"pnl":..}, ...]}
        self.max_memory_size = max_memory_size
        self.ust_uste_zarar_limiti = ust_uste_zarar_limiti

    def islem_kaydet(self, parite, sonuc, pnl):
        """Yeni biten bir işlemi ilgili paritenin sıcak hafızasına ekler."""
        trade_data = {"sonuc": sonuc, "pnl": pnl}
        gecmis = self.recent_trades[parite]
        gecmis.append(trade_data)

        if len(gecmis) > self.max_memory_size:
            gecmis.pop(0)

    def bot_fren_yapmali_mi(self, parite):
        """Bu paritede üst üste N kez SL alındıysa True döner (sadece bu parite duraklar)."""
        gecmis = self.recent_trades.get(parite, [])
        if len(gecmis) < self.ust_uste_zarar_limiti:
            return False

        son_islemler = gecmis[-self.ust_uste_zarar_limiti:]
        tum_zarar_mi = all(t["sonuc"] == "SL" for t in son_islemler)

        if tum_zarar_mi:
            print(f"[KISA VADELİ HAFIZA] {parite.upper()}: üst üste {self.ust_uste_zarar_limiti} işlem ZARAR! "
                  f"Bu paritede geçici olarak frene basılıyor.")
            return True
        return False