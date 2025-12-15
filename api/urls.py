from django.urls import path
from .views import HatListView, TalepTahminView, RotaBilgiView

urlpatterns = [
    path('hatlar/', HatListView.as_view(), name='hat-listesi'),
    path('tahmin/<str:hat_no>/', TalepTahminView.as_view(), name='talep-tahmin'),
    path('rota/<str:hat_no>/', RotaBilgiView.as_view(), name='rota-bilgi'),
]