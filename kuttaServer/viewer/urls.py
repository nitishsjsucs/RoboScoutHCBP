from django.urls import path
from . import views

urlpatterns = [
    path('', views.viewer, name='viewer'),
    path('debug/', views.debug_viewer, name='debug_viewer'),
]
