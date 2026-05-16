from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import CustomUser, UserContact, Category, Product, Order, ShopProduct, ShopOrder, ShopOrderItem


# Custom User Admin
class CustomUserAdmin(UserAdmin):
    list_display = ('username', 'email', 'role', 'is_verified', 'is_staff')
    list_filter = ('role', 'is_verified', 'is_staff')

    fieldsets = UserAdmin.fieldsets + (
        ('Custom Fields', {'fields': ('role', 'is_verified')}),
    )

    add_fieldsets = UserAdmin.add_fieldsets + (
        ('Custom Fields', {'fields': ('role', 'is_verified')}),
    )


admin.site.register(CustomUser, CustomUserAdmin)


# Other models
admin.site.register(UserContact)
admin.site.register(Product)
admin.site.register(Order)
admin.site.register(Category)
admin.site.register(ShopProduct)


# Shop Order Inline
class ShopOrderItemInline(admin.TabularInline):
    model = ShopOrderItem
    extra = 0
    readonly_fields = ('product', 'quantity', 'price')


# Shop Order Admin
class ShopOrderAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'name', 'phone', 'total_amount', 'created_at')

    readonly_fields = (
        'user', 'name', 'phone', 'address',
        'latitude', 'longitude',
        'payment_method', 'total_amount'
    )

    def has_delete_permission(self, request, obj=None):
        return False

    def has_add_permission(self, request):
        return False

    inlines = [ShopOrderItemInline]


admin.site.register(ShopOrder, ShopOrderAdmin)

from .models import Inventory, FarmerProfile

admin.site.register(Inventory)

@admin.register(FarmerProfile)
class FarmerProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'farm_name', 'address', 'total_area', 'is_public', 'created_at')
    list_filter = ('is_public', 'created_at')
    search_fields = ('user__username', 'farm_name', 'address')
