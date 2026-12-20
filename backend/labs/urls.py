from django.urls import path

from . import views

urlpatterns = [
    path("labs/", views.LabListView.as_view()),
    path("labs/<int:pk>/", views.LabMapView.as_view()),
    path("labs/<int:pk>/qr-codes/", views.LabQrCodesView.as_view()),
    path("practicals/", views.PracticalListView.as_view()),
    path("practicals/<int:pk>/", views.PracticalView.as_view()),
    path("computers/<uuid:qr_token>/", views.ComputerView.as_view()),
]
