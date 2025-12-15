import pandas as pd
from prophet import Prophet
from .models import TalepVerisi, Hat


def talep_tahmini_yap(hat_no, gun_sayisi=7):
    """
    Belirli bir hat için Prophet ile gelecek talep tahminini yapar.
    """
    print(f"{hat_no} nolu hat için tahmin modeli çalıştırılıyor...")

    # 1. Veriyi Veritabanından Çek
    # Sadece ilgili hata ait verileri alıyoruz
    queryset = TalepVerisi.objects.filter(hat__hat_no=hat_no).values('tarih_saat', 'yolcu_sayisi')

    if not queryset:
        return {"error": "Bu hat için yeterli veri yok."}

    # 2. Pandas DataFrame'e Çevir
    df = pd.DataFrame(list(queryset))

    # Prophet formatına uygunluk: 'ds' (zaman) ve 'y' (değer) sütunları şarttır
    df['ds'] = df['tarih_saat'].dt.tz_localize(None)  # Zaman dilimi bilgisini kaldır (Prophet için)
    df = df.rename(columns={'yolcu_sayisi': 'y'})

    # Veriyi saatlik/günlük bazda grupla (Gürültüyü azaltmak için)
    # Burada veriyi saatlik toplamlara indirgiyoruz
    df = df.set_index('ds').resample('H').sum().reset_index()

    # 3. Modeli Eğit
    m = Prophet()
    m.fit(df)

    # 4. Gelecek Tarihler Oluştur (Örn: Önümüzdeki 7 gün, saatlik)
    future = m.make_future_dataframe(periods=gun_sayisi * 24, freq='H')

    # 5. Tahmin Yap
    forecast = m.predict(future)

    # 6. Sonucu Temizle ve JSON'a Çevir
    # Bize lazım olanlar: zaman (ds), tahmin (yhat), alt sınır (yhat_lower), üst sınır (yhat_upper)
    sonuc_df = forecast[['ds', 'yhat', 'yhat_lower', 'yhat_upper']].tail(gun_sayisi * 24)  # Sadece geleceği al

    # Negatif tahminleri 0 yap (Yolcu sayısı eksi olamaz)
    sonuc_df['yhat'] = sonuc_df['yhat'].apply(lambda x: max(0, x))

    # React için liste formatına çevir
    sonuc_json = []
    for _, row in sonuc_df.iterrows():
        sonuc_json.append({
            "tarih": row['ds'].strftime('%Y-%m-%d %H:%M'),
            "tahmin_yolcu": round(row['yhat']),
            "alt_sinir": round(max(0, row['yhat_lower'])),
            "ust_sinir": round(row['yhat_upper'])
        })

    return {
        "hat_no": hat_no,
        "tahminler": sonuc_json
    }