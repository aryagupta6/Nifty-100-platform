from django.urls import path
from companies.views import (
    CompanyListAPIView, CompanyFullFinancialsAPIView, ScreenerAPIView, LatestMLScoresAPIView
)

app_name = 'api_management'

urlpatterns = [
    path('companies/', CompanyListAPIView.as_view(), name='company-list'),
    path('companies/<str:symbol>/full/', CompanyFullFinancialsAPIView.as_view(), name='company-full-financials'),
    path('screener/', ScreenerAPIView.as_view(), name='screener'),
    path('scores/', LatestMLScoresAPIView.as_view(), name='latest-scores'),
]
