# execution/durum_kaydi.py
"""
[YENİ] Kalıcı durum anlık görüntüsü.

Terminal çıktısı ne kadar kayarsa kaysın, "şu an hangi coinlerde açık
pozisyon var, hangi seviyelerde" sorusunun cevabı her zaman bu dosyada
güncel tutulur: logs/bot_durumu.json. Pozisyon açıldığında, kademeli TP1
alındığında ve pozisyon kapandığında güncellenir.

Bu dosya sadece BİLGİ amaçlıdır - bot yeniden başladığında buradan pozisyon
"geri yüklenmiyor" (state hâlâ sadece bellekte); amaç görünürlük, kalıcılık değil.
"""
import json
import os
import time
from config.settings import BOT_DURUM_DOSYASI, POPULER_PARITELER


def durumu_kaydet(order_manager):
    """order_manager'ın güncel halini logs/bot_durumu.json'a yazar."""
    acik_pozisyonlar = {}
    for parite in POPULER_PARITELER:
        if order_manager.aktif_pozisyonlar[parite]:
            exit_manager = order_manager.exit_managers[parite]
            acik_pozisyonlar[parite] = {
                "yon": order_manager.aktif_pozisyonlar[parite],
                "giris_fiyati": round(exit_manager.giris_fiyati, 6),
                "sl": round(exit_manager.sl, 6),
                "tp1": round(exit_manager.tp1, 6),
                "tp2": round(exit_manager.tp2, 6),
                "kademeli_tp_durumu": exit_manager.kademeli_tp_durumu,
                "notional": round(order_manager.poz_kalan_notional[parite], 2),
            }

    veri = {
        "guncelleme_zamani": time.strftime("%Y-%m-%d %H:%M:%S"),
        "sanal_bakiye": round(order_manager.sanal_bakiye, 2),
        "toplam_tp": order_manager.topham_tp_sayisi,
        "toplam_sl": order_manager.toplam_sl_sayisi,
        "toplam_odenen_komisyon": round(order_manager.toplam_odenen_komisyon, 4),
        "acik_pozisyonlar": acik_pozisyonlar,
    }

    try:
        os.makedirs(os.path.dirname(BOT_DURUM_DOSYASI), exist_ok=True)
        with open(BOT_DURUM_DOSYASI, "w", encoding="utf-8") as f:
            json.dump(veri, f, indent=2, ensure_ascii=False)
    except Exception:
        pass  # durum dosyası sadece bilgi amaçlı, yazılamazsa bot durmasın