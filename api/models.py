from django.db import models


# 1. HAT VE TARİFE BİLGİLERİ (tarifeler.xlsx ve hatbilgisi.csv için)
class Hat(models.Model):
    hat_no = models.CharField(max_length=50, unique=True, verbose_name="Hat Numarası")
    aciklama = models.CharField(max_length=255, blank=True, null=True, verbose_name="Hat Açıklaması")

    def __str__(self):
        return self.hat_no


# 2. DURAK BİLGİLERİ (hatdurak.csv ve guzergah.csv'den beslenecek)
class Durak(models.Model):
    durak_no = models.CharField(max_length=50, unique=True, verbose_name="Durak Numarası")
    durak_adi = models.CharField(max_length=255, blank=True, null=True, verbose_name="Durak Adı")
    enlem = models.FloatField(blank=True, null=True)
    boylam = models.FloatField(blank=True, null=True)

    def __str__(self):
        return f"{self.durak_no} - {self.durak_adi}"


# 3. PROPHET İÇİN TALEP VERİSİ (elkartbinis2021.csv)
# Bu tablo makine öğrenmesi modelimizi eğitecek ana veriyi tutar.
class TalepVerisi(models.Model):
    tarih_saat = models.DateTimeField(verbose_name="İşlem Tarihi")
    hat = models.ForeignKey(Hat, on_delete=models.CASCADE, related_name="binisler", to_field='hat_no')
    # DEĞİŞİKLİK BURADA: Durak artık zorunlu değil
    durak = models.ForeignKey(Durak, on_delete=models.CASCADE, related_name="binisler", to_field='durak_no', null=True, blank=True)
    yolcu_sayisi = models.IntegerField(default=1, verbose_name="Yolcu Sayısı")

    class Meta:
        verbose_name_plural = "Elkart Biniş Verileri"
        indexes = [
            models.Index(fields=['tarih_saat', 'hat']),
        ]

    def __str__(self):
        return f"{self.hat} - {self.tarih_saat}"

# 4. DURAK VARIŞ/SEFER SÜRESİ (otobusdurakvaris01.csv)
# Rota planlayıcı ve gecikme tahmini için kullanılacak.
class DurakVaris(models.Model):
    hat = models.ForeignKey(Hat, on_delete=models.CASCADE, related_name="varislar", to_field='hat_no')
    kalkis_durak = models.ForeignKey(Durak, on_delete=models.CASCADE, related_name="kalkislar", to_field='durak_no')
    varis_durak = models.ForeignKey(Durak, on_delete=models.CASCADE, related_name="varislar", to_field='durak_no')
    sefer_tarihi = models.DateTimeField()
    gecen_sure_saniye = models.IntegerField(help_text="İki durak arası geçen süre (saniye)")

    class Meta:
        verbose_name_plural = "Durak Varış Analizleri"

    def __str__(self):
        return f"{self.hat} : {self.kalkis_durak} -> {self.varis_durak}"