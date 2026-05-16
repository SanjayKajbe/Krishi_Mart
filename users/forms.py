# from django import forms
# from django.contrib.auth.forms import UserCreationForm
# from .models import CustomUser


# class CustomUserRegisterForm(UserCreationForm):
#     email = forms.EmailField(required=True)

#     class Meta:
#         model = CustomUser
#         fields = ['username', 'email', 'password1', 'password2']



# from django import forms
# from django.contrib.auth.models import User
# from django.contrib.auth.forms import UserCreationForm


# class RegisterForm(UserCreationForm):
#     email = forms.EmailField(required=True)

#     class Meta:
#         model = User
#         fields = ['username', 'email', 'password1', 'password2']

from django import forms
from django.contrib.auth.forms import UserCreationForm
from .models import CustomUser


class CustomUserRegisterForm(UserCreationForm):
    email = forms.EmailField(required=True, help_text="")
    first_name = forms.CharField(max_length=30, required=True, label="First Name")
    last_name = forms.CharField(max_length=30, required=True, label="Last Name")

    class Meta:
        model = CustomUser
        fields = ['first_name', 'last_name', 'username', 'email', 'password1', 'password2']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['password1'].widget.attrs.update({
            'autocomplete': 'new-password',
            'placeholder': 'Enter password (min 8 characters)',
        })
        self.fields['password2'].widget.attrs.update({
            'autocomplete': 'new-password',
            'placeholder': 'Confirm password',
        })
        self.fields['username'].widget.attrs.update({
            'autocomplete': 'username',
        })
        self.fields['email'].widget.attrs.update({
            'autocomplete': 'email',
        })

from django import forms
from .models import ShopProduct, CustomUser

class ShopProductForm(forms.ModelForm):

    class Meta:
        model = ShopProduct
        fields = [
            'category',
            'price',
            'discount_price',
            'unit',
            'image',
            'description',
            'producer_name',
            'origin',
            'farming_method'
        ]

class CustomerProfileForm(forms.ModelForm):
    class Meta:
        model = CustomUser
        fields = ['first_name', 'last_name', 'email', 'phone', 'address', 'profile_picture']
        widgets = {
            'address': forms.Textarea(attrs={'rows': 3}),
        }

from .models import FarmerProfile

class FarmerProfileForm(forms.ModelForm):
    class Meta:
        model = FarmerProfile
        fields = [
            'farm_name', 'address', 'total_area', 'crop_cycle',
            'agriculture_method', 'bio', 'farm_photo', 'profile_image'
        ]
        widgets = {
            'bio': forms.Textarea(attrs={'rows': 8, 'placeholder': 'Tell your farming story...'}),
            'address': forms.Textarea(attrs={'rows': 2}),
        }
