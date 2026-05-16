from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.forms import AuthenticationForm
from .models import CustomUser, FarmerProfile
from .forms import CustomUserRegisterForm, CustomerProfileForm, FarmerProfileForm
from .models import UserContact
from .models import FarmerRequest
from django.http import JsonResponse


# ================= AJAX CHECKS =================

def check_username(request):
    username = request.GET.get('username', '').strip()
    if not username:
        return JsonResponse({'available': False, 'message': 'Username is required'})
    exists = CustomUser.objects.filter(username__iexact=username).exists()
    if exists:
        return JsonResponse({'available': False, 'message': f'"{username}" is already taken. Please try another.'})
    return JsonResponse({'available': True, 'message': f'"{username}" is available!'})


def check_email(request):
    email = request.GET.get('email', '').strip()
    if not email:
        return JsonResponse({'available': False, 'message': 'Email is required'})
    exists = CustomUser.objects.filter(email__iexact=email).exists()
    if exists:
        return JsonResponse({'available': False, 'message': 'This email is already registered. Please use another email.'})
    return JsonResponse({'available': True, 'message': 'This email is available!'})


# ================= HOME VIEW =================
def home(request):
    community_farmers = FarmerProfile.objects.filter(is_public=True).select_related('user')[:6]

    best_sellers = (
        ShopProduct.objects
        .filter(is_published=True)
        .annotate(total_sold=Sum('shoporderitem__quantity'))
        .order_by('-total_sold')[:4]
    )

    high_discounts = (
        ShopProduct.objects
        .filter(is_published=True, discount_price__isnull=False)
        .annotate(
            discount_pct=ExpressionWrapper(
                ((F('price') - F('discount_price')) / F('price')) * 100,
                output_field=FloatField()
            )
        )
        .order_by('-discount_pct')[:4]
    )

    new_products = (
        ShopProduct.objects
        .filter(is_published=True)
        .order_by('-created_at')[:4]
    )

    return render(request, 'home.html', {
        'community_farmers': community_farmers,
        'best_sellers': best_sellers,
        'high_discounts': high_discounts,
        'new_products': new_products,
    })


# ================= DASHBOARD VIEW =================
@login_required
def dashboard(request):

    if request.user.role == 'ADMIN':
        return render(request, 'users/admin_dashboard.html')

    elif request.user.role == 'FARMER':
        return render(request, 'farmer/farmer_dashboard.html')

    elif request.user.role == 'CUSTOMER':
        return render(request, 'users/customer_dashboard.html')

    return redirect("home")


# ================= REGISTER VIEW =================
import random
from django.core.mail import send_mail
from django.conf import settings
from django.utils import timezone
from django.shortcuts import render, redirect
from .forms import CustomUserRegisterForm

def register_view(request):
    if request.method == "POST":
        form = CustomUserRegisterForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.role = "CUSTOMER"

            otp = str(random.randint(100000, 999999))
            user.otp = otp
            user.is_verified = False
            user.otp_created_at = timezone.now()
            user.save()

            print("Generated OTP:", otp)

            message = f""" Welcome to Krishi Mart 
            Your OTP is: {otp} 
            This OTP is valid for 10 minutes. 
            Do not share this OTP. 
            - Krishi Mart Team """

            send_mail(
                'OTP Verification - Krishi Mart',
                f'Your OTP is: {otp}',
                settings.EMAIL_HOST_USER,
                [user.email],
                fail_silently=False,
            )

            request.session['user_id'] = user.id
            request.session['purpose'] = "register"

            return redirect('verify_otp')

    else:
        form = CustomUserRegisterForm()

    return render(request, "users/register.html", {"form": form})

# ================= OTP VERIFY =================
from django.utils import timezone
from datetime import timedelta
from django.shortcuts import render, redirect
from .models import CustomUser

def verify_otp(request):
    purpose = request.session.get('purpose')
    user_id = request.session.get('user_id')

    if not user_id:
        return redirect('login')

    try:
        user = CustomUser.objects.get(id=user_id)
    except CustomUser.DoesNotExist:
        return redirect('login')

    if request.method == "POST":

        entered_otp = (
            request.POST.get('otp1', '') +
            request.POST.get('otp2', '') +
            request.POST.get('otp3', '') +
            request.POST.get('otp4', '') +
            request.POST.get('otp5', '') +
            request.POST.get('otp6', '')
        )

        print("Entered OTP:", entered_otp)
        print("Actual OTP:", user.otp)

        if timezone.now() > user.otp_created_at + timedelta(minutes=10):
            return render(request, 'users/otp_verify.html', {
                'error': 'OTP expired. Please resend OTP.'
            })

        if entered_otp == user.otp:

            user.otp = None
            user.save()

            if purpose == "register":
                user.is_verified = True
                user.save()
                request.session.pop('user_id', None)
                request.session.pop('purpose', None)
                return redirect('login')

            if purpose == "forgot_password":
                request.session.pop('purpose', None)
                return redirect('reset_password')

            request.session.pop('user_id', None)
            request.session.pop('purpose', None)
            return redirect('login')

        else:
            return render(request, 'users/otp_verify.html', {
                'error': 'Invalid OTP'
            })

    return render(request, 'users/otp_verify.html')

#=======================OTP RESEND VIEW====================

def resend_otp(request):
    user_id = request.session.get('user_id')

    if not user_id:
        return redirect('register')

    user = CustomUser.objects.get(id=user_id)

    otp = str(random.randint(100000, 999999))
    user.otp = otp
    user.otp_created_at = timezone.now()
    user.save()

    message = f"""
Krishi Mart OTP

Your new OTP is: {otp}

Valid for 10 minutes.
"""

    send_mail(
        'New OTP - Krishi Mart',
        message,
        settings.EMAIL_HOST_USER,
        [user.email],
    )

    return render(request, 'users/otp_verify.html', {
        'success': 'New OTP sent to your email.'
    })

# ================= LOGIN VIEW =================
from django.contrib.auth import login
from django.contrib.auth.forms import AuthenticationForm
from django.contrib import messages
from django.shortcuts import render, redirect

def login_view(request):

    if request.user.is_authenticated:
        if request.user.role == "ADMIN":
            return redirect("admin_dashboard")
        else:
            return redirect("user_home")

    if request.method == "POST":
        form = AuthenticationForm(request, data=request.POST)

        if form.is_valid():
            user = form.get_user()

            if user.role == "ADMIN":
                login(request, user)
                return redirect("admin_dashboard")

            if not user.is_verified:
                messages.error(request, "Please verify your email first")
                return redirect("login")

            login(request, user)

            return redirect("user_home")

    else:
        form = AuthenticationForm()

    return render(request, "users/login.html", {"form": form})

# ================= LOGOUT VIEW =================
from django.contrib.auth import logout

def logout_view(request):
    logout(request)
    return redirect("home")


#=================FORGOT PASSWORD VIEW====================

import random
from django.core.mail import send_mail
from django.conf import settings
from django.utils import timezone

def forgot_password(request):
    if request.method == "POST":
        email = request.POST.get("email")

        try:
            user = CustomUser.objects.get(email=email)
        except CustomUser.DoesNotExist:
            return render(request, "users/forgot_password.html", {
                "error": "Email not found"
            })

        otp = str(random.randint(100000, 999999))
        user.otp = otp
        user.otp_created_at = timezone.now()
        user.save()

        message = f"""
Your OTP for password reset is: {otp}

Valid for 10 minutes.
"""
        send_mail(
            "Password Reset OTP - Krishi Mart",
            message,
            settings.EMAIL_HOST_USER,
            [user.email],
            fail_silently=False,
        )

        request.session['user_id'] = user.id
        request.session['purpose'] = "forgot_password"

        return redirect('verify_otp')

    return render(request, "users/forgot_password.html")

#====================RESET PASSWORD VIEW==========================

def reset_password(request):
    user_id = request.session.get('user_id')

    if not user_id:
        return redirect('login')

    user = CustomUser.objects.get(id=user_id)

    if request.method == "POST":
        password1 = request.POST.get("password1")
        password2 = request.POST.get("password2")

        if password1 != password2:
            return render(request, "users/login.html", {
                "error": "Passwords do not match",
                "reset_mode": True
            })

        user.set_password(password1)
        user.save()

        request.session.flush()
        messages.success(request, "Password reset successful! Please log in with your new password.")

        return redirect('login')

    return render(request, "users/login.html", {"reset_mode": True})

# ================= ABOUT =================
def about_view(request):
    return render(request, "about.html")


# ================= CONTACT (GUEST) =================
def contact_view(request):

    if request.method == "POST":
        if not request.user.is_authenticated:
            messages.error(request, "Please login or register first to send a message.")
            return redirect("login")

        fullname = request.POST.get("fullname")
        email = request.POST.get("email")
        subject = request.POST.get("subject")
        message = request.POST.get("message")
        message_type = request.POST.get("message_type", "contact")

        if not fullname or not email or not subject or not message:
            messages.error(request, "All fields are required!")
            return redirect("contact")

        try:
            UserContact.objects.create(
                fullname=fullname,
                email=email,
                subject=subject,
                message=message,
                message_type=message_type
            )
            messages.success(request, "Your message has been submitted successfully! We will get back to you soon.")
        except Exception as e:
            messages.error(request, "Something went wrong. Please try again.")

        return redirect("contact")

    return render(request, "contact.html")


# ================= TERMS =================
def terms_view(request):
    return render(request, "terms.html")


# ================= PRIVACY =================
def privacy_view(request):
    return render(request, "privacy.html")

# ================= User home page =================

from django.contrib.auth.decorators import login_required
from django.shortcuts import render

from django.db.models import Sum, F, FloatField, ExpressionWrapper
from .models import ShopProduct, ShopOrderItem


@login_required
def user_home(request):

    best_sellers = (
        ShopProduct.objects
        .filter(is_published=True)
        .annotate(total_sold=Sum('shoporderitem__quantity'))
        .order_by('-total_sold')[:4]
    )

    high_discounts = (
        ShopProduct.objects
        .filter(is_published=True, discount_price__isnull=False)
        .annotate(
            discount_pct=ExpressionWrapper(
                ((F('price') - F('discount_price')) / F('price')) * 100,
                output_field=FloatField()
            )
        )
        .order_by('-discount_pct')[:4]
    )

    new_products = (
        ShopProduct.objects
        .filter(is_published=True)
        .order_by('-created_at')[:4]
    )

    community_farmers = FarmerProfile.objects.filter(is_public=True).select_related('user')[:6]

    context = {
        "best_sellers": best_sellers,
        "high_discounts": high_discounts,
        "new_products": new_products,
        "community_farmers": community_farmers
    }

    return render(request, "users/user_home.html", context)


# ================= USER ABOUT =================
def user_about_view(request):
    return render(request, "about.html")

# ================= USER PRIVACY =================
def user_privacy_view(request):
    return render(request, "privacy.html")

# ================= USER TERMS =================
def user_terms_view(request):
    return render(request, "terms.html")

# ================= USER CONTACT FORM =================

from django.contrib import messages
from django.shortcuts import render, redirect
from .models import UserContact
from django.contrib.auth.decorators import login_required

@login_required
def user_contact_view(request):

    if request.method == "POST":

        fullname = request.POST.get("fullname")
        email = request.POST.get("email")
        subject = request.POST.get("subject")
        message = request.POST.get("message")
        message_type = request.POST.get("message_type", "contact")

        if not fullname or not email or not subject or not message:
            messages.error(request, "All fields are required!")
            return redirect('user_contact')

        try:
            UserContact.objects.create(
                fullname=fullname,
                email=email,
                subject=subject,
                message=message,
                message_type=message_type
            )
            messages.success(request, "Your message has been sent successfully!")
        except Exception as e:
            messages.error(request, "Something went wrong. Please try again.")

        return redirect('user_contact')

    return render(request, "contact.html")


# ================= ADMIN COMPLAINTS VIEW=================
from django.contrib.auth.decorators import login_required

@login_required
def admin_complaints(request):
    if request.user.role != "ADMIN":
        return redirect("user_home")
    return redirect("admin_dashboard")


# ================= REPLAY COMPLAINTS VIEW=================

from django.core.mail import send_mail
from django.conf import settings

def reply_complaint(request, complaint_id):

    if request.method == "POST":

        complaint = UserContact.objects.get(id=complaint_id)
        reply_message = request.POST.get("reply")

        send_mail(
            subject=f"Reply to your complaint: {complaint.subject}",
            message=reply_message,
            from_email=settings.EMAIL_HOST_USER,
            recipient_list=[complaint.email],
            fail_silently=False,
        )

        complaint.is_replied = True
        complaint.save()

        messages.success(request, "Reply sent successfully!")

    return redirect("admin_dashboard")

# =================  RESOLVE + DELETE VIEWS  =================

def resolve_complaint(request, id):
    complaint = UserContact.objects.get(id=id)
    complaint.is_resolved = True
    complaint.save()
    return redirect("admin_dashboard")


def delete_complaint(request, id):
    complaint = UserContact.objects.get(id=id)
    complaint.delete()
    return redirect("admin_dashboard")

# ================= Farmer Request View  =================

from .models import FarmerRequest, FarmerProfile
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect
from django.contrib import messages

@login_required
def become_farmer(request):

    if request.method == "POST":

        full_name = request.POST.get("full_name")
        farm_name = request.POST.get("farm_name")
        phone = request.POST.get("phone")
        farm_location = request.POST.get("farm_location")

        total_area = request.POST.get("total_area")
        crop_cycle = request.POST.get("crop_cycle")
        agriculture_method = request.POST.get("agriculture_method")
        bio = request.POST.get("bio")

        FarmerRequest.objects.create(
            user=request.user,
            full_name=full_name,
            farm_name=farm_name,
            phone=phone,
            farm_location=farm_location
        )

        profile, created = FarmerProfile.objects.get_or_create(user=request.user)
        profile.farm_name = farm_name
        profile.address = farm_location
        profile.total_area = total_area
        profile.crop_cycle = crop_cycle
        profile.agriculture_method = agriculture_method
        profile.bio = bio

        if request.FILES.get("profile_image"):
            profile.profile_image = request.FILES.get("profile_image")
        if request.FILES.get("farm_photo"):
            profile.farm_photo = request.FILES.get("farm_photo")

        profile.save()

        messages.success(request, "Farmer request sent to admin! Your profile details have been saved.")

        return redirect("user_home")

    return render(request, "users/become_farmer.html")


# ================= FARMER REQUEST LIST =================

def farmer_requests(request):
    return redirect("admin_dashboard")


# ================= Farmer Approval View  =================

from .models import FarmerRequest, CustomUser
from django.shortcuts import get_object_or_404


# ================= APPROVE FARMER =================

def approve_farmer(request, id):

    farmer_request = get_object_or_404(FarmerRequest, id=id)

    user = farmer_request.user
    user.role = "FARMER"
    user.save()

    farmer_request.delete()

    messages.success(request, "Farmer approved successfully!")

    return redirect("admin_dashboard")



# ================= REJECT FARMER =================

def reject_farmer(request, id):

    farmer_request = get_object_or_404(FarmerRequest, id=id)

    farmer_request.delete()

    messages.error(request, "Farmer request rejected!")

    return redirect("admin_dashboard")

# ================= FARMER DASHBOARD BUTTONS =================

def approved_products(request):
    return redirect("farmer_dashboard")

def total_sales(request):
    return redirect("farmer_dashboard")

# =================FARMER ADD PRODUCT VIEW =================

from django.shortcuts import render, redirect
from .models import Product

def add_product(request):

    if request.method == "POST":

        product_name = request.POST.get("product_name")
        price = request.POST.get("price")
        quantity = request.POST.get("available_quantity")
        units = request.POST.get("units")

        product = Product.objects.create(
            farmer=request.user,
            product_name=product_name,
            price=price,
            available_quantity=quantity,
            units=units
        )

        if request.FILES.get("image"):
            product.image = request.FILES.get("image")

        product.save()

        messages.success(request, "Product added successfully!")

        return redirect("farmer_dashboard")

    return redirect("farmer_dashboard")

# ================= FARMER PRODUCT LIST =================

from .models import Product
from django.contrib.auth.decorators import login_required

@login_required
def farmer_products(request):

    products = Product.objects.filter(farmer=request.user)

    return render(request, "farmer/farmer_products.html", {
        "products": products
    })



# ================= FARMER EDIT PRODUCT =================

def edit_product(request, product_id):

    product = Product.objects.get(id=product_id)

    if request.method == "POST":

        product.product_name = request.POST.get("product_name")
        product.price = request.POST.get("price")
        product.available_quantity = request.POST.get("available_quantity")
        product.units = request.POST.get("units")

        if request.FILES.get("image"):
            product.image = request.FILES.get("image")

        product.save()

        messages.success(request, "Product updated successfully!")

        return redirect("farmer_dashboard")

    return redirect("farmer_dashboard")


# ================= FARMER DELETE PRODUCT =================

def delete_product(request, product_id):

    product = Product.objects.get(id=product_id)

    product.delete()

    return redirect("farmer_dashboard")

#==============ADMIN: NOTIFIACTION OF FARMERS PRODUCT =================

from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from .models import Product, UserContact, ShopOrder, ShopOrderItem, ShopProduct, Inventory, FarmerRequest, CustomUser, FarmerProfile
from django.db.models import Sum, Count, Q
from django.utils import timezone
from datetime import timedelta

@login_required
def admin_dashboard(request):
    """
    Real-life admin dashboard: single-page with left sidebar tabs.
    Fetches all data needed for every tab so the template can render
    everything without extra page loads.
    """
    if request.user.role != "ADMIN":
        messages.error(request, "Admin access only!")
        return redirect("user_home")

    # -- 1. ORDERS DATA --
    orders = ShopOrder.objects.all().order_by("-created_at")
    order_counts = {
        "all": orders.count(),
        "new": orders.filter(status__in=["PENDING", "PLACED"]).count(),
        "packed": orders.filter(status="PACKED").count(),
        "shipped": orders.filter(status="SHIPPED").count(),
        "out_for_delivery": orders.filter(status="OUT_FOR_DELIVERY").count(),
        "delivered": orders.filter(status="DELIVERED").count(),
        "cancelled": orders.filter(status="CANCELLED").count(),
    }

    # -- 2. FARMER REQUESTS --
    farmer_requests = FarmerRequest.objects.all().order_by("-created_at")

    # -- 3. ALL FARMERS (with profile info) --
    all_farmers = CustomUser.objects.filter(role="FARMER").select_related("farmer_profile")

    # -- 4. PENDING PRODUCTS FOR APPROVAL --
    pending_products = Product.objects.filter(is_approved=False).order_by("-created_at")

    # -- 5. PUBLISHED PLATFORM PRODUCTS --
    published_products = ShopProduct.objects.filter(is_published=True).order_by("-created_at")

    # -- 6. INVENTORY --
    inventory_items = Inventory.objects.all().order_by("-added_at")

    # -- 7. FEEDBACK / COMPLAINTS --
    feedback_inbox = UserContact.objects.filter(is_replied=False).order_by("-created_at")
    feedback_history = UserContact.objects.filter(is_replied=True).order_by("-created_at")

    # -- 8. BESTSELLERS (top 5 by total quantity sold) --
    bestsellers = (
        ShopProduct.objects
        .filter(is_published=True)
        .annotate(total_sold=Sum("shoporderitem__quantity"))
        .order_by("-total_sold")[:5]
    )

    # -- 9. SALES OVERVIEW --
    total_revenue = orders.filter(status="DELIVERED").aggregate(
        total=Sum("total_amount")
    )["total"] or 0

    today = timezone.now().date()
    total_orders_today = orders.filter(created_at__date=today).count()

    # -- 10. LOW STOCK ALERTS --
    low_stock_items = [
        item for item in inventory_items
        if float(item.available_quantity) < 10 and float(item.available_quantity) > 0
    ]

    # -- CONTEXT --
    context = {
        "orders": orders,
        "order_counts": order_counts,
        "farmer_requests": farmer_requests,
        "all_farmers": all_farmers,
        "pending_products": pending_products,
        "published_products": published_products,
        "inventory_items": inventory_items,
        "feedback_inbox": feedback_inbox,
        "feedback_history": feedback_history,
        "bestsellers": bestsellers,
        "total_revenue": total_revenue,
        "total_orders_today": total_orders_today,
        "low_stock_items": low_stock_items,
        "pending_count": pending_products.count(),
        "pending_complaints": feedback_inbox.count(),
    }

    return render(request, "admin/dashboard.html", context)


# ================= REMOVE FARMER ROLE =================
@login_required
def remove_farmer_role(request, user_id):
    """
    Allows admin to demote a farmer back to CUSTOMER role.
    Also deletes the associated FarmerProfile if it exists.
    """
    if request.user.role != "ADMIN":
        messages.error(request, "Admin access only!")
        return redirect("user_home")

    user = get_object_or_404(CustomUser, id=user_id)

    if user.role == "FARMER":
        user.role = "CUSTOMER"
        user.save()

        FarmerProfile.objects.filter(user=user).delete()

        messages.success(request, f"Farmer role removed from {user.username}. They are now a customer.")
    else:
        messages.warning(request, f"{user.username} is not a farmer.")

    return redirect("admin_dashboard")

# ==================== ADMIN PRODUCT APPROVAL ===================

from django.shortcuts import render, redirect, get_object_or_404
from .models import Product, Sale, Inventory, ShopProduct

def admin_products(request):

    if request.method == "POST":

        product_id = request.POST.get("product_id")
        action = request.POST.get("action")

        product = get_object_or_404(Product, id=product_id)

        if action == "approve":

            admin_quantity = int(request.POST.get("admin_quantity"))
            admin_message = request.POST.get("admin_message")

            product.admin_quantity = admin_quantity
            product.admin_message = admin_message
            product.is_approved = True
            product.save()

            shop_product = ShopProduct.objects.create(
                name=product.product_name,
                price=product.price,
                unit=product.units,
                farmer=product.farmer,
                is_published=False,
                added_by_admin=True
            )

            Inventory.objects.create(
                product=shop_product,
                quantity=admin_quantity,
                available_quantity=admin_quantity,
                units=product.units,
                farmer=product.farmer
            )

            total_price = admin_quantity * product.price

            Order.objects.create(
                product=product,
                quantity=admin_quantity,
                buyer_name="Shopkeeper",
                total_price=total_price
            )

            Sale.objects.create(
                farmer=product.farmer,
                product=product,
                quantity=admin_quantity,
                total_amount=total_price
            )

        elif action == "reject":
            product.delete()

        return redirect("admin_dashboard")

    return redirect("admin_dashboard")

#=====================APPROVE PRODUCT================================

def approved_products(request):

    products = Product.objects.filter(is_approved=True)

    context = {
        'products': products
    }

    return render(request, 'farmer/approved_products.html', context)


#====================== Farmer Dashboard ==========================

from django.shortcuts import render
from django.db.models import Sum, Avg
from .models import Product, Order, Sale, FarmerProfile
from .forms import FarmerProfileForm
import json
from django.utils import timezone
from datetime import timedelta

def farmer_dashboard(request):

    farmer = request.user

    total_products = Product.objects.filter(farmer=farmer).count()

    approved_products_count = Product.objects.filter(
        farmer=farmer,
        is_approved=True
    ).count()

    pending_products = Product.objects.filter(
        farmer=farmer,
        is_approved=False
    ).count()

    orders = Order.objects.filter(product__farmer=farmer)

    total_orders = orders.count()

    total_revenue = orders.aggregate(
        Sum('total_price')
    )['total_price__sum'] or 0

    total_sales = orders.aggregate(
        Sum('quantity')
    )['quantity__sum'] or 0

    products = Product.objects.filter(farmer=farmer)

    approved_products_list = Product.objects.filter(farmer=farmer, is_approved=True)

    today = timezone.now().date()
    last_10_days = today - timedelta(days=9)

    sales = (
        Sale.objects
        .filter(farmer=farmer, sale_date__gte=last_10_days)
        .values("sale_date")
        .annotate(total=Sum("total_amount"))
        .order_by("sale_date")
    )

    labels = []
    data = []

    for s in sales:
        labels.append(s["sale_date"].strftime("%d %b"))
        data.append(float(s["total"]))

    total_sales_amount = Sale.objects.filter(farmer=farmer).aggregate(
        Sum("total_amount")
    )['total_amount__sum'] or 0

    total_orders_count = Order.objects.filter(product__farmer=farmer).count()

    avg_sale = Sale.objects.filter(farmer=farmer).aggregate(
        Avg("total_amount")
    )['total_amount__avg'] or 0

    profile, created = FarmerProfile.objects.get_or_create(user=farmer)
    form = FarmerProfileForm(instance=profile)

    edit_product_id = request.GET.get('edit')
    edit_product_obj = None
    if edit_product_id:
        try:
            edit_product_obj = Product.objects.get(id=edit_product_id, farmer=farmer)
        except Product.DoesNotExist:
            pass

    low_stock_products = Product.objects.filter(
        farmer=farmer,
        available_quantity__lt=10,
        available_quantity__gt=0
    )

    last_7_days = today - timedelta(days=6)
    new_orders_count = Order.objects.filter(
        product__farmer=farmer,
        order_date__gte=last_7_days
    ).count()

    recent_orders = Order.objects.filter(
        product__farmer=farmer
    ).order_by('-order_date')[:5]

    top_selling_products = (
        Order.objects
        .filter(product__farmer=farmer)
        .values("product__product_name")
        .annotate(total_qty=Sum("quantity"))
        .order_by("-total_qty")[:5]
    )

    monthly_sales = (
        Sale.objects
        .filter(farmer=farmer)
        .values("sale_date__month")
        .annotate(total=Sum("total_amount"))
        .order_by("sale_date__month")
    )

    monthly_labels = []
    monthly_data = []
    month_names = ["", "Jan", "Feb", "Mar", "Apr", "May", "Jun",
                   "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    for m in monthly_sales:
        monthly_labels.append(month_names[int(m["sale_date__month"])])
        monthly_data.append(float(m["total"]))

    context = {
        "total_products": total_products,
        "approved_products": approved_products_count,
        "pending_products": pending_products,
        "total_orders": total_orders,
        "total_revenue": total_revenue,
        "total_sales": total_sales,
        "products": products,
        "approved_products_list": approved_products_list,
        "orders": orders,
        "labels": json.dumps(labels),
        "data": json.dumps(data),
        "total_sales_amount": total_sales_amount,
        "total_orders_count": total_orders_count,
        "avg_sale": avg_sale,
        "profile": profile,
        "form": form,
        "edit_product": edit_product_obj,
        "low_stock_products": low_stock_products,
        "new_orders_count": new_orders_count,
        "recent_orders": recent_orders,
        "top_selling_products": top_selling_products,
        "monthly_labels": json.dumps(monthly_labels),
        "monthly_data": json.dumps(monthly_data),
    }

    return render(request, "farmer/farmer_dashboard.html", context)

#===================SALES HISTORY LAST 10 DAYS =================


from django.shortcuts import render
from django.utils import timezone
from datetime import timedelta
from django.db.models import Sum, Avg
import json
from .models import Sale, Order


def sales_history(request):

    farmer = request.user

    today = timezone.now().date()
    last_10_days = today - timedelta(days=9)

    sales = (
        Sale.objects
        .filter(farmer=farmer, sale_date__gte=last_10_days)
        .values("sale_date")
        .annotate(total=Sum("total_amount"))
        .order_by("sale_date")
    )

    labels = []
    data = []

    for s in sales:
        labels.append(s["sale_date"].strftime("%d %b"))
        data.append(float(s["total"]))

    monthly_sales = (
        Sale.objects
        .filter(farmer=farmer)
        .values("sale_date__month")
        .annotate(total=Sum("total_amount"))
        .order_by("sale_date__month")
    )

    month_labels = []
    month_data = []

    for m in monthly_sales:
        month_labels.append(str(m["sale_date__month"]))
        month_data.append(float(m["total"]))

    top_products = (
        Order.objects
        .filter(product__farmer=farmer)
        .values("product__product_name")
        .annotate(total_qty=Sum("quantity"))
        .order_by("-total_qty")[:5]
    )

    product_labels = []
    product_data = []

    for p in top_products:
        product_labels.append(p["product__product_name"])
        product_data.append(p["total_qty"])

    orders = (
        Order.objects
        .filter(product__farmer=farmer)
        .values("order_date__date")
        .annotate(total=Sum("quantity"))
        .order_by("order_date__date")
    )

    order_labels = []
    order_data = []

    for o in orders:
        order_labels.append(o["order_date__date"].strftime("%d %b"))
        order_data.append(o["total"])

    total_sales = Sale.objects.filter(farmer=farmer).aggregate(
        Sum("total_amount")
    )

    total_orders = Order.objects.filter(
        product__farmer=farmer
    ).count()

    avg_sale = Sale.objects.filter(
        farmer=farmer
    ).aggregate(
        Avg("total_amount")
    )

    context = {
        "labels": json.dumps(labels),
        "data": json.dumps(data),
        "month_labels": json.dumps(month_labels),
        "month_data": json.dumps(month_data),
        "product_labels": json.dumps(product_labels),
        "product_data": json.dumps(product_data),
        "order_labels": json.dumps(order_labels),
        "order_data": json.dumps(order_data),
        "total_sales": total_sales["total_amount__sum"] or 0,
        "total_orders": total_orders,
        "avg_sale": avg_sale["total_amount__avg"] or 0,
    }

    return render(request, "farmer/sales_history.html", context)

#====================DELETE OLD SALES===================

from django.shortcuts import redirect

def delete_old_sales(request):

    farmer = request.user

    limit = timezone.now().date() - timedelta(days=10)

    Sale.objects.filter(
        farmer=farmer,
        sale_date__lt=limit
    ).delete()

    return redirect("farmer_dashboard")

#=================DOWNLOAD SALES HISTORY======================

import csv
from django.http import HttpResponse

def download_sales(request):

    farmer = request.user
    sales = Sale.objects.filter(farmer=farmer)

    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = "attachment; filename=sales_report.csv"

    writer = csv.writer(response)
    writer.writerow(["Date", "Product", "Amount"])
    for s in sales:
        writer.writerow([s.sale_date, s.product.product_name, s.total_amount])
    return response


#====================Product page========================

from .models import ShopProduct, Category, Cart
from django.shortcuts import render

def product_page(request):
    categories = Category.objects.all()
    category_id = request.GET.get("category")
    query = request.GET.get("q", "").strip()

    products = ShopProduct.objects.filter(
        is_published=True
    ).select_related("inventory_data")

    if category_id and category_id != "None":
        products = products.filter(category_id=category_id)

    if query:
        products = products.filter(name__icontains=query)

    for product in products:
        if hasattr(product, "inventory_data") and product.inventory_data:
            product.stock = int(float(product.inventory_data.available_quantity))
        else:
            product.stock = 0
        product.low_stock = product.stock <= 10 and product.stock > 0

    cart_items = []
    total = 0
    cart_count = 0

    if request.user.is_authenticated:
        cart_items = Cart.objects.filter(user=request.user)
        for item in cart_items:
            total += item.total_price()
        cart_count = cart_items.count()

    context = {
        "categories": categories,
        "products": products,
        "active_category": category_id,
        "cart_items": cart_items,
        "total": total,
        "cart_count": cart_count,
    }
    return render(request, "shop/product_page.html", context)


#======================ADD TO CART===============================

from django.shortcuts import get_object_or_404, redirect
from django.http import JsonResponse
from django.contrib import messages
from .models import Cart, ShopProduct


def add_to_cart(request, product_id):
    if not request.user.is_authenticated:
        return JsonResponse({"status": "login_required"}, status=401)

    product = get_object_or_404(ShopProduct, id=product_id)

    try:
        inventory = product.inventory_data
        available_stock = int(inventory.available_quantity)
    except:
        available_stock = 0

    if request.method == "POST":
        quantity = int(request.POST.get("quantity", 1))
        category_id = request.POST.get("category")

        if available_stock <= 0:
            if request.headers.get("X-Requested-With") == "XMLHttpRequest":
                return JsonResponse({"status": "error", "message": "Product is out of stock"})
            messages.error(request, "Product is out of stock")
            return redirect(request.META.get("HTTP_REFERER", "/products/"))

        if quantity > available_stock:
            if request.headers.get("X-Requested-With") == "XMLHttpRequest":
                return JsonResponse({"status": "error", "message": f"Only {available_stock} available"})
            messages.error(request, f"Only {available_stock} available")
            return redirect(request.META.get("HTTP_REFERER", "/products/"))

        cart_item, created = Cart.objects.get_or_create(
            user=request.user,
            product=product
        )

        if not created:
            new_quantity = cart_item.quantity + quantity
            if new_quantity > available_stock:
                if request.headers.get("X-Requested-With") == "XMLHttpRequest":
                    return JsonResponse({"status": "error", "message": f"Total allowed is {available_stock}"})
                messages.error(request, f"Total allowed is {available_stock}")
                return redirect(request.META.get("HTTP_REFERER", "/products/"))
            cart_item.quantity = new_quantity
        else:
            cart_item.quantity = quantity

        cart_item.save()

        if request.headers.get("X-Requested-With") == "XMLHttpRequest":
            return JsonResponse({"status": "success", "quantity": cart_item.quantity})

        if category_id and category_id != "None":
            return redirect(f"/products/?category={category_id}")
        return redirect(request.META.get("HTTP_REFERER", "/products/"))

    return redirect("/products/")


#=======================CART PAGE===================

from django.shortcuts import render, redirect, get_object_or_404
from .models import Cart


def cart_page(request):
    cart_items = Cart.objects.filter(user=request.user)
    total = 0
    for item in cart_items:
        total += item.total_price()
    context = {"cart_items": cart_items, "total": total}
    return render(request, "shop/cart_page.html", context)


#====================REMOVE FROM CART==========================

from django.shortcuts import redirect, get_object_or_404
from .models import Cart

def remove_from_cart(request, cart_id):
    cart_item = get_object_or_404(Cart, id=cart_id)
    cart_item.delete()
    return redirect(request.META.get("HTTP_REFERER", "product_page"))


#=======================Update Cart=============================================

from django.shortcuts import get_object_or_404, redirect
from .models import Cart
from django.http import JsonResponse

def update_cart(request, cart_id, action):
    try:
        cart = Cart.objects.get(id=cart_id, user=request.user)
        if action == "increase":
            cart.quantity += 1
        elif action == "decrease":
            if cart.quantity > 1:
                cart.quantity -= 1
        cart.save()
        return JsonResponse({"status": "success"})
    except Cart.DoesNotExist:
        return JsonResponse({"status": "error"})


#=======================CLEAR CART==================

from django.shortcuts import redirect
from .models import Cart

def clear_cart(request):
    if request.user.is_authenticated:
        Cart.objects.filter(user=request.user).delete()
    return redirect(request.META.get("HTTP_REFERER", "product_page"))


#=============Product Detailed Page============================

from django.shortcuts import get_object_or_404, render
from .models import ShopProduct, Cart

def product_detail(request, id):
    product = get_object_or_404(ShopProduct, id=id)

    saved_amount = 0
    if product.discount_price:
        saved_amount = product.price - product.discount_price

    related_products = ShopProduct.objects.filter(
        category=product.category,
        is_published=True
    ).exclude(id=product.id).select_related("inventory_data")[:8]

    all_products = ShopProduct.objects.filter(
        is_published=True
    ).exclude(id=product.id).select_related("inventory_data")[:8]

    cart_items = Cart.objects.filter(user=request.user)
    total = 0
    cart_count = 0
    for item in cart_items:
        total += item.total_price()
        cart_count += 1

    if hasattr(product, "inventory_data") and product.inventory_data:
        product.stock = int(product.inventory_data.available_quantity)
    else:
        product.stock = 0

    for p in related_products:
        if hasattr(p, "inventory_data") and p.inventory_data:
            p.stock = int(p.inventory_data.available_quantity)
        else:
            p.stock = 0

    for p in all_products:
        if hasattr(p, "inventory_data") and p.inventory_data:
            p.stock = int(p.inventory_data.available_quantity)
        else:
            p.stock = 0

    context = {
        "product": product,
        "saved_amount": saved_amount,
        "related_products": related_products,
        "all_products": all_products,
        "cart_count": cart_count,
        "total": total,
    }
    return render(request, "shop/product_detail.html", context)




from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse
from .models import Cart, ShopOrder, ShopOrderItem

@csrf_exempt
def checkout(request):
    if request.method == "POST":
        if not request.user.is_authenticated:
            return JsonResponse({"status": "error", "message": "Login required"})

        cart_items = Cart.objects.filter(user=request.user)
        if not cart_items.exists():
            return JsonResponse({"status": "error", "message": "Cart is empty"})

        name = request.POST.get("name")
        email = request.POST.get("email")
        phone = request.POST.get("phone")
        address = request.POST.get("address")
        pincode = request.POST.get("pincode")
        landmark = request.POST.get("landmark")
        payment_method = request.POST.get("payment_method")
        lat = request.POST.get("latitude")
        lng = request.POST.get("longitude")

        # Calculate subtotal from cart
        subtotal = 0
        for item in cart_items:
            price = item.product.discount_price if item.product.discount_price else item.product.price
            subtotal += price * item.quantity

        # Delivery charge logic
        delivery_charge = 0
        if subtotal < 500:
            delivery_charge = 50
        elif subtotal < 1000:
            delivery_charge = 30
        # Free delivery for 1000+

        # Discount logic (10% to 50% based on order value)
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

        order = ShopOrder.objects.create(
            user=request.user,
            name=name,
            email=email,
            phone=phone,
            address=address,
            pincode=pincode,
            landmark=landmark,
            latitude=lat if lat else None,
            longitude=lng if lng else None,
            payment_method=payment_method,
            subtotal=subtotal,
            delivery_charge=delivery_charge,
            discount_amount=discount_amount,
            discount_percent=discount_percent,
            total_amount=total,
            status="PLACED"
        )

        for item in cart_items:
            price = item.product.discount_price if item.product.discount_price else item.product.price
            ShopOrderItem.objects.create(
                order=order,
                product=item.product,
                quantity=item.quantity,
                price=price
            )

            try:
                inventory = item.product.source_inventory
                if not inventory:
                    return JsonResponse({
                        "status": "error",
                        "message": f"Inventory not linked for {item.product.name}"
                    })
                available_stock = int(inventory.available_quantity)
                if item.quantity > available_stock:
                    return JsonResponse({
                        "status": "error",
                        "message": f"Only {available_stock} available for {item.product.name}"
                    })
                inventory.available_quantity -= item.quantity
                inventory.save()
            except Exception as e:
                return JsonResponse({"status": "error", "message": str(e)})

        cart_items.delete()
        return JsonResponse({"status": "success", "message": "Order placed successfully!"})

    return JsonResponse({"status": "error"})


# ================= MY ORDERS =================
from .models import ShopOrder, ShopOrderItem
from django.contrib.auth.decorators import login_required


@login_required
def my_orders(request):
    orders = ShopOrder.objects.filter(user=request.user).order_by("-created_at")
    return render(request, "shop/my_orders.html", {"orders": orders})


# ================= ORDER DETAIL =================

@login_required
def order_detail(request, order_id):
    order = ShopOrder.objects.get(id=order_id, user=request.user)
    items = ShopOrderItem.objects.filter(order=order)
    return render(request, "shop/order_detail.html", {"order": order, "items": items})


#===============ADD PLATFORM PRODUCT=======================

from django.contrib import messages
from django.shortcuts import render, redirect
from .forms import ShopProductForm
from .models import Inventory


def add_platform_product(request):
    product_id = request.GET.get("id") or request.POST.get("id")
    if not product_id:
        messages.error(request, "Invalid product access")
        return redirect("admin_dashboard")

    inventory = Inventory.objects.filter(product__id=product_id).first()
    if not inventory:
        messages.error(request, "No product found in inventory")
        return redirect("admin_dashboard")

    product = inventory.product

    if request.method == "POST":
        form = ShopProductForm(request.POST, request.FILES, instance=product)
        if form.is_valid():
            shop_product = form.save(commit=False)
            shop_product.category = form.cleaned_data.get("category")
            shop_product.producer_name = form.cleaned_data.get("producer_name")
            shop_product.origin = form.cleaned_data.get("origin")
            shop_product.farming_method = form.cleaned_data.get("farming_method")
            shop_product.is_published = True
            shop_product.added_by_admin = True
            shop_product.save()
            messages.success(request, "Product added to platform successfully")
            if "save_continue" in request.POST:
                return redirect(f"/shop/add-product/?id={product_id}")
            return redirect("admin_dashboard")
        else:
            messages.error(request, form.errors)
    else:
        form = ShopProductForm(instance=product)

    return render(request, "shop/add_platform_product.html", {
        "form": form,
        "product_id": product_id,
        "fixed_product_name": product.name
    })


# ================== MANAGE PRODUCTS (ADMIN / SHOPKEEPER) ==================

from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from django.db.models import Count, Q
from django.core.paginator import Paginator
from .models import ShopProduct, Category

@login_required
def manage_products(request):
    return redirect("admin_dashboard")


# ================= DELETE PRODUCT ON PLATFORM =================

from django.shortcuts import get_object_or_404, redirect

def delete_shop_product(request, id):
    product = get_object_or_404(ShopProduct, id=id)
    product.delete()
    return redirect("admin_dashboard")


# ================= EDIT SHOP PRODUCT =================

from django.shortcuts import get_object_or_404, render, redirect

def edit_shop_product(request, id):
    product = get_object_or_404(ShopProduct, id=id)
    if request.method == "POST":
        price = request.POST.get("price")
        discount_price = request.POST.get("discount_price")
        product.price = price
        if discount_price:
            product.discount_price = discount_price
        else:
            product.discount_price = None
        product.save()
        return redirect("admin_dashboard")
    return render(request, "shop/edit_product.html", {"product": product})


# ================= UPDATE SHOP PRODUCT =================
from django.http import JsonResponse
import json

def update_shop_product(request, id):
    if request.method == "POST":
        data = json.loads(request.body)
        product = ShopProduct.objects.get(id=id)
        product.price = data.get("price")
        discount = data.get("discount_price")
        if discount:
            product.discount_price = discount
        else:
            product.discount_price = None
        product.save()
        return JsonResponse({"success": True})


# ================= SEARCH PRODUCT IN MANAGE PRODUCT =================
from django.http import JsonResponse
from .models import ShopProduct

def search_suggestions(request):
    query = request.GET.get("q", "")
    products = ShopProduct.objects.filter(name__icontains=query)[:5]
    suggestions = [p.name for p in products]
    return JsonResponse(suggestions, safe=False)


#===================INVENTORY VIEW ==============================

from django.contrib.auth.decorators import login_required
from .models import Inventory

@login_required
def inventory_page(request):
    return redirect("admin_dashboard")


#====================ADD PLATFORM PRODUCT FROM INVENTORY==================

from django.shortcuts import render, redirect, get_object_or_404
from .models import Inventory, ShopProduct
from .forms import ShopProductForm

def add_platform_product_from_inventory(request, inventory_id):
    inventory = get_object_or_404(Inventory, id=inventory_id)

    if inventory.product and inventory.product.source_inventory:
        messages.info(request, "This product is already added to the platform.")
        return redirect("admin_dashboard")

    product = inventory.product
    if not product:
        messages.error(request, "No product linked to this inventory.")
        return redirect("admin_dashboard")

    if request.method == "POST":
        form = ShopProductForm(request.POST, request.FILES, instance=product)
        if form.is_valid():
            shop_product = form.save(commit=False)
            shop_product.added_by_admin = True
            shop_product.is_published = True
            shop_product.source_inventory = inventory
            shop_product.save()
            inventory.product = shop_product
            inventory.save()
            messages.success(request, "Product added to platform successfully!")
            return redirect("admin_dashboard")
        else:
            messages.error(request, "Please correct the errors below.")
    else:
        form = ShopProductForm(instance=product)

    return render(request, "shop/add_platform_product.html", {
        "form": form,
        "product_id": product.id,
        "fixed_product_name": product.name
    })


#=============DELETE INVENTORY PRODUCT==================

def delete_inventory(request, inventory_id):
    item = get_object_or_404(Inventory, id=inventory_id)
    item.delete()
    return redirect("admin_dashboard")


#==============PROFILE DASHBOARD=================

@login_required
def profile_dashboard(request):
    tab = request.GET.get("tab", "profile")
    orders = ShopOrder.objects.filter(user=request.user).order_by("-id")
    selected_order_id = request.GET.get("order_id")
    selected_order = None
    if selected_order_id:
        selected_order = ShopOrder.objects.get(id=selected_order_id, user=request.user)

    if request.method == "POST" and tab == "profile":
        form = CustomerProfileForm(request.POST, request.FILES, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, "Profile updated successfully!")
            return redirect("profile_dashboard")
    else:
        form = CustomerProfileForm(instance=request.user)

    context = {
        "tab": tab,
        "orders": orders,
        "selected_order": selected_order,
        "form": form,
    }
    return render(request, "profile_dashboard.html", context)


#==============UPDATE PROFILE=============

@login_required
def update_profile(request):
    if request.method == "POST":
        form = CustomerProfileForm(request.POST, request.FILES, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, "Profile updated successfully!")
            return redirect("profile_dashboard")
    else:
        form = CustomerProfileForm(instance=request.user)
    return render(request, "users/update_profile.html", {"form": form})


# ================= FARMER PROFILE (KISAN COMMUNITY) =================

@login_required
def fill_farmer_profile(request):
    if request.user.role not in ["FARMER", "ADMIN"]:
        messages.error(request, "Only farmers can access this page.")
        return redirect("home")

    profile, created = FarmerProfile.objects.get_or_create(user=request.user)

    if request.method == "POST":
        form = FarmerProfileForm(request.POST, request.FILES, instance=profile)
        if form.is_valid():
            instance = form.save(commit=False)
            instance.user = request.user
            instance.is_public = True
            instance.save()
            messages.success(request, "Your farmer profile has been saved and is now visible in the Kisan Community.")
            return redirect("farmer_dashboard")
    else:
        form = FarmerProfileForm(instance=profile)

    return render(request, "farmer/fill_profile.html", {
        "form": form,
        "profile": profile,
    })


def kisan_community(request):
    farmers = FarmerProfile.objects.filter(is_public=True).select_related("user").order_by("?")
    return render(request, "kisan_community.html", {"farmers": farmers})


#===============ORDER DETAIL========================

from django.shortcuts import render, get_object_or_404
from .models import ShopOrder

@login_required
def order_detail(request, order_id):
    order = get_object_or_404(ShopOrder, id=order_id, user=request.user)
    items = order.items.all()
    return render(request, "order_detail.html", {"order": order, "items": items})


#===============CANCEL ORDER=======================

from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from .models import ShopOrder, Inventory

@login_required
def cancel_order(request, order_id):
    try:
        order = ShopOrder.objects.get(id=order_id, user=request.user)
        if order.status == "DELIVERED":
            return JsonResponse({"status": "error", "message": "Delivered order cannot be cancelled"})
        if order.status == "CANCELLED":
            return JsonResponse({"status": "error", "message": "Order already cancelled"})

        for item in order.items.all():
            try:
                inventory = Inventory.objects.get(product=item.product)
                inventory.available_quantity += item.quantity
                inventory.save()
            except Inventory.DoesNotExist:
                pass

        order.status = "CANCELLED"
        order.save()
        return JsonResponse({"status": "success", "message": "Order cancelled successfully"})
    except ShopOrder.DoesNotExist:
        return JsonResponse({"status": "error", "message": "Order not found"})


#===============RE-ORDER SYSTEM=========================

from .models import ShopOrder, Cart
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required

@login_required
def reorder(request, order_id):
    try:
        order = ShopOrder.objects.get(id=order_id, user=request.user)
        for item in order.items.all():
            cart_item, created = Cart.objects.get_or_create(
                user=request.user,
                product=item.product
            )
            if not created:
                cart_item.quantity += item.quantity
            else:
                cart_item.quantity = item.quantity
            cart_item.save()
        return JsonResponse({"status": "success", "message": "Items added to cart"})
    except ShopOrder.DoesNotExist:
        return JsonResponse({"status": "error", "message": "Order not found"})


# ================== DOWNLOAD INVOICE ==================

from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Image, Spacer
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from django.conf import settings
import os

def download_invoice(request, order_id):
    order = get_object_or_404(ShopOrder, id=order_id, user=request.user)

    font_path = os.path.join(settings.BASE_DIR, "fonts", "DejaVuSans.ttf")
    if os.path.exists(font_path):
        pdfmetrics.registerFont(TTFont("DejaVu", font_path))
        font_name = "DejaVu"
    else:
        font_name = "Helvetica"

    response = HttpResponse(content_type="application/pdf")
    response["Content-Disposition"] = f"attachment; filename=Invoice_{order.id}.pdf"

    doc = SimpleDocTemplate(response, pagesize=A4)
    styles = getSampleStyleSheet()
    styles["Normal"].fontName = font_name
    styles["Title"].fontName = font_name
    styles["Heading2"].fontName = font_name

    elements = []

    logo_path = os.path.join(settings.BASE_DIR, "static/images/logo.png")
    if os.path.exists(logo_path):
        logo = Image(logo_path, width=120, height=60)
        elements.append(logo)
    elements.append(Spacer(1, 10))

    header_data = [[f"Krishi Mart Invoice - Order #{order.id}"]]
    header_table = Table(header_data, colWidths=[450])
    header_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), colors.darkgreen),
        ("TEXTCOLOR", (0, 0), (-1, -1), colors.white),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("FONTNAME", (0, 0), (-1, -1), font_name),
        ("FONTSIZE", (0, 0), (-1, -1), 16),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 12),
        ("TOPPADDING", (0, 0), (-1, -1), 12),
    ]))
    elements.append(header_table)
    elements.append(Spacer(1, 15))

    elements.append(Paragraph(
        f"<b>Date:</b> {order.created_at.strftime('%d %B %Y, %I:%M %p')}",
        styles["Normal"]
    ))

    status_color = "green"
    if order.status == "CANCELLED":
        status_color = "red"
    elif order.status == "PENDING":
        status_color = "orange"

    elements.append(Paragraph(
        f"<b>Status:</b> <font color='{status_color}'>{order.status}</font>",
        styles["Normal"]
    ))
    elements.append(Spacer(1, 10))

    elements.append(Paragraph(f"<b>Name:</b> {order.name}", styles["Normal"]))
    elements.append(Paragraph(f"<b>Phone:</b> {order.phone}", styles["Normal"]))
    elements.append(Paragraph(f"<b>Address:</b> {order.address}", styles["Normal"]))
    elements.append(Spacer(1, 15))

    data = [["Product", "Qty", "Price", "Total"]]
    subtotal = 0
    for item in order.items.all():
        total = item.price * item.quantity
        subtotal += total
        data.append([item.product.name, str(item.quantity), f"Rs.{item.price}", f"Rs.{total}"])

    data.append(["", "", "Subtotal", f"Rs.{subtotal}"])
    data.append(["", "", "Grand Total", f"Rs.{order.total_amount}"])

    table = Table(data, colWidths=[200, 60, 100, 100])
    table.setStyle(TableStyle([
        ("FONTNAME", (0, 0), (-1, -1), font_name),
        ("BACKGROUND", (0, 0), (-1, 0), colors.green),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("ALIGN", (1, 1), (-1, -1), "CENTER"),
        ("ALIGN", (2, 1), (3, -1), "RIGHT"),
        ("GRID", (0, 0), (-1, -3), 1, colors.black),
        ("BACKGROUND", (-2, -2), (-1, -1), colors.lightgrey),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
    ]))
    elements.append(table)
    elements.append(Spacer(1, 20))
    elements.append(Paragraph("Thank you for shopping with Krishi Mart", styles["Normal"]))

    doc.build(elements)
    return response


# ================= SHOPKEEPER ORDER MANAGEMENT =================

from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect, get_object_or_404
from .models import ShopOrder, ShopOrderItem


@login_required
def shopkeeper_orders(request):
    if request.user.role != "ADMIN":
        return redirect("home")
    return redirect("admin_dashboard")


#==============UPDATE ORDER STATUS======================

@login_required
def update_order_status(request, order_id, status):
    order = get_object_or_404(ShopOrder, id=order_id)
    if request.user.role != "ADMIN":
        return redirect("home")
    if order.status in ["DELIVERED", "CANCELLED"]:
        return redirect("admin_dashboard")
    valid_transitions = {
        "PLACED": ["PACKED", "CANCELLED"],
        "PACKED": ["SHIPPED", "CANCELLED"],
        "SHIPPED": ["OUT_FOR_DELIVERY"],
        "OUT_FOR_DELIVERY": ["DELIVERED"],
    }
    if status in valid_transitions.get(order.status, []):
        order.status = status
        order.save()
    return redirect("admin_dashboard")
