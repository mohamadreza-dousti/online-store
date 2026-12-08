from django.shortcuts import render

def home(request):
    return render(request, "core/home.html")

def custom_404(request, exception):
    return render(request, "core/errors/404.html", status=404)

def custom_500(request):
    return render(request, "core/errors/500.htnml", status=500)

def about(request):
    return render(request, "core/about.html")

def contact(request):
    return render(request, "core/contact.html")