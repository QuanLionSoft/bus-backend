from django.contrib import admin
from django.urls import path, include
# <-- 'include' eklemeyi unutma!

urlpatterns = [
    path('admin/', admin.site.urls),
    # Aşağıdaki satır EKSİK olduğu için hata alıyorsun:
    path('api/', include('api.urls')),
]