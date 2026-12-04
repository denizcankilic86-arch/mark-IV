# core/interface_manager.py
from datetime import datetime


def _fiyat_formatla(deger):
    """
    [YENİ] Fiyata göre uygun ondalık basamak sayısını seçer.
    Eskiden her yerde sabit :.2f kullanılıyordu; DOT, DOGE gibi $1 altı/civarı
    coinlerde SL/TP1/giriş fiyatı ekranda hep aynı görünüyordu (yuvarlama
    yüzünden), oysa aslında birbirinden farklıydılar. Artık:
      - fiyat >= 100  -> 2 ondalık
      - fiyat >= 1    -> 3 ondalık
      - fiyat <  1    -> 5 ondalık
    """
    try:
        deger = float(deger)
    except (TypeError, ValueError):
        return str(deger)

    if deger >= 100:
        return f"{deger:.2f}"
    elif deger >= 1:
        return f"{deger:.3f}"
    else:
        return f"{deger:.5f}"


class InterfaceManager:
    """
    Arayüz ve Bildirim Yöneticisi:
    Kralın belirlediği o net, sade, emojisiz ve tamamen bilgi odaklı
    askeri nizam terminal dilini tek elden yönetir.

    [DÜZELTME NOTU] Eskiden pozisyon açılış (POZ_ACILDI) ve kapanış
    (POZ_KAPANDI) mesajlarında HANGİ COİN olduğu hiç yazmıyordu - sadece yön,
    fiyat, bakiye vardı. 10 pariteyi aynı anda takip eden bir botta bu, konsolu
    takip edilemez hale getiriyordu. Artık her mesajda parite adı var.
    """

    def __init__(self):
        pass

    def dashboard_ciz(self, btc_fiyat, tp_sayisi, sl_sayisi, acik_olan_coinler, cpu, ram, ping, durum_saglik):
        """[TEXT 2] 10 dakikada bir gelen, hacimsiz, parite zekalı net rapor."""
        su_an = datetime.now().strftime("%H:%M:%S")

        if acik_olan_coinler:
            parite_satiri = f"parite: {', '.join(acik_olan_coinler).upper()}"
            poz_durumu = f"islemde ({len(acik_olan_coinler)} coinde)"
        else:
            parite_satiri = "parite: "
            poz_durumu = "islemde degil"

        print("\n" + "=" * 60)
        print("performans raporu")
        print(f"rapor saati: {su_an} | durum: {poz_durumu}")
        print(parite_satiri)
        print(f"skor tablosu: {tp_sayisi} tp / {sl_sayisi} sl")
        print(f"borsa pingi: {ping}ms")
        print(f"cpu yuku: %{cpu} | ram kullanimi: %{ram} | donanim sagligi: {durum_saglik}")
        print("=" * 60 + "\n")

    def anlik_islem_bildirimi(self, mesaj_tipi, detaylar):
        """[TEXT 3, TEXT 4, TEXT 5] Anlık işlem bildirim periyodu."""
        su_an = datetime.now().strftime("%H:%M:%S")
        parite = detaylar.get("parite", "?").upper()

        if mesaj_tipi == "POZ_ACILDI":
            print("\n" + "-" * 60)
            print(f"pozisyon acildi | parite: {parite} | saat: {su_an}")
            print(
                f"yon: {detaylar['yon']} | kaldirac: {detaylar['kalidirac']}x | "
                f"giris fiyati: {_fiyat_formatla(detaylar['fiyat'])}$")
            print(f"miktar: {detaylar['miktar']}$ | bakiye: {detaylar['bakiye']:.2f}$")
            print(
                f"sl: {_fiyat_formatla(detaylar['sl'])}$ | tp1: {_fiyat_formatla(detaylar['tp1'])}$ | "
                f"tp2: {_fiyat_formatla(detaylar['tp2'])}$")
            print("-" * 60 + "\n")

        elif mesaj_tipi == "KADEMELI_TP":
            print("\n" + "-" * 60)
            print(f"kademeli kar alindi (tp1) | parite: {parite} | saat: {su_an}")
            print(f"pozisyonun yarisi satildi | guncel bakiye: {detaylar['bakiye']:.2f}$")
            print(f"yeni sl: {_fiyat_formatla(detaylar['sl'])}$  |  pnl: +{detaylar['pnl']:.2f}$")
            print("-" * 60 + "\n")

        elif mesaj_tipi == "POZ_KAPANDI":
            print("\n" + "===============" * 4)
            print(f"anlik islem bildirimi: pozisyon kapandi | parite: {parite} | saat: {su_an}")
            print(
                f"islem sonucu: {detaylar['sonuc']} | pnl: {detaylar['pnl']:.2f} | "
                f"kapanis fiyati: {_fiyat_formatla(detaylar['fiyat'])}$ | guncel bakiye: {detaylar['bakiye']:.2f}$")
            print("===============" * 4 + "\n")

    def olağanüstü_durum_ikazi(self, parite=None):
        """[TEXT 6] Üst üste 3 zarar kriz kalkanı satırları (artık parite bazlı fren ile birlikte kullanılabilir)."""
        hedef = parite.upper() if parite else "BOT"
        print(f"\nUYARI: {hedef} - üst üste 3 işlem zarar oldu, yeni işlem açılmayacak.\n")

    def kritik_hata_mesaji(self, hata_metni):
        """[TEXT 7] Beklenmedik büyük çökme ikaz satırı."""
        print(f"\nUYARI: '{str(hata_metni).upper()}'\n")