from django.shortcuts import render

def shop(request):
    return render(request, "shop/shop.html")

def product_detail(request):
    return render(request, 'shop/product_detail.html')
