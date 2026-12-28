from .models import Cart


def cart_count(request):
    if request.user.is_authenticated:
        cart = Cart.objects.filter(
            user=request.user,
            status=Cart.Status.ACTIVE,
        ).first()
    else:
        session_key = request.session.session_key

        cart = None

        if session_key:
            cart = Cart.objects.filter(
                session_key=session_key,
                user=None,
                status=Cart.Status.ACTIVE,
            ).first()

    count = 0

    if cart:
        count = sum(
            item.quantity for item in cart.items.all()
        )

    return {
        "cart_count": count,
    }