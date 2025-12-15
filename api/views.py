from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from .models import Hat, Durak
from .ml_models import talep_tahmini_yap

# 1. Hat Listesini Veren API
class HatListView(APIView):
    def get(self, request):
        hatlar = Hat.objects.all().values('hat_no', 'aciklama')
        return Response(list(hatlar))

# 2. Talep Tahmini Veren API
class TalepTahminView(APIView):
    def get(self, request, hat_no):
        # URL'den gelen hat_no'yu alıp Prophet fonksiyonuna gönderir
        try:
            data = talep_tahmini_yap(hat_no)
            return Response(data, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)

# 3. Rota/Güzergah Bilgisi Veren API (Harita İçin)
class RotaBilgiView(APIView):
    def get(self, request, hat_no):
        # Burada ileride guzergah.csv verisini veya DurakVaris modelini kullanacağız.
        # Şimdilik örnek durak listesi dönelim.
        duraklar = Durak.objects.all()[:10].values('durak_no', 'durak_adi', 'enlem', 'boylam')
        return Response({"hat": hat_no, "duraklar": list(duraklar)})