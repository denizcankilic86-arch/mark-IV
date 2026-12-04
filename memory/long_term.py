# memory/long_term.py
import pandas as pd
import os
from config.settings import HAFIZA_LOG_DOSYASI


class LongTermMemory:
    """
    Uzun Vadeli Hafıza & Seçici Unutma:
    Geçmiş tüm işlemleri transaction_history.csv dosyasına kaydeder.
    Başarı oranını hesaplarken eski verileri yavaşça UNUTUR, son verilere ağırlık verir.

    [DÜZELTME NOTU] Eski sürümde dinamik_basari_orani_hesapla() ana döngüde
    HER SANİYE çağrılıyor ve her seferinde tüm CSV dosyasını diskten okuyup
    pandas ile parse ediyordu. İşlem geçmişi büyüdükçe bu, hem CPU'yu hem de
    disk I/O'yu gereksiz yere yorar. Artık sonuç cache'leniyor ve sadece yeni
    bir işlem kapandığında yeniden hesaplanıyor.
    """

    def __init__(self):
        self._cache_basari_orani = None

    def kalici_islem_yaz(self, islem_detaylari):
        """İşlemi CSV dosyasına kalıcı olarak işler ve başarı oranı cache'ini tazeler."""
        try:
            os.makedirs(os.path.dirname(HAFIZA_LOG_DOSYASI), exist_ok=True)
            df = pd.DataFrame([islem_detaylari])

            header_gerekli = not os.path.exists(HAFIZA_LOG_DOSYASI)
            df.to_csv(HAFIZA_LOG_DOSYASI, mode='a', index=False, header=header_gerekli, encoding='utf-8')
            print("[UZUN VADELİ HAFIZA] İşlem detayları kalıcı veri tabanına yazıldı.")
        except Exception as hata:
            print(f"UYARI: CSV dosyasına yazılamadı: {hata}")
        finally:
            # Yeni işlem geldiği için cache geçersiz; bir sonraki okumada yeniden hesaplanacak
            self._cache_basari_orani = self._hesapla()

    def dinamik_basari_orani_hesapla(self):
        """Cache'lenmiş başarı oranını döner; hiç hesaplanmadıysa bir kez hesaplar."""
        if self._cache_basari_orani is None:
            self._cache_basari_orani = self._hesapla()
        return self._cache_basari_orani

    def _hesapla(self):
        """
        [SEÇİCİ UNUTMA AKTİF]
        Son 10 işlemin başarısına %70, daha eski işlemlerin başarısına %30 ağırlık verir.
        """
        if not os.path.exists(HAFIZA_LOG_DOSYASI):
            return 100.0

        try:
            df = pd.read_csv(HAFIZA_LOG_DOSYASI)
            if df.empty or len(df) < 5:
                return 50.0

            df['skor'] = df['sonuc'].apply(lambda x: 1.0 if x == "TP" else 0.0)

            son_islemler = df.tail(10)
            eski_islemler = df.iloc[:-10]

            son_basari = son_islemler['skor'].mean() * 100

            if not eski_islemler.empty:
                eski_basari = eski_islemler['skor'].mean() * 100
                agirlikli_oran = (son_basari * 0.70) + (eski_basari * 0.30)
            else:
                agirlikli_oran = son_basari

            return round(agirlikli_oran, 2)

        except Exception as hata:
            print(f"UYARI: Başarı oranı hesaplanamadı: {hata}")
            return 50.0