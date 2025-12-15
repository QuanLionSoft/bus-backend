from django.contrib import admin
from import_export import resources
from import_export.admin import ImportExportModelAdmin
from .models import Hat, Durak, TalepVerisi, DurakVaris

# 1. Kaynak (Resource) Tanımları: CSV ile Model alanlarını eşleştirir
class TalepVerisiResource(resources.ModelResource):
    class Meta:
        model = TalepVerisi
        # CSV'deki sütun isimleri ile modeldeki alanları eşleştirmek gerekebilir.
        # Örneğin CSV'de 'IslemTarihi' yazıyorsa, burada map etmek gerekir.
        # Şimdilik standart import varsayıyoruz.
        import_id_fields = ('id',)

class DurakVarisResource(resources.ModelResource):
    class Meta:
        model = DurakVaris

# 2. Admin Görünüm Ayarları
@admin.register(Hat)
class HatAdmin(ImportExportModelAdmin):
    list_display = ('hat_no', 'aciklama')
    search_fields = ('hat_no',)

@admin.register(Durak)
class DurakAdmin(ImportExportModelAdmin):
    list_display = ('durak_no', 'durak_adi', 'enlem', 'boylam')
    search_fields = ('durak_no', 'durak_adi')

@admin.register(TalepVerisi)
class TalepVerisiAdmin(ImportExportModelAdmin):
    resource_class = TalepVerisiResource
    list_display = ('tarih_saat', 'hat', 'durak', 'yolcu_sayisi')
    list_filter = ('hat', 'tarih_saat')
    date_hierarchy = 'tarih_saat' # Tarihe göre hızlı filtreleme çubuğu ekler

@admin.register(DurakVaris)
class DurakVarisAdmin(ImportExportModelAdmin):
    resource_class = DurakVarisResource
    list_display = ('hat', 'sefer_tarihi', 'kalkis_durak', 'varis_durak', 'gecen_sure_saniye')
    list_filter = ('hat',)