from decimal import Decimal
from django import forms
from django.utils import timezone
from .models import Listing, User, ProductImage, Report, Delivery


class CreateListingForm(forms.ModelForm):
    class Meta:
        model = Listing
        fields = [
            'title', 
            'description', 
            'starting_bid',
            'reserve_price',
            'buy_now_price',
            'min_increment',
            'deposit_percentage',
            'image',
            'video_url',
            'category', 
            'end_time',
            'seller_name', 
            'phone_number',
            'is_auto_gallery',
            'gallery_name',
            'gallery_tag',
            'vehicle_year',
            'vehicle_mileage',
            'vin_code',
            'inspection_report',
            'highlights',
            'known_flaws',
        ]
        widgets = {
            'title': forms.TextInput(attrs={
                'placeholder': 'Məs: Apple iPhone 15 Pro Max 256GB',
                'class': 'form-control',
                'required': True
            }),
            'description': forms.Textarea(attrs={
                'placeholder': 'Məhsulun vəziyyəti, xüsusiyyətləri, komplektasiyası haqqında ətraflı məlumat...',
                'class': 'form-control',
                'rows': 4,
                'required': True
            }),
            'starting_bid': forms.NumberInput(attrs={
                'placeholder': '0.00',
                'class': 'form-control',
                'step': '0.50',
                'min': '0.50',
                'required': True
            }),
            'buy_now_price': forms.NumberInput(attrs={
                'placeholder': 'İstəyə görə (məs: 1500.00)',
                'class': 'form-control',
                'step': '1.00',
                'min': '1.00'
            }),
            'reserve_price': forms.NumberInput(attrs={
                'placeholder': 'Gizli min. qiymət (boş = Rezervsiz)',
                'class': 'form-control',
                'step': '1.00',
                'min': '1.00'
            }),
            'min_increment': forms.NumberInput(attrs={
                'placeholder': '1.00',
                'class': 'form-control',
                'step': '0.50',
                'min': '0.50',
                'value': '1.00',
                'required': True
            }),
            'deposit_percentage': forms.Select(attrs={
                'class': 'form-select',
            }),
            'image': forms.ClearableFileInput(attrs={
                'class': 'form-control',
                'accept': 'image/*'
            }),
            'video_url': forms.URLInput(attrs={
                'placeholder': 'https://www.youtube.com/watch?v=... (İstəyə görə)',
                'class': 'form-control'
            }),
            'category': forms.Select(attrs={
                'class': 'form-select',
                'required': True
            }),
            'end_time': forms.DateTimeInput(attrs={
                'type': 'datetime-local',
                'class': 'form-control',
                'required': True
            }),
            'seller_name': forms.TextInput(attrs={
                'placeholder': 'Adınız və ya Mağaza adı',
                'class': 'form-control'
            }),
            'phone_number': forms.TextInput(attrs={
                'placeholder': '+994 50 123 45 67',
                'class': 'form-control'
            }),
            'is_auto_gallery': forms.CheckboxInput(attrs={
                'class': 'form-check-input'
            }),
            'gallery_name': forms.TextInput(attrs={
                'placeholder': 'Məs: Baku Auto Gallery / Porsche Center Baku',
                'class': 'form-control'
            }),
            'gallery_tag': forms.Select(attrs={
                'class': 'form-select'
            }),
            'vehicle_year': forms.NumberInput(attrs={
                'placeholder': '2025',
                'class': 'form-control',
                'min': '1950',
                'max': '2030'
            }),
            'vehicle_mileage': forms.TextInput(attrs={
                'placeholder': 'Məs: 0 km (Yeni) və ya 12,000 km',
                'class': 'form-control'
            }),
            'vin_code': forms.TextInput(attrs={
                'placeholder': 'Məs: WBA53BJ09PWX12345',
                'class': 'form-control text-uppercase'
            }),
            'inspection_report': forms.Textarea(attrs={
                'placeholder': 'Mühərrik, boya, yürüş və texniki yoxlanış qeydləri...',
                'class': 'form-control',
                'rows': 2
            }),
            'highlights': forms.Textarea(attrs={
                'placeholder': 'Məs: 2 ədəd açar, rəsmi servis kitabçası, 1 il zəmanət...',
                'class': 'form-control',
                'rows': 2
            }),
            'known_flaws': forms.Textarea(attrs={
                'placeholder': 'Məs: Sağ ön bamperdə kiçik cızıq var (yoxdursa "Qüsur yoxdur" yazın)',
                'class': 'form-control',
                'rows': 2
            }),
        }
        labels = {
            'title': 'Məhsulun Başlığı',
            'description': 'Məhsul Haqqında Təsvir',
            'starting_bid': 'Başlanğıc Qiymət (₼ AZN)',
            'buy_now_price': 'İndi Al Qiyməti — Buy It Now (₼ AZN, İstəyə görə)',
            'reserve_price': 'Gizli Minimum Qiymət — Reserve Price (Boş = Rezervsiz)',
            'min_increment': 'Minimum Artım Addımı (₼ AZN - BR-4)',
            'deposit_percentage': 'Tələb Olunan Beh / Depozit Faizi (%)',
            'image': 'Əsas Şəkil',
            'video_url': 'YouTube Baxış Videosu (İstəyə görə)',
            'category': 'Kateqoriya',
            'end_time': 'Hərracın Dəqiq Bitmə Vaxtı (BR-5, BR-6)',
            'seller_name': 'Satıcının Adı',
            'phone_number': 'Əlaqə Nömrəsi / WhatsApp',
            'is_auto_gallery': 'Avto Qalereya / Rəsmi Diler bölməsində göstər',
            'gallery_name': 'Avto Qalereya / Şirkət Adı',
            'gallery_tag': 'Qalereya Xüsusi Etiketi (Son 1 ədəd / Limitli)',
            'vehicle_year': 'Avtomobilin Buraxılış İli',
            'vehicle_mileage': 'Yürüş (km)',
            'vin_code': 'VIN Kod (Avtomobil yoxlanışı)',
            'inspection_report': 'Texniki Ekspertiza Qeydi',
            'highlights': 'Üstünlüklər və Komplektasiya (Highlights)',
            'known_flaws': 'Bilinən Qüsurlar (Known Flaws)',
        }

    def clean_starting_bid(self):
        starting_bid = self.cleaned_data.get('starting_bid')
        if starting_bid and starting_bid <= 0:
            raise forms.ValidationError("Başlanğıc qiymət 0-dan böyük olmalıdır (BR-3).")
        return starting_bid

    def clean_min_increment(self):
        min_increment = self.cleaned_data.get('min_increment')
        if min_increment and min_increment <= 0:
            raise forms.ValidationError("Minimum artım addımı 0-dan böyük olmalıdır (BR-4).")
        return min_increment

    def clean_end_time(self):
        end_time = self.cleaned_data.get('end_time')
        if end_time and end_time <= timezone.now():
            raise forms.ValidationError("Hərracın bitmə vaxtı gələcək bir tarix və saat olmalıdır (BR-5).")
        return end_time


class UserProfileForm(forms.ModelForm):
    class Meta:
        model = User
        fields = [
            'avatar', 'bio', 'cover_theme', 'instagram_url', 'whatsapp_number',
            'first_name', 'last_name', 'email', 'phone',
            'fin_code', 'id_card_number', 'birth_date',
            'city', 'address', 'postal_code'
        ]
        widgets = {
            'avatar': forms.ClearableFileInput(attrs={'class': 'form-control form-control-sm', 'accept': 'image/*'}),
            'bio': forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'Özünüz, mağazanız və ya avto qalereyanız haqqında qısa məlumat...'}),
            'cover_theme': forms.Select(attrs={'class': 'form-select'}),
            'instagram_url': forms.URLInput(attrs={'class': 'form-control', 'placeholder': 'https://instagram.com/hesabiniz'}),
            'whatsapp_number': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '+994 50 123 45 67'}),
            'first_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Adınız'}),
            'last_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Soyadınız'}),
            'email': forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'elektron@poct.az'}),
            'phone': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '+994 50 123 45 67'}),
            'fin_code': forms.TextInput(attrs={'class': 'form-control text-uppercase', 'placeholder': 'Məs: 7ABC123', 'maxlength': '7'}),
            'id_card_number': forms.TextInput(attrs={'class': 'form-control text-uppercase', 'placeholder': 'Məs: AZE12345678'}),
            'birth_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'city': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Bakı, Sumqayıt, Gəncə...'}),
            'address': forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'Rayon, küçə, bina, mənzil'}),
            'postal_code': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'AZ1000'}),
        }
        labels = {
            'avatar': 'Profil Şəkli (Avatar)',
            'bio': 'Haqqında (Bio)',
            'cover_theme': 'Profil Banner Rəngi',
            'instagram_url': 'Instagram Linki',
            'whatsapp_number': 'WhatsApp Nömrəsi',
            'first_name': 'Ad',
            'last_name': 'Soyad',
            'email': 'E-poçt Ünvanı',
            'phone': 'Əlaqə Nömrəsi',
            'fin_code': 'Ş/V FİN Kodu (7 simvol)',
            'id_card_number': 'Şəxsiyyət Vəsiqəsinin Seriya və Nömrəsi',
            'birth_date': 'Doğum Tarixi',
            'city': 'Şəhər / Rayon',
            'address': 'Dəqiq Çatdırılma Ünvanı',
            'postal_code': 'Poçt İndeksi',
        }


class CheckoutOrderForm(forms.Form):
    delivery_method = forms.ChoiceField(
        choices=Delivery.DELIVERY_METHOD_CHOICES,
        initial='CITY_COURIER',
        label="Çatdırılma Üsulu (Kuryer / Karqo)",
        widget=forms.RadioSelect(attrs={'class': 'form-check-input delivery-method-radio'})
    )
    delivery_name = forms.CharField(
        max_length=128, 
        label="Qəbul Edən Şəxsin Adı və Soyadı",
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ad və Soyad', 'required': True})
    )
    delivery_phone = forms.CharField(
        max_length=20, 
        label="Əlaqə Nömrəsi",
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': '+994 50 123 45 67', 'required': True})
    )
    delivery_city = forms.CharField(
        max_length=64, 
        label="Şəhər / Rayon",
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Bakı, Sumqayıt...', 'required': True})
    )
    delivery_address = forms.CharField(
        label="Dəqiq Çatdırılma Ünvanı",
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'Küçə, bina, blok, mənzil', 'required': True})
    )
    delivery_notes = forms.CharField(
        required=False,
        label="Kuryer Üçün Xüsusi Qeyd (İstəyə görə)",
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'Məs: Saat 18:00-dan sonra çatdırılsın'})
    )


class DeliveryUpdateForm(forms.ModelForm):
    class Meta:
        model = Delivery
        fields = [
            'status', 'carrier', 'courier_name', 'courier_phone',
            'tracking_code', 'estimated_delivery_date', 'hub_notes'
        ]
        widgets = {
            'status': forms.Select(attrs={'class': 'form-select form-select-sm'}),
            'carrier': forms.Select(attrs={'class': 'form-select form-select-sm'}),
            'courier_name': forms.TextInput(attrs={'class': 'form-control form-control-sm', 'placeholder': 'Məs: Rəşad Məmmədov'}),
            'courier_phone': forms.TextInput(attrs={'class': 'form-control form-control-sm', 'placeholder': '+994 50 000 00 00'}),
            'tracking_code': forms.TextInput(attrs={'class': 'form-control form-control-sm', 'placeholder': 'Boş buraxsanız avtomatik yaradılar'}),
            'estimated_delivery_date': forms.DateInput(attrs={'class': 'form-control form-control-sm', 'type': 'date'}),
            'hub_notes': forms.Textarea(attrs={'class': 'form-control form-control-sm', 'rows': 2, 'placeholder': 'Anbar yoxlanışı / kuryer qeydi...'}),
        }


class WalletDepositForm(forms.Form):
    amount = forms.DecimalField(
        max_digits=10, 
        decimal_places=2, 
        min_value=Decimal('1.00'), 
        label="Artırılacaq Məbləğ (₼ AZN)",
        widget=forms.NumberInput(attrs={'class': 'form-control form-control-lg fw-bold', 'placeholder': '0.00', 'step': '1.00', 'required': True})
    )
    card_number = forms.CharField(
        max_length=19, 
        label="Bank Kartının Nömrəsi",
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': '0000 0000 0000 0000', 'maxlength': '19', 'required': True})
    )
    card_expiry = forms.CharField(
        max_length=5, 
        label="Bitmə Tarixi (AA/İL)",
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': '12/28', 'maxlength': '5', 'required': True})
    )
    card_cvv = forms.CharField(
        max_length=4, 
        label="CVV / CVC",
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': '•••', 'maxlength': '4', 'required': True})
    )
    card_holder = forms.CharField(
        max_length=64, 
        label="Kart Sahibinin Adı və Soyadı",
        widget=forms.TextInput(attrs={'class': 'form-control text-uppercase', 'placeholder': 'ALI ALIYEV', 'required': True})
    )


class WalletWithdrawForm(forms.Form):
    amount = forms.DecimalField(
        max_digits=10, 
        decimal_places=2, 
        min_value=Decimal('5.00'), 
        label="Çıxarılacaq Məbləğ (₼ AZN)",
        widget=forms.NumberInput(attrs={'class': 'form-control', 'placeholder': '0.00', 'step': '1.00', 'required': True})
    )
    card_number = forms.CharField(
        max_length=19, 
        label="Köçürüləcək Bank Kartı",
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': '0000 0000 0000 0000', 'maxlength': '19', 'required': True})
    )
    full_name = forms.CharField(
        max_length=64, 
        label="Kart Sahibinin Adı və Soyadı",
        widget=forms.TextInput(attrs={'class': 'form-control text-uppercase', 'placeholder': 'ALI ALIYEV', 'required': True})
    )


class ReportForm(forms.ModelForm):
    class Meta:
        model = Report
        fields = ['report_type', 'title', 'description', 'screenshot', 'reporter_email', 'listing']
        widgets = {
            'report_type': forms.Select(attrs={'class': 'form-select', 'required': True}),
            'title': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Xətanın və ya problemin qısa başlığı', 'required': True}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 4, 'placeholder': 'Xətanı və ya şikayəti ətraflı təsvir edin. Harada baş verdi, necə təkrarlamaq olar?', 'required': True}),
            'reporter_email': forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'Əlaqə üçün e-poçtunuz'}),
            'screenshot': forms.ClearableFileInput(attrs={'class': 'form-control', 'accept': 'image/*'}),
            'listing': forms.HiddenInput(),
        }
        labels = {
            'report_type': 'Xətanın / Şikayətin Növü',
            'title': 'Başlıq',
            'description': 'Ətraflı Məlumat',
            'reporter_email': 'Əlaqə E-poçtu',
            'screenshot': 'Ekran Görüntüsü (Skrinşot)',
        }
