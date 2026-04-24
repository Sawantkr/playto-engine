from django.urls import path
from .views import CreatePayoutView, DashboardView, HistoryView

urlpatterns = [
    path("payouts/", CreatePayoutView.as_view()),
    path("dashboard/<int:merchant_id>/", DashboardView.as_view()),
    path("history/<int:merchant_id>/", HistoryView.as_view()),
]