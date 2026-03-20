from django import forms
from django.contrib.auth.models import User
from .models import Shop, Product, Review, Category


class SellerRegistrationForm(forms.Form):
    shop_name = forms.CharField(max_length=200, widget=forms.TextInput(attrs={
        'class': 'form-input', 'placeholder': 'e.g. Spice Corner'
    }))
    owner_name = forms.CharField(max_length=200, widget=forms.TextInput(attrs={
        'class': 'form-input', 'placeholder': 'Full Name'
    }))
    phone = forms.CharField(max_length=15, widget=forms.TextInput(attrs={
        'class': 'form-input', 'placeholder': '10-digit mobile number'
    }))
    email = forms.EmailField(widget=forms.EmailInput(attrs={
        'class': 'form-input', 'placeholder': 'your@email.com'
    }))
    password = forms.CharField(widget=forms.PasswordInput(attrs={
        'class': 'form-input', 'placeholder': 'Min 8 characters'
    }))
    confirm_password = forms.CharField(widget=forms.PasswordInput(attrs={
        'class': 'form-input', 'placeholder': 'Repeat password'
    }))
    upi_id = forms.CharField(max_length=100, widget=forms.TextInput(attrs={
        'class': 'form-input', 'placeholder': 'e.g. yourname@upi'
    }))
    description = forms.CharField(required=False, widget=forms.Textarea(attrs={
        'class': 'form-input', 'rows': 3, 'placeholder': 'Brief description of your shop'
    }))

    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get('password')
        confirm_password = cleaned_data.get('confirm_password')
        email = cleaned_data.get('email')

        if password and confirm_password and password != confirm_password:
            raise forms.ValidationError("Passwords do not match.")

        if email and User.objects.filter(email=email).exists():
            raise forms.ValidationError("An account with this email already exists.")

        return cleaned_data


class SellerLoginForm(forms.Form):
    email = forms.EmailField(widget=forms.EmailInput(attrs={
        'class': 'form-input', 'placeholder': 'Registered email'
    }))
    password = forms.CharField(widget=forms.PasswordInput(attrs={
        'class': 'form-input', 'placeholder': 'Your password'
    }))


class ProductForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = ['name', 'description', 'price', 'image', 'category', 'is_available', 'is_veg']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Product name'}),
            'description': forms.Textarea(attrs={'class': 'form-input', 'rows': 2}),
            'price': forms.NumberInput(attrs={'class': 'form-input', 'step': '0.01', 'min': '0'}),
            'image': forms.FileInput(attrs={'class': 'form-input'}),
        }

    def __init__(self, *args, shop=None, **kwargs):
        super().__init__(*args, **kwargs)
        if shop:
            self.fields['category'].queryset = Category.objects.filter(shop=shop)
        self.fields['category'].required = False
        self.fields['category'].widget.attrs['class'] = 'form-input'


class ReviewForm(forms.ModelForm):
    class Meta:
        model = Review
        fields = ['customer_name', 'customer_email', 'rating', 'comment']
        widgets = {
            'customer_name': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Your name'}),
            'customer_email': forms.EmailInput(attrs={'class': 'form-input', 'placeholder': 'your@email.com'}),
            'rating': forms.RadioSelect(),
            'comment': forms.Textarea(attrs={'class': 'form-input', 'rows': 3, 'placeholder': 'Share your experience...'}),
        }


class CheckoutForm(forms.Form):
    customer_name = forms.CharField(max_length=200, widget=forms.TextInput(attrs={
        'class': 'form-input', 'placeholder': 'Your full name'
    }))
    customer_email = forms.EmailField(widget=forms.EmailInput(attrs={
        'class': 'form-input', 'placeholder': 'your@email.com'
    }))
    customer_phone = forms.CharField(max_length=15, widget=forms.TextInput(attrs={
        'class': 'form-input', 'placeholder': '10-digit mobile number'
    }))
    notes = forms.CharField(required=False, widget=forms.Textarea(attrs={
        'class': 'form-input', 'rows': 2, 'placeholder': 'Special instructions (optional)'
    }))
    payment_method = forms.ChoiceField(choices=[
        ('upi', 'UPI (Google Pay / PhonePe / Paytm)'),
        ('razorpay', 'Online Payment (Card / Net Banking / Wallet)'),
    ], widget=forms.RadioSelect())


class ShopProfileForm(forms.ModelForm):
    class Meta:
        model = Shop
        fields = ['shop_name', 'owner_name', 'phone', 'upi_id', 'description', 'logo', 'is_open']
        widgets = {
            'shop_name': forms.TextInput(attrs={'class': 'form-input'}),
            'owner_name': forms.TextInput(attrs={'class': 'form-input'}),
            'phone': forms.TextInput(attrs={'class': 'form-input'}),
            'upi_id': forms.TextInput(attrs={'class': 'form-input'}),
            'description': forms.Textarea(attrs={'class': 'form-input', 'rows': 3}),
            'logo': forms.FileInput(attrs={'class': 'form-input'}),
        }
