from django.urls import path
from . import views

app_name = "core"

urlpatterns = [
    path("", views.home, name='home'),
    path("about/", views.about, name='about'),
    path("contact/", views.contact, name='contact'),
    path("terms/", views.terms, name="terms"),
    path("robots.txt", views.robots_txt, name="robots_txt"),
]
handler404 = "django.views.defaults.page_not_found"
handler500 = "django.views.defaults.server_error"