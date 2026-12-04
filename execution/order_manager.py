# execution/order_manager.py
from config.settings import (
    POPULER_PARITELER, SANAL_BASLANGIC_BAKIYESI, KALDIRAC, DEBUG_SEVIYESI,
    ONAY_KATMANLARI_AKTIF, DESTEK_DIRENC_LOOKBACK
)
from execution.exit_manager import ExitManager
from execution import risk_manager as risk
from execution import durum_kaydi


class OrderManager:
    """
    Emir ve Takip Motoru (Ajan Order): 10 coinin aktif pozisyon durumunu,
    kâr/zarar kapatma kontrollerini ve bakiye güncellemelerini yönetir.
    Risk hesapları risk_manager.py'de, sinyal onayı karar_motoru.py'de,
    kalıcı durum anlık görüntüsü durum_kaydi.py'de - bu dosya sadece akışı yönetir.
    """

    def __init__(self, entry_manager, short_memory, long_memory, interface, inspector, karar_motoru):
        self.entry_manager = entry_manager
        self.short_memory = short_memory
        self.long_memory = long_memory
        self.interface = interface
        self.inspector = inspector
        self.karar_motoru = karar_motoru

        self.exit_managers = {p: ExitManager() for p in POPULER_PARITELER}

        self.sanal_bakiye = SANAL_BASLANGIC_BAKIYESI
        self.kaldirac = KALDIRAC

        self.aktif_pozisyonlar = {p: None for p in POPULER_PARITELER}
        self.poz_sl_seviyeleri = {p: 0.0 for p in POPULER_PARITELER}
        self.poz_tp2_seviyeleri = {p: 0.0 for p in POPULER_PARITELER}
        self.kullanilan_silahlar = {p: "RSI" for p in POPULER_PARITELER}
        self.son_tp_durumlari = {p: 0 for p in POPULER_PARITELER}
        self.poz_notional = {p: 0.0 for p in POPULER_PARITELER}
        self.poz_kalan_notional = {p: 0.0 for p in POPULER_PARITELER}

        self.topham_tp_sayisi = 0
        self.toplam_sl_sayisi = 0
        self.toplam_odenen_komisyon = 0.0

    def guncel_skor_yukle(self):
        pass

    def _tani_yaz(self, mesaj):
        """DEBUG_SEVIYESI 'TAM' değilse eleme/onay gerekçesi mesajları basılmaz."""
        if DEBUG_SEVIYESI == "TAM":
            print(mesaj)

    def _komisyon_uygula(self, notional):
        komisyon = risk.komisyon_hesapla(notional)
        self.sanal_bakiye -= komisyon
        self.toplam_odenen_komisyon += komisyon
        return komisyon

    def _gercek_pnl_hesapla(self, yon, giris_fiyati, cikis_fiyati, notional):
        """Kaldıraçlı gerçek fiyat farkına göre kâr/zarar (USD); komisyon ayrı düşülür."""
        if giris_fiyati <= 0:
            return 0.0
        yuzde_degisim = (cikis_fiyati - giris_fiyati) / giris_fiyati
        if yon == "SHORT":
            yuzde_degisim = -yuzde_degisim
        return notional * yuzde_degisim

    # --- TAKİP / KAPATMA ---

    def pozisyonlari_canli_takip_et(self, parite, fiyat, piyasa_tipi, mumlar, investor):
        """Açık pozisyonların kâr/zarar ve esnek seviye durumlarını anlık yönetir."""
        if not self.aktif_pozisyonlar[parite]:
            return

        exit_manager = self.exit_managers[parite]
        guncel_atr = investor.indicators.atr_hesapla(mumlar) if len(mumlar) >= 14 else 15.0
        exit_manager.piyasaya_göre_seviyeleri_esnet(fiyat, guncel_atr, piyasa_tipi)
        self.poz_sl_seviyeleri[parite] = exit_manager.sl
        self.poz_tp2_seviyeleri[parite] = exit_manager.tp2

        if exit_manager.kademeli_tp_durumu == 1 and self.son_tp_durumlari[parite] == 0:
            self.son_tp_durumlari[parite] = 1
            yon = self.aktif_pozisyonlar[parite]
            yarim_notional = self.poz_notional[parite] / 2.0

            efektif_cikis = risk.slippage_uygula(yon, fiyat, "CIKIS")
            anlik_pnl = self._gercek_pnl_hesapla(yon, exit_manager.giris_fiyati, efektif_cikis, yarim_notional)
            self.sanal_bakiye += anlik_pnl
            self._komisyon_uygula(yarim_notional)

            self.poz_kalan_notional[parite] = yarim_notional
            self.interface.anlik_islem_bildirimi("KADEMELI_TP", {
                "parite": parite, "bakiye": self.sanal_bakiye,
                "sl": self.poz_sl_seviyeleri[parite], "pnl": anlik_pnl
            })
            durum_kaydi.durumu_kaydet(self)

        yon = self.aktif_pozisyonlar[parite]
        if yon == "LONG":
            if fiyat <= self.poz_sl_seviyeleri[parite]:
                self.pozisyonu_kapat(parite, "SL", fiyat)
            elif fiyat >= self.poz_tp2_seviyeleri[parite]:
                self.pozisyonu_kapat(parite, "TP", fiyat)
        elif yon == "SHORT":
            if fiyat >= self.poz_sl_seviyeleri[parite]:
                self.pozisyonu_kapat(parite, "SL", fiyat)
            elif fiyat <= self.poz_tp2_seviyeleri[parite]:
                self.pozisyonu_kapat(parite, "TP", fiyat)

    def pozisyonu_kapat(self, parite, sonuc, fiyat):
        """İşlemi bitirir, gerçek fiyat farkı + komisyon/slippage'a göre bakiyeyi günceller."""
        exit_manager = self.exit_managers[parite]
        yon = self.aktif_pozisyonlar[parite]
        kalan_notional = self.poz_kalan_notional[parite] if self.poz_kalan_notional[parite] > 0 else self.poz_notional[parite]

        efektif_cikis = risk.slippage_uygula(yon, fiyat, "CIKIS")
        pnl = self._gercek_pnl_hesapla(yon, exit_manager.giris_fiyati, efektif_cikis, kalan_notional)
        self.sanal_bakiye += pnl
        self._komisyon_uygula(kalan_notional)

        if sonuc == "TP":
            self.topham_tp_sayisi += 1
        else:
            self.toplam_sl_sayisi += 1

        self.short_memory.islem_kaydet(parite, sonuc, pnl)
        self.long_memory.kalici_islem_yaz({
            "parite": parite, "sonuc": sonuc, "pnl": pnl,
            "yon": yon, "fiyat": efektif_cikis, "silah": self.kullanilan_silahlar[parite]
        })
        self.inspector.karneyi_guncelle(parite, self.kullanilan_silahlar[parite], sonuc)

        self.interface.anlik_islem_bildirimi("POZ_KAPANDI",
                                              {"parite": parite, "sonuc": sonuc, "pnl": pnl, "fiyat": efektif_cikis,
                                               "bakiye": self.sanal_bakiye})

        self.aktif_pozisyonlar[parite] = None
        self.poz_notional[parite] = 0.0
        self.poz_kalan_notional[parite] = 0.0
        durum_kaydi.durumu_kaydet(self)

    # --- YENİ İŞLEM ARAMA ---

    async def yeni_sinyal_ara_ve_gir(self, parite, fiyat, canli_mum_verisi, dominans_matrix, aktif_silah, investor):
        """Pozisyon yoksa kurallara göre yeni bir işlem kurgular."""
        if self.aktif_pozisyonlar[parite] or self.short_memory.bot_fren_yapmali_mi(parite):
            return

        sinyal, silah_adi = await investor.strateji_kontrol_et(parite, canli_mum_verisi, dominans_matrix, aktif_silah)
        if sinyal not in ["LONG", "SHORT"]:
            return

        self._tani_yaz(f"[TANI] {parite.upper()}: {silah_adi} sinyali üretti -> {sinyal} (filtreler kontrol ediliyor)")

        if ONAY_KATMANLARI_AKTIF:
            onay_gecti, katman, sebep = await self.karar_motoru.nihai_onay(parite, sinyal, canli_mum_verisi)
            if not onay_gecti:
                self._tani_yaz(f"[TANI] {parite.upper()}: {katman} KATMANI ELEDİ ({sebep})")
                return
            self._tani_yaz(f"[TANI] {parite.upper()}: tüm onay katmanları geçti ({sebep})")

        guncel_atr = investor.indicators.atr_hesapla(canli_mum_verisi) if len(canli_mum_verisi) >= 14 else 15.0
        exit_manager = self.exit_managers[parite]

        if not risk.komisyon_karsilaniyor_mu(exit_manager, fiyat, guncel_atr):
            self._tani_yaz(f"[TANI] {parite.upper()}: KOMİSYON FİLTRESİ ELEDİ (hedef mesafe komisyonu karşılamıyor)")
            return

        butce = risk.dinamik_butce_hesapla(self.sanal_bakiye)
        notional = butce * self.kaldirac

        if risk.maruziyet_limiti_asiliyor_mu(self.sanal_bakiye, self.aktif_pozisyonlar, self.poz_notional,
                                              self.poz_kalan_notional, parite, sinyal, notional):
            self._tani_yaz(f"[TANI] {parite.upper()}: MARUZİYET LİMİTİ ELEDİ (aynı yönde pozisyon toplamı sınırı aşıyor)")
            return

        destek, direnc = investor.indicators.destek_direnc_bul(canli_mum_verisi, DESTEK_DIRENC_LOOKBACK)
        efektif_giris_fiyat = risk.slippage_uygula(sinyal, fiyat, "GIRIS")
        onay = await self.entry_manager.islem_kurgula_ve_giriş(exit_manager, sinyal, efektif_giris_fiyat,
                                                                 guncel_atr, self.kaldirac, destek, direnc)
        if onay:
            self._komisyon_uygula(notional)

            self.aktif_pozisyonlar[parite] = exit_manager.aktif_pozisyon
            self.poz_sl_seviyeleri[parite] = exit_manager.sl
            self.poz_tp2_seviyeleri[parite] = exit_manager.tp2
            self.kullanilan_silahlar[parite] = aktif_silah
            self.son_tp_durumlari[parite] = 0
            self.poz_notional[parite] = notional
            self.poz_kalan_notional[parite] = notional

            self.interface.anlik_islem_bildirimi("POZ_ACILDI", {
                "parite": parite, "yon": sinyal, "kalidirac": self.kaldirac, "fiyat": efektif_giris_fiyat,
                "miktar": butce, "bakiye": self.sanal_bakiye,
                "sl": self.poz_sl_seviyeleri[parite], "tp1": exit_manager.tp1,
                "tp2": self.poz_tp2_seviyeleri[parite]
            })
            durum_kaydi.durumu_kaydet(self)