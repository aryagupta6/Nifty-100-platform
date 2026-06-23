from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/partner/v1/', include('api_management.urls', namespace='api_management')),
    path('', include('dashboard.urls', namespace='dashboard')),
]
