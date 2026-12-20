from django.urls import path

from . import views

urlpatterns = [
    path("stats/", views.StatsView.as_view()),
    path("issues/", views.IssueListView.as_view()),
    path("issues/<int:pk>/", views.IssueDetailView.as_view()),
    path("issues/<int:pk>/status/", views.IssueStatusView.as_view()),
]
