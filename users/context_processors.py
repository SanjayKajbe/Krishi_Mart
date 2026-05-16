from .models import Cart, ShopOrder

def cart_data(request):
    cart_items = []
    cart_count = 0
    subtotal = 0

    if request.user.is_authenticated:
        cart_items = Cart.objects.filter(user=request.user)
        cart_count = cart_items.count()
        for item in cart_items:
            subtotal += item.total_price()

    # Delivery charge logic
    delivery_charge = 0
    if subtotal > 0 and subtotal < 500:
        delivery_charge = 50
    elif subtotal >= 500 and subtotal < 1000:
        delivery_charge = 30

    # Discount logic
    discount_percent = 0
    if subtotal >= 5000:
        discount_percent = 50
    elif subtotal >= 4000:
        discount_percent = 40
    elif subtotal >= 3000:
        discount_percent = 30
    elif subtotal >= 2000:
        discount_percent = 20
    elif subtotal >= 1500:
        discount_percent = 10

    discount_amount = (subtotal * discount_percent) / 100
    total = subtotal + delivery_charge - discount_amount

    return {
        "cart_items": cart_items,
        "cart_count": cart_count,
        "subtotal": subtotal,
        "delivery_charge": delivery_charge,
        "discount_percent": discount_percent,
        "discount_amount": discount_amount,
        "total": total,
    }


def orders_data(request):
    if request.user.is_authenticated:
        count = ShopOrder.objects.filter(user=request.user).count()
        return {"orders_count": count}
    return {}
