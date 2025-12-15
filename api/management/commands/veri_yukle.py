import os
import pandas as pd
from django.core.management.base import BaseCommand
from django.conf import settings
from django.utils import timezone
from api.models import Hat, Durak, TalepVerisi, DurakVaris
import sys


class Command(BaseCommand):
    help = 'Tüm CSV verilerini LIMITSIZ ve PARCALI olarak veritabanına yükler (Sure Hesaplamali)'

    def handle(self, *args, **kwargs):
        base_dir = settings.BASE_DIR.parent
        data_path = os.path.join(base_dir, 'veri_seti')

        self.stdout.write(self.style.WARNING("--- ⚠️  ESKİ VERİLER TEMİZLENİYOR ---"))
        # Temizlik
        TalepVerisi.objects.all().delete()
        DurakVaris.objects.all().delete()
        self.stdout.write(self.style.SUCCESS("--- ✅ TEMİZLİK TAMAMLANDI. YÜKLEME BAŞLIYOR ---"))

        if not os.path.exists(data_path):
            self.stdout.write(self.style.ERROR(f"Klasör bulunamadı: {data_path}"))
            return

        for dosya in os.listdir(data_path):
            dosya_yolu = os.path.join(data_path, dosya)

            if "elkartbinis" in dosya.lower() and dosya.endswith(".csv"):
                self.yukle_elkart_chunk(dosya_yolu)

            elif "otobusdurakvaris" in dosya.lower() and dosya.endswith(".csv"):
                self.yukle_varis_chunk(dosya_yolu)

    def yukle_elkart_chunk(self, dosya_yolu):
        print(f"\n📂 ELKART YÜKLENİYOR: {os.path.basename(dosya_yolu)}")

        hat_cache = {h.hat_no: h for h in Hat.objects.all()}
        CHUNK_SIZE = 50000
        toplam_yuklenen = 0

        try:
            reader = pd.read_csv(dosya_yolu, sep=';', chunksize=CHUNK_SIZE, low_memory=False)
        except:
            reader = pd.read_csv(dosya_yolu, sep=';', chunksize=CHUNK_SIZE, low_memory=False, encoding='latin-1')

        for i, df in enumerate(reader):
            df.columns = df.columns.str.strip().str.lower().str.replace('i̇', 'i').str.replace('ş', 's')
            kayitlar = []

            col_hat = 'hat_no'
            col_tarih = 'tarih'  # Format: YYYY-MM-DD
            col_saat = 'saat'  # Format: 6, 13 vb.
            col_yolcu = next((c for c in df.columns if 'binis' in c or 'sayi' in c), None)

            if not (col_hat in df.columns and col_tarih in df.columns):
                continue

            for _, row in df.iterrows():
                try:
                    hat_obj = hat_cache.get(str(row[col_hat]))
                    if hat_obj:
                        tarih_str = str(row[col_tarih])
                        saat_str = str(row[col_saat]) if col_saat in row else "00:00:00"

                        # Saat düzeltme (6 -> 06:00:00)
                        if len(saat_str) < 3:
                            saat_str = f"{int(saat_str):02d}:00:00"
                        elif len(saat_str) < 6:
                            saat_str += ":00"

                        full_date_str = f"{tarih_str} {saat_str}"

                        # dayfirst=False yaptık (Çünkü format YYYY-MM-DD)
                        tarih_dt = pd.to_datetime(full_date_str, dayfirst=False, errors='coerce')

                        if pd.isna(tarih_dt): continue

                        tarih_aware = timezone.make_aware(tarih_dt) if tarih_dt.tzinfo is None else tarih_dt

                        kayitlar.append(TalepVerisi(
                            tarih_saat=tarih_aware,
                            hat=hat_obj,
                            durak=None,
                            yolcu_sayisi=int(row[col_yolcu]) if col_yolcu else 1
                        ))
                except:
                    continue

            if kayitlar:
                TalepVerisi.objects.bulk_create(kayitlar, batch_size=5000)
                toplam_yuklenen += len(kayitlar)
                sys.stdout.write(f"\r⏳ Elkart: {toplam_yuklenen} satır yüklendi...")
                sys.stdout.flush()

        print(f"\n✅ {os.path.basename(dosya_yolu)} bitti.")

    def yukle_varis_chunk(self, dosya_yolu):
        print(f"\n📂 VARIŞ SÜRELERİ HESAPLANIYOR: {os.path.basename(dosya_yolu)}")

        hat_cache = {h.hat_no: h for h in Hat.objects.all()}
        durak_cache = {d.durak_no: d for d in Durak.objects.all()}

        CHUNK_SIZE = 50000
        toplam_yuklenen = 0

        reader = pd.read_csv(dosya_yolu, sep=';', chunksize=CHUNK_SIZE, low_memory=False)

        for i, df in enumerate(reader):
            df.columns = df.columns.str.strip().str.lower()
            kayitlar = []

            # Kolonları bul
            col_hat = next((c for c in df.columns if 'ana_hat' in c), None)  # ana_hat_no
            col_kalkis = 'baslangic_durak_no'  # CSV'deki tam adı
            col_varis = 'bitis_durak_no'  # CSV'deki tam adı
            col_cikis_zaman = 'cikis_zaman'  # CSV'deki tam adı
            col_varis_zaman = 'varis_zaman'  # CSV'deki tam adı

            for _, row in df.iterrows():
                try:
                    h_obj = hat_cache.get(str(row[col_hat]))
                    k_obj = durak_cache.get(str(row[col_kalkis]))
                    v_obj = durak_cache.get(str(row[col_varis]))

                    if h_obj and k_obj and v_obj:
                        # Zamanları Parse Et
                        t1 = pd.to_datetime(row[col_cikis_zaman], dayfirst=False, errors='coerce')
                        t2 = pd.to_datetime(row[col_varis_zaman], dayfirst=False, errors='coerce')

                        if pd.notna(t1) and pd.notna(t2):
                            # SÜRE HESAPLA (Saniye cinsinden fark)
                            fark_saniye = int((t2 - t1).total_seconds())

                            # Mantıksız verileri ele (örn: eksi süre veya 2 saatten uzun durak arası)
                            if 0 < fark_saniye < 7200:
                                t1_aware = timezone.make_aware(t1) if t1.tzinfo is None else t1

                                kayitlar.append(DurakVaris(
                                    hat=h_obj,
                                    kalkis_durak=k_obj,
                                    varis_durak=v_obj,
                                    sefer_tarihi=t1_aware,
                                    gecen_sure_saniye=fark_saniye  # <-- Hesaplanan Süre
                                ))
                except:
                    continue

            if kayitlar:
                DurakVaris.objects.bulk_create(kayitlar, batch_size=5000)
                toplam_yuklenen += len(kayitlar)
                sys.stdout.write(f"\r⏳ Varış: {toplam_yuklenen} satır ve süreleri hesaplandı...")
                sys.stdout.flush()

        print(f"\n✅ {os.path.basename(dosya_yolu)} bitti.")