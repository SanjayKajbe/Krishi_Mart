from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils import timezone
from django.conf import settings


class CustomUser(AbstractUser):

    ROLE_CHOICES = [
        ('ADMIN', 'Admin'),
        ('FARMER', 'Farmer'),
        ('CUSTOMER', 'Customer'),
    ]

    role = models.CharField(
        max_length=20,
        choices=ROLE_CHOICES,
        default='CUSTOMER'   
    )

    otp = models.CharField(max_length=6, blank=True, null=True)
    is_verified = models.BooleanField(default=False)
    otp_created_at = models.DateTimeField(default=timezone.now)

    phone = models.CharField(max_length=15, blank=True, null=True)
    address = models.TextField(blank=True, null=True)
    profile_picture = models.ImageField(upload_to='profile_pics/', blank=True, null=True)

    def __str__(self):
        return self.username


class FarmerProfile(models.Model):

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='farmer_profile'
    )

    farm_name = models.CharField(max_length=200)
    address = models.CharField(max_length=300)
    total_area = models.CharField(max_length=50, help_text="e.g., 5 acres")
    crop_cycle = models.CharField(max_length=200)
    agriculture_method = models.CharField(max_length=200)
    bio = models.TextField(help_text="Tell your farming story")

    farm_photo = models.ImageField(upload_to='farm_photos/', blank=True, null=True)
    profile_image = models.ImageField(upload_to='farmer_profiles/', blank=True, null=True)

    is_public = models.BooleanField(default=False, help_text="Show in Kisan Community")

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.farm_name} - {self.user.username}"


class UserContact(models.Model):

    MESSAGE_TYPES = [
        ('feedback', 'Feedback'),
        ('complaint', 'Complaint'),
        ('contact', 'General Contact'),
    ]

    fullname = models.CharField(max_length=100)
    email = models.EmailField()
    subject = models.CharField(max_length=200)
    message = models.TextField()
    message_type = models.CharField(
        max_length=20,
        choices=MESSAGE_TYPES,
        default='contact'
    )

    is_replied = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.fullname} - {self.get_message_type_display()}"


class FarmerRequest(models.Model):

    STATUS_CHOICES = [
        ("PENDING", "Pending"),
        ("APPROVED", "Approved"),
        ("REJECTED", "Rejected"),
    ]

    user = models.OneToOneField(CustomUser, on_delete=models.CASCADE)

    full_name = models.CharField(max_length=100)
    farm_name = models.CharField(max_length=150)
    phone = models.CharField(max_length=15)
    farm_location = models.CharField(max_length=200)

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="PENDING"
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.farm_name} - {self.user.username}"


class Product(models.Model):

    farmer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE
    )

    product_name = models.CharField(max_length=200)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    available_quantity = models.IntegerField()

    units = models.CharField(max_length=20)
    image = models.ImageField(upload_to='product_images/', null=True, blank=True)

    is_approved = models.BooleanField(default=False)

    admin_quantity = models.IntegerField(null=True, blank=True)
    admin_message = models.TextField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.product_name} - {self.farmer}"


class Order(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    quantity = models.IntegerField()
    buyer_name = models.CharField(max_length=200)

    total_price = models.DecimalField(max_digits=10, decimal_places=2)

    order_date = models.DateTimeField(auto_now_add=True)   


class Sale(models.Model):

    farmer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE
    )

    product = models.ForeignKey(Product, on_delete=models.CASCADE)

    quantity = models.IntegerField()

    total_amount = models.DecimalField(max_digits=10, decimal_places=2)

    sale_date = models.DateField(auto_now_add=True)

    def __str__(self):
        return f"{self.product.product_name} - {self.total_amount}"


class Category(models.Model):

    name = models.CharField(max_length=100)

    def __str__(self):
        return self.name
    

class ShopProduct(models.Model):

    UNIT_CHOICES = [
        ('kg', 'Kg'),
        ('gm', 'Gram'),
        ('lit', 'Liter'),
        ('pcs', 'Piece'),
        ('dozen', 'Dozen'),
        ('quintal', 'Quintal'),
    ]

    name = models.CharField(max_length=200)

    category = models.ForeignKey(
        'Category',
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )

    price = models.DecimalField(max_digits=10, decimal_places=2)

    discount_price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True
    )

    unit = models.CharField(max_length=10, choices=UNIT_CHOICES)

    image = models.ImageField(
        upload_to='shop_products/',
        null=True,
        blank=True
    )

    description = models.TextField(blank=True)

    farmer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )

    producer_name = models.CharField(max_length=100, blank=True, null=True)
    origin = models.CharField(max_length=150, blank=True, null=True)
    farming_method = models.CharField(max_length=50, blank=True, null=True)

    added_by_admin = models.BooleanField(default=False)

    is_published = models.BooleanField(default=False)

    source_inventory = models.OneToOneField(
        'Inventory',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="linked_product"
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def discount_percentage(self):
        if self.discount_price:
            discount = ((self.price - self.discount_price) / self.price) * 100
            return round(discount)
        return 0

    def __str__(self):
        return self.name


class Cart(models.Model):

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)

    product = models.ForeignKey('ShopProduct', on_delete=models.CASCADE)

    quantity = models.PositiveIntegerField(default=1)

    added_at = models.DateTimeField(auto_now_add=True)

    def total_price(self):

        if self.product.discount_price:
            return self.product.discount_price * self.quantity
        return self.product.price * self.quantity

    def __str__(self):
        return f"{self.user} - {self.product.name}"
    

class ShopOrder(models.Model):

    PAYMENT_CHOICES = [
        ("COD", "Cash on Delivery"),
        ("ONLINE", "Online Payment"),
    ]

    STATUS_CHOICES = [
        ("PENDING", "Pending"),
        ("PLACED", "Placed"),
        ("PACKED", "Packed"),
        ("SHIPPED", "Shipped"),
        ("OUT_FOR_DELIVERY", "Out for Delivery"),
        ("DELIVERED", "Delivered"),
        ("CANCELLED", "Cancelled"),
    ]
    
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE
    )

    # Customer Details
    name = models.CharField(max_length=100)
    email = models.EmailField(blank=True, null=True)
    phone = models.CharField(max_length=15)
    address = models.TextField()
    pincode = models.CharField(max_length=10, blank=True, null=True)
    landmark = models.CharField(max_length=200, blank=True, null=True)

    latitude = models.FloatField(null=True, blank=True)
    longitude = models.FloatField(null=True, blank=True)

    payment_method = models.CharField(
        max_length=20,
        choices=PAYMENT_CHOICES,
        default="COD"
    )

    # Pricing Breakdown (like real e-commerce)
    subtotal = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    delivery_charge = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    discount_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    discount_percent = models.IntegerField(default=0)
    total_amount = models.DecimalField(max_digits=10, decimal_places=2)

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="PENDING"
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Order {self.id} - {self.user.username}"


class ShopOrderItem(models.Model):

    order = models.ForeignKey(
        ShopOrder,
        on_delete=models.CASCADE,
        related_name="items"  
    )

    product = models.ForeignKey(
        'ShopProduct',
        on_delete=models.CASCADE
    )

    quantity = models.IntegerField()

    price = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    def __str__(self):
        return f"{self.product.name} ({self.quantity})"

    @property
    def total_price(self):
        return self.price * self.quantity
    

class Inventory(models.Model):

    product = models.OneToOneField(
        'ShopProduct',
        on_delete=models.CASCADE,
        related_name="inventory_data",
        null=True,
        blank=True
    )

    quantity = models.DecimalField(max_digits=10, decimal_places=2, default=0)

    available_quantity = models.DecimalField(max_digits=10, decimal_places=2, default=0)

    units = models.CharField(max_length=20, default="kg")

    farmer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        null=True,
        blank=True
    )

    added_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.product.name} - {self.available_quantity}/{self.quantity} {self.units}"
