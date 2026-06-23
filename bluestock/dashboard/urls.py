from django.urls import path
from . import views

app_name = 'dashboard'

urlpatterns = [
    path('', views.home_view, name='home'),
    path('screener/', views.screener_view, name='screener'),
    path('compare/', views.compare_view, name='compare'),
    path('company/<str:symbol>/', views.company_detail_view, name='detail'),
]
