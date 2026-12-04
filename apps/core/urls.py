from django.urls import path
from . import views

app_name = "core"

urlpatterns = [
    path("", views.home, name='home')
]
handler404 = "django.views.defaults.page_not_found"
handler500 = "django.views.defaults.server_error"
