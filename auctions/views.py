from decimal import Decimal
from django.contrib.auth import authenticate, login, logout
from django.db import IntegrityError, models, transaction
from django.db.models import Q, Prefetch, Count, Sum
from django.http import HttpResponse, HttpResponseRedirect, JsonResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.utils import timezone

from .models import User, Listing, Comment, Watchlist, Bid, Notification, Follow, ProductImage, AuctionResult, Delivery, Report, WalletTransaction, AutoBid, Review, DirectMessage, ListingPresence
from .forms import CreateListingForm, UserProfileForm, ReportForm, WalletDepositForm, WalletWithdrawForm, CheckoutOrderForm, DeliveryUpdateForm


_last_expiration_check = None


def close_expired_auctions():
    """Vaxtı bitmiş aktiv hərracları tapır və avtomatik qalibi təyin edib bağlayır (BR-7, BR-9)."""
    global _last_expiration_check
    now = timezone.now()
    if _last_expiration_check and (now - _last_expiration_check).total_seconds() < 20:
        return
    _last_expiration_check = now

    expired = Listing.objects.filter(is_active=True, end_time__isnull=False, end_time__lte=now)
    for item in expired:
        item.check_and_update_status()


# ==============================================================================
# ANA SƏHİFƏ: AXTARIŞ, SÜZGƏC VƏ ÇEŞİDLƏMƏ (FT-5, BR-7)
# ==============================================================================
def index(request):
    close_expired_auctions()

    # Yalnız aktiv hərraclar
    queryset = Listing.objects.filter(is_active=True)

    # 1. Açar sözlə axtarış (Başlıq və ya təsvir üzrə)
    query = request.GET.get('q', '').strip()
    if query:
        queryset = queryset.filter(Q(title__icontains=query) | Q(description__icontains=query))

    # 2. Kateqoriya üzrə süzgəc
    category = request.GET.get('category', '').strip()
    if category:
        queryset = queryset.filter(category=category)

    # 3. Qiymət aralığı üzrə süzgəc (Min / Max AZN)
    min_price = request.GET.get('min_price', '').strip()
    if min_price:
        try:
            queryset = queryset.filter(starting_bid__gte=Decimal(min_price))
        except Exception:
            pass

    max_price = request.GET.get('max_price', '').strip()
    if max_price:
        try:
            queryset = queryset.filter(starting_bid__lte=Decimal(max_price))
        except Exception:
            pass

    # 4. Sıralama (Sort — VIP elanlar həmişə önə çıxır)
    sort = request.GET.get('sort', 'newest')
    if sort == 'ending_soon':
        queryset = queryset.order_by('-is_vip', 'end_time')
    elif sort == 'price_asc':
        queryset = queryset.order_by('-is_vip', 'starting_bid')
    elif sort == 'price_desc':
        queryset = queryset.order_by('-is_vip', '-starting_bid')
    else:
        queryset = queryset.order_by('-is_vip', '-created_at')

    # N+1 optimizasiyası: Satıcı və təklifləri bulk preload edirik
    queryset = queryset.select_related('creator').prefetch_related(
        Prefetch('bids', queryset=Bid.objects.order_by('-amount'))
    )

    watchlist_count = 0
    if request.user.is_authenticated:
        watchlist_count = Watchlist.objects.filter(user=request.user, is_unread=True).count()

    return render(request, "auctions/index.html", {
        "listings": queryset,
        "watchlist_count": watchlist_count,
        "query": query,
        "selected_category": category,
        "min_price": min_price,
        "max_price": max_price,
        "sort": sort,
        "categories": Listing.CATEGORY_CHOICES,
    })


# ==============================================================================
# GİRİŞ VƏ QEYDİYYAT (FT-1, FT-2, ROLLLAR)
# ==============================================================================
def login_view(request):
    if request.user.is_authenticated:
        return redirect("index")

    if request.method == "POST":
        from django.core.cache import cache

        identifier = request.POST.get("username", "").strip()
        password = request.POST.get("password", "")

        # Brute-Force müdafiəsi: 5 yanlış cəhddən sonra 10 dəqiqə blokla
        xff = request.META.get("HTTP_X_FORWARDED_FOR", "")
        client_ip = (xff.split(",")[0].strip() if xff else request.META.get("REMOTE_ADDR", "unknown"))
        rate_key = f"login_fail:{client_ip}:{identifier.lower()[:64]}"
        fail_count = cache.get(rate_key, 0)
        if fail_count >= 5:
            return render(request, "auctions/login.html", {
                "message": "Çox sayda yanlış şifrə cəhdi! Təhlükəsizlik məqsədilə giriş 10 dəqiqəlik məhdudlaşdırıldı."
            })

        # FT-2: E-poçt və ya istifadəçi adı ilə giriş
        username = identifier
        if "@" in identifier:
            matched_user = User.objects.filter(email__iexact=identifier).first()
            if matched_user:
                username = matched_user.username

        user = authenticate(request, username=username, password=password)

        if user is not None:
            # İstifadəçinin bloklanıb-bloklanmadığı yoxlanılır (Problem 4, FT-7)
            if user.is_blocked:
                return render(request, "auctions/login.html", {
                    "message": "Hesabınız sistem inzibatçısı tərəfindən bloklanmışdır. Ətraflı məlumat üçün əlaqə saxlayın."
                })

            cache.delete(rate_key)
            login(request, user)
            messages.success(request, f"Xoş gəldiniz, {user.username}!")
            return HttpResponseRedirect(reverse("index"))
        else:
            new_count = fail_count + 1
            cache.set(rate_key, new_count, timeout=600)
            remaining = max(0, 5 - new_count)
            if remaining == 0:
                msg = "5 dəfə yanlış şifrə daxil edildi. Təhlükəsizlik məqsədilə giriş 10 dəqiqəlik bloklandı."
            else:
                msg = f"İstifadəçi adı/e-poçt və ya şifrə yanlışdır. (Qalan cəhd: {remaining})"
            return render(request, "auctions/login.html", {
                "message": msg
            })
    else:
        return render(request, "auctions/login.html")


def logout_view(request):
    logout(request)
    messages.info(request, "Sistemdən uğurla çıxdınız.")
    return HttpResponseRedirect(reverse("index"))


def register(request):
    if request.user.is_authenticated:
        return redirect("index")

    if request.method == "POST":
        username = request.POST.get("username", "").strip()
        email = request.POST.get("email", "").strip()
        phone = request.POST.get("phone", "").strip()
        role = request.POST.get("role", "BUYER").upper()
        password = request.POST.get("password", "")
        confirmation = request.POST.get("confirmation", "")
        terms_confirmed = request.POST.get("terms_confirmed")

        # İstifadəçi Müqaviləsi və Hərrac Qaydalarının Təsdiqlənməsi
        if not terms_confirmed:
            return render(request, "auctions/register.html", {
                "message": "Hesab yaratmaq üçün İstifadəçi Razılaşması, Açıq Hərrac Qaydaları və Maliyyə Öhdəlikləri şərtlərini təsdiq etməlisiniz."
            })

        if password != confirmation:
            return render(request, "auctions/register.html", {
                "message": "Daxil edilən şifrələr bir-biri ilə uyğun gəlmir."
            })

        if User.objects.filter(username__iexact=username).exists():
            return render(request, "auctions/register.html", {
                "message": "Bu istifadəçi adı artıq götürülüb."
            })

        if User.objects.filter(email__iexact=email).exists():
            return render(request, "auctions/register.html", {
                "message": "Bu e-poçt ünvanı ilə artıq qeydiyyat mövcuddur (BR-1)."
            })

        if role not in ['BUYER', 'SELLER']:
            role = 'BUYER'

        try:
            user = User.objects.create_user(
                username=username, 
                email=email, 
                password=password,
                role=role,
                phone=phone,
                deposit_balance=Decimal('500.00'),  # İlkin təsdiq balansı
                reputation_score=Decimal('100.00'),
                terms_accepted=True,
                terms_accepted_at=timezone.now()
            )
            user.save()
        except IntegrityError:
            return render(request, "auctions/register.html", {
                "message": "Qeydiyyat zamanı xəta baş verdi. Zəhmət olmasa yenidən yoxlayın."
            })

        from .emails import send_welcome_email
        send_welcome_email(user, request=request, auth_method="register", async_send=True)

        login(request, user)
        messages.success(request, f"Qeydiyyatınız uğurla tamamlandı! Rolunuz: {user.get_role_display()}")
        return HttpResponseRedirect(reverse("index"))
    else:
        return render(request, "auctions/register.html")


def google_oauth_login(request):
    """Rəsmi Google OAuth 2.0 giriş ekranına yönləndirir."""
    import os
    import secrets
    from urllib.parse import urlencode

    client_id = os.environ.get("GOOGLE_CLIENT_ID", "").strip()
    if not client_id:
        messages.error(request, "Google OAuth açarları (GOOGLE_CLIENT_ID) hələ serverə əlavə edilməyib.")
        return redirect("login")

    state = secrets.token_urlsafe(24)
    request.session["google_oauth_state"] = state

    redirect_uri = request.build_absolute_uri(reverse("google_oauth_callback"))
    if "onrender.com" in redirect_uri and redirect_uri.startswith("http://"):
        redirect_uri = redirect_uri.replace("http://", "https://", 1)

    params = {
        "client_id": client_id,
        "redirect_uri": redirect_uri,
        "response_type": "code",
        "scope": "openid email profile",
        "state": state,
        "prompt": "select_account",
    }
    return redirect("https://accounts.google.com/o/oauth2/v2/auth?" + urlencode(params))


def google_oauth_callback(request):
    """Google OAuth 2.0 callback: kodu token-ə çevirir, istifadəçini yaradır/daxil edir."""
    import json
    import os
    import re
    import secrets
    from urllib.parse import urlencode
    from urllib.request import Request, urlopen

    error = request.GET.get("error")
    if error:
        messages.error(request, "Google ilə giriş ləğv edildi.")
        return redirect("login")

    state = request.GET.get("state")
    expected_state = request.session.pop("google_oauth_state", None)
    if not state or state != expected_state:
        messages.error(request, "Təhlükəsizlik təsdiqi (OAuth state) uyğun gəlmədi. Yenidən cəhd edin.")
        return redirect("login")

    code = request.GET.get("code")
    client_id = os.environ.get("GOOGLE_CLIENT_ID", "").strip()
    client_secret = os.environ.get("GOOGLE_CLIENT_SECRET", "").strip()
    if not code or not client_id or not client_secret:
        messages.error(request, "Google OAuth konfiqurasiyası natamamdır.")
        return redirect("login")

    redirect_uri = request.build_absolute_uri(reverse("google_oauth_callback"))
    if "onrender.com" in redirect_uri and redirect_uri.startswith("http://"):
        redirect_uri = redirect_uri.replace("http://", "https://", 1)

    try:
        token_payload = urlencode({
            "code": code,
            "client_id": client_id,
            "client_secret": client_secret,
            "redirect_uri": redirect_uri,
            "grant_type": "authorization_code",
        }).encode("utf-8")
        token_req = Request(
            "https://oauth2.googleapis.com/token",
            data=token_payload,
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        )
        with urlopen(token_req, timeout=15) as resp:
            token_data = json.loads(resp.read().decode("utf-8"))

        access_token = token_data.get("access_token")
        if not access_token:
            raise ValueError("Access token alınmadı")

        userinfo_req = Request(
            "https://www.googleapis.com/oauth2/v2/userinfo",
            headers={"Authorization": f"Bearer {access_token}"},
        )
        with urlopen(userinfo_req, timeout=15) as resp:
            info = json.loads(resp.read().decode("utf-8"))
    except Exception:
        messages.error(request, "Google hesabı ilə əlaqə zamanı xəta baş verdi. Yenidən cəhd edin.")
        return redirect("login")

    email = (info.get("email") or "").strip().lower()
    if not email:
        messages.error(request, "Google hesabınızdan e-poçt ünvanı alına bilmədi.")
        return redirect("login")

    existing_user = User.objects.filter(email__iexact=email).first()
    if existing_user:
        if existing_user.is_blocked:
            messages.error(request, "Hesabınız administrator tərəfindən bloklanıb.")
            return redirect("login")
        login(request, existing_user)
        messages.success(request, f"Google hesabınızla uğurla daxil oldunuz, {existing_user.username}!")
        return redirect("index")

    base_username = re.sub(r'[^a-zA-Z0-9_]', '_', email.split('@')[0]).strip('_') or "google_user"
    username = base_username[:24]
    counter = 1
    while User.objects.filter(username__iexact=username).exists():
        username = f"{base_username[:20]}_{counter}"
        counter += 1

    user = User.objects.create_user(
        username=username,
        email=email,
        password=secrets.token_urlsafe(24),
        first_name=(info.get("given_name") or "")[:30],
        last_name=(info.get("family_name") or "")[:30],
        role="BUYER",
        deposit_balance=Decimal("500.00"),
        reputation_score=Decimal("100.00"),
        terms_accepted=True,
        terms_accepted_at=timezone.now(),
    )
    from .emails import send_welcome_email
    send_welcome_email(user, request=request, auth_method="google", async_send=True)

    login(request, user)
    messages.success(request, f"Google hesabınızla FireSale-də yeni hesab yaradıldı və daxil oldunuz! ({user.username})")
    return redirect("index")


@login_required
def welcome_email_preview(request):
    """Admin üçün Xoş Gəlmisiniz e-poçt şablonunun canlı önizləməsi."""
    if not (request.user.is_staff or request.user.is_superuser or getattr(request.user, "role", "") == "ADMIN"):
        return redirect("index")
    from .emails import build_welcome_email_context
    site_url = request.build_absolute_uri("/").rstrip("/")
    if "onrender.com" in site_url and site_url.startswith("http://"):
        site_url = site_url.replace("http://", "https://", 1)
    ctx = build_welcome_email_context(request.user, site_url=site_url, auth_method="google")
    return render(request, "auctions/emails/welcome_email.html", ctx)


def social_auth_view(request, provider):
    """Google (Gmail) və Apple (iOS) vasitəsilə sürətli giriş və avtomatik qeydiyyat."""
    if provider not in ['google', 'apple']:
        messages.error(request, "Dəstəklənməyən giriş üsulu.")
        return redirect("login")

    if request.method != "POST":
        return redirect("login")

    email = request.POST.get("email", "").strip().lower()
    full_name = request.POST.get("full_name", "").strip()
    role = request.POST.get("role", "BUYER").strip().upper()
    if role not in ['BUYER', 'SELLER']:
        role = 'BUYER'

    provider_label = "Google (Gmail)" if provider == "google" else "Apple (iOS)"

    if not email or "@" not in email:
        messages.error(request, f"{provider_label} ilə giriş üçün düzgün e-poçt ünvanı daxil edin.")
        return redirect("login")

    existing_user = User.objects.filter(email__iexact=email).first()
    if existing_user:
        if existing_user.is_blocked:
            messages.error(request, "Hesabınız administrator tərəfindən bloklanıb.")
            return redirect("login")
        login(request, existing_user)
        messages.success(request, f"{provider_label} ilə uğurla daxil oldunuz, {existing_user.username}!")
        return redirect("index")

    # Yeni hesab yaradılır
    import re
    import secrets
    base_username = re.sub(r'[^a-zA-Z0-9_]', '_', email.split('@')[0]).strip('_') or f"{provider}_user"
    username = base_username[:24]
    counter = 1
    while User.objects.filter(username__iexact=username).exists():
        username = f"{base_username[:20]}_{counter}"
        counter += 1

    first_name = ""
    last_name = ""
    if full_name:
        parts = full_name.split(None, 1)
        first_name = parts[0]
        last_name = parts[1] if len(parts) > 1 else ""

    random_pw = secrets.token_urlsafe(16)
    user = User.objects.create_user(
        username=username,
        email=email,
        password=random_pw,
        first_name=first_name,
        last_name=last_name,
        role=role,
        deposit_balance=Decimal('500.00'),
        reputation_score=Decimal('100.00'),
        terms_accepted=True,
        terms_accepted_at=timezone.now(),
    )
    login(request, user)
    messages.success(
        request,
        f"{provider_label} hesabınızla FireSale-də yeni hesab yaradıldı və daxil oldunuz! (İstifadəçi adı: {user.username})"
    )
    return redirect("index")


def set_language_view(request, lang_code):
    """Saytın dilini (AZ, EN, RU, TR) dəyişir və sessiya + cookie-də saxlayır."""
    from .translations import SUPPORTED_LANG_CODES
    if lang_code not in SUPPORTED_LANG_CODES:
        lang_code = 'az'
    request.session['site_lang'] = lang_code
    next_url = request.GET.get('next') or request.META.get('HTTP_REFERER') or reverse('index')
    response = redirect(next_url)
    response.set_cookie('firesale_lang', lang_code, max_age=365 * 24 * 60 * 60)
    return response


# ==============================================================================
# HƏRRAC ELANININ YARADILMASI (FT-3, BR-3, BR-4, BR-5, BR-6)
# ==============================================================================
@login_required
def create_listing(request):
    # Bloklanmış istifadəçi yoxlanışı
    if request.user.is_blocked:
        messages.error(request, "Hesabınız bloklandığı üçün yeni elan yerləşdirə bilməzsiniz.")
        return redirect("index")

    # Aylıq Abunəlik Paketi Limit Yoxlanışı (Pulsuz: 3, Ekonom: 10, Super: 20, Limitsiz: ∞)
    if not request.user.can_create_listing():
        limit = request.user.get_listing_limit()
        messages.warning(
            request,
            f"Cari paketiniz üzrə aktiv elan limitinə ({limit} elan) çatdınız. Daha çox elan yerləşdirmək üçün abunəlik paketinizi yüksəldin!"
        )
        return redirect("plans")

    if request.method == 'POST':
        form = CreateListingForm(request.POST, request.FILES)
        if form.is_valid():
            listing = form.save(commit=False)
            listing.creator = request.user
            listing.seller_name = listing.seller_name or request.user.get_full_name() or request.user.username
            listing.phone_number = listing.phone_number or request.user.phone

            # Elan yaradılarkən VIP Önə Çıxarma seçilibsə
            vip_days_key = request.POST.get('vip_days', '0')
            vip_packages = {
                '3': (3, Decimal('10.00')),
                '7': (7, Decimal('20.00')),
                '30': (30, Decimal('50.00')),
            }
            vip_activated_days = 0
            vip_price = Decimal('0.00')
            if vip_days_key in vip_packages:
                days, price = vip_packages[vip_days_key]
                if request.user.deposit_balance >= price:
                    request.user.deposit_balance -= price
                    request.user.save(update_fields=['deposit_balance'])
                    listing.is_vip = True
                    listing.vip_until = timezone.now() + timezone.timedelta(days=days)
                    vip_activated_days = days
                    vip_price = price
                else:
                    messages.warning(
                        request,
                        f"VIP reklam üçün cüzdanda kifayət qədər vəsait olmadığı üçün ({price} ₼) elan standart olaraq dərc edildi."
                    )

            listing.save()

            if vip_activated_days > 0:
                WalletTransaction.objects.create(
                    user=request.user,
                    transaction_type='VIP_PROMOTION',
                    amount=-vip_price,
                    balance_after=request.user.deposit_balance,
                    status='SUCCESS',
                    listing=listing,
                    description=f"'{listing.title}' elanı dərc edilərkən {vip_activated_days} günlük VIP önə çıxarıldı ({vip_price} ₼)"
                )

            # Əlavə şəkillər yüklənibsə ProductImage modelinə yazırıq (Çoxsaylı şəkil dəstəyi)
            extra_images = request.FILES.getlist('extra_images')
            for index, img_file in enumerate(extra_images, start=1):
                ProductImage.objects.create(
                    listing=listing,
                    image=img_file,
                    sort_order=index
                )

            # İzləyicilərə bildiriş göndəririk
            followers = request.user.follower_relations.select_related('follower').all()
            for f in followers:
                try:
                    Notification.objects.create(
                        recipient=f.follower,
                        sender=request.user,
                        notification_type='bid',
                        title="İzlədiyiniz satıcı yeni elan yerləşdirdi!",
                        message=f"{request.user.username} yeni '{listing.title}' hərracını başlatdı. Başlanğıc qiymət: {listing.starting_bid} ₼.",
                        listing=listing
                    )
                except Exception:
                    pass

            messages.success(request, f"'{listing.title}' hərrac elanı uğurla dərc edildi!")
            return redirect('listing', listing_id=listing.id)
    else:
        initial = {
            'seller_name': request.user.get_full_name() or request.user.username,
            'phone_number': request.user.phone,
        }
        if request.GET.get('type') == 'gallery':
            initial.update({
                'is_auto_gallery': True,
                'category': 'vehicles',
                'deposit_percentage': 10,
                'gallery_tag': 'LAST_UNIT',
            })
        form = CreateListingForm(initial=initial)

    return render(request, 'auctions/create_listing.html', {
        'form': form
    })


def process_auto_bids(product, exclude_user=None):
    """
    Aktiv hərracda qeydiyyatdan keçmiş Avtomatik Təklifləri (AutoBid) emal edir.
    Rəqiblər təklif verdikcə sistem istifadəçinin yerinə minimum addımla təklif qaldırır.
    """
    iterations = 0
    new_auto_bids = []

    while iterations < 20 and product.is_active and not product.has_expired:
        iterations += 1
        highest_bid = product.bids.order_by('-amount', 'created_at').first()
        current_amount = highest_bid.amount if highest_bid else product.starting_bid
        current_leader = highest_bid.bidder if highest_bid else None

        # Aktiv AutoBid-lər (hazırda lider olmayanlar)
        eligible_auto_bids = AutoBid.objects.filter(
            listing=product,
            is_active=True
        )
        if current_leader:
            eligible_auto_bids = eligible_auto_bids.exclude(user=current_leader)

        if exclude_user:
            eligible_auto_bids = eligible_auto_bids.exclude(user=exclude_user)

        # Ən yüksək limiti olan avtomatik təklif
        best_auto_bid = eligible_auto_bids.order_by('-max_amount').first()
        if not best_auto_bid:
            break

        next_bid_amount = product.next_minimum_bid
        if next_bid_amount > best_auto_bid.max_amount:
            best_auto_bid.is_active = False
            best_auto_bid.save(update_fields=['is_active'])
            try:
                Notification.objects.create(
                    recipient=best_auto_bid.user,
                    notification_type='outbid',
                    title=f"'{product.title}' üzrə avtomatik təklif limitiniz keçildi!",
                    message=f"Məhsulun cari qiyməti ({current_amount} ₼) sizin təyin etdiyiniz maksimum limiti ({best_auto_bid.max_amount} ₼) aşdı. Avtomatik təklif dayandırıldı.",
                    listing=product
                )
            except Exception:
                pass
            continue

        # Cüzdan balansı və Beh yoxlanışı
        req_deposit = product.get_required_deposit(next_bid_amount)
        avail = best_auto_bid.user.get_available_balance(exclude_listing_id=product.id)
        if req_deposit > avail:
            best_auto_bid.is_active = False
            best_auto_bid.save(update_fields=['is_active'])
            try:
                Notification.objects.create(
                    recipient=best_auto_bid.user,
                    notification_type='system',
                    title="Avtomatik təklif üçün cüzdan balansı çatmadı",
                    message=f"'{product.title}' elanına {next_bid_amount} ₼ təklif vermək üçün cüzdanınızda tələb olunan beh ({req_deposit} ₼) çatmadığı üçün avtomatik təklif dayandırıldı.",
                    listing=product
                )
            except Exception:
                pass
            continue

        # Təklifi icra edirik
        new_bid = Bid.objects.create(
            bidder=best_auto_bid.user,
            listing=product,
            amount=next_bid_amount
        )
        new_auto_bids.append(new_bid)

        # Anti-sniping yoxlanışı
        product.trigger_anti_sniping()

        # Bildirişlər
        if current_leader and current_leader != best_auto_bid.user:
            try:
                Notification.objects.create(
                    recipient=current_leader,
                    sender=best_auto_bid.user,
                    notification_type='outbid',
                    title=f"'{product.title}' üzrə təklifiniz keçildi!",
                    message=f"{best_auto_bid.user.username} avtomatik təklif (Proxy Bid) sistemi ilə {next_bid_amount} ₼ təklif verərək yeni lider oldu.",
                    listing=product
                )
            except Exception:
                pass

    return new_auto_bids


# ==============================================================================
# HƏRRAC DETALLARI VƏ TƏKLİF (BID) MEXANİZMİ (BR-2, BR-4, BR-7, BR-8)
# ==============================================================================
@login_required
def listing(request, listing_id):
    product = get_object_or_404(Listing.objects.select_related('creator', 'winner'), pk=listing_id)
    product.check_and_update_status()

    in_watchlist = Watchlist.objects.filter(user=request.user, listing=product).exists()
    all_bids = list(product.bids.select_related('bidder').all().order_by("-amount"))
    highest_bid = all_bids[0] if all_bids else None
    current_bid = highest_bid.amount if highest_bid else product.starting_bid
    next_min_bid = (highest_bid.amount + product.min_increment) if highest_bid else product.starting_bid

    if request.method == "POST":
        is_ajax = (request.headers.get('x-requested-with') == 'XMLHttpRequest' or 
                   request.headers.get('accept') == 'application/json' or 
                   request.POST.get('is_ajax') == '1')

        # Hərracı vaxtından əvvəl bağlamaq (yalnız satıcı və ya admin)
        if "close_auction" in request.POST:
            if (request.user == product.creator or request.user.is_admin_user) and product.is_active:
                product.is_active = False
                if highest_bid:
                    product.winner = highest_bid.bidder
                    AuctionResult.objects.get_or_create(
                        listing=product,
                        defaults={'winning_bid': highest_bid}
                    )
                    Notification.objects.create(
                        recipient=highest_bid.bidder,
                        sender=request.user,
                        notification_type='won',
                        title=f"Təbriklər! '{product.title}' hərracını qazandınız!",
                        message=f"Hərrac bağlandı və siz {highest_bid.amount} ₼ təklifinizlə qalib oldunuz.",
                        listing=product
                    )
                product.save()
                messages.success(request, "Hərrac tamamlandı və nəticə qeydə alındı!")
            else:
                messages.error(request, "Bu hərracı tamamlamaq üçün icazəniz yoxdur.")

        # Təklif təqdim etmək (BID)
        elif "bid_submit" in request.POST:

            # 1. İstifadəçi statusu yoxlanışı (Problem 4)
            if request.user.is_blocked:
                err = "Hesabınız bloklandığı üçün təklif verə bilməzsiniz."
                if is_ajax:
                    return JsonResponse({'success': False, 'error': err}, status=403)
                messages.error(request, err)
                return redirect("listing", listing_id=product.id)

            # 2. BR-7: Hərracın bitmə vaxtı və statusu
            if not product.is_active or product.has_expired:
                product.check_and_update_status()
                err = "BR-7 Xətası: Bu hərrac artıq başa çatıb. Yeni təklif qəbul olunmur."
                if is_ajax:
                    return JsonResponse({'success': False, 'error': err}, status=400)
                messages.error(request, err)
                return redirect("listing", listing_id=product.id)

            # 3. BR-2: Satıcı öz məhsuluna təklif verə bilməz
            if product.creator == request.user:
                err = "BR-2 Xətası: Satıcı öz çıxardığı məhsula təklif (bid) verə bilməz!"
                if is_ajax:
                    return JsonResponse({'success': False, 'error': err}, status=400)
                messages.error(request, err)
                return redirect("listing", listing_id=product.id)

            # 4. BR-8: Lider alıcı öz təklifinin üstünə ard-arda təklif verə bilməz
            if highest_bid and highest_bid.bidder == request.user:
                err = "BR-8 Xətası: Siz hazırda ən yüksək təkliflə lidersiniz! Ard-arda öz təklifinizi artıra bilməzsiniz."
                if is_ajax:
                    return JsonResponse({'success': False, 'error': err}, status=400)
                messages.warning(request, err)
                return redirect("listing", listing_id=product.id)

            try:
                bid_amount = Decimal(request.POST.get("bid", "0"))

                # 5. BR-4: Minimum artım addımı yoxlanışı
                if bid_amount < next_min_bid:
                    err = f"BR-4 Xətası: Təklifiniz ən azı {next_min_bid} ₼ (cari qiymət + minimum {product.min_increment} ₼ artım addımı) olmalıdır."
                    if is_ajax:
                        return JsonResponse({'success': False, 'error': err}, status=400)
                    messages.error(request, err)
                    return redirect("listing", listing_id=product.id)

                # 6. BR-10: Cüzdan Balansı və Beh/Maliyyə Təminatı (Escrow & Security Deposit Guard)
                required_deposit = product.get_required_deposit(bid_amount)
                active_commitment = request.user.get_active_bids_commitment(exclude_listing_id=product.id)
                available_balance = max(Decimal('0.00'), request.user.deposit_balance - active_commitment)

                if required_deposit > available_balance:
                    if active_commitment > Decimal('0.00'):
                        err = (
                            f"Maliyyə Təminatı Xətası (BR-10): {bid_amount} ₼ təklif üçün tələb olunan {product.deposit_percentage}% beh/təminat ({required_deposit} ₼) sərbəst cüzdan balansınızdan çoxdur! "
                            f"Cüzdanınız: {request.user.deposit_balance} ₼, digər aktiv hərraclarda saxlanılan beh: {active_commitment} ₼, "
                            f"mövcud sərbəst balansınız: {available_balance} ₼. "
                            f"Zəhmət olmasa cüzdanınızı artırın və ya digər hərraclarda təklifinizin keçilməsini gözləyin."
                        )
                    else:
                        err = (
                            f"Maliyyə Təminatı Xətası (BR-10): Tələb olunan {product.deposit_percentage}% beh/təminat məbləği ({required_deposit} ₼) cüzdan balansınızdan ({request.user.deposit_balance} ₼) çoxdur! "
                            f"Zəhmət olmasa təklif verməzdən əvvəl cüzdanınızı artırın."
                        )
                    if is_ajax:
                        return JsonResponse({
                            'success': False, 
                            'error': err,
                            'deposit_balance': str(request.user.deposit_balance),
                            'active_commitment': str(active_commitment),
                            'available_balance': str(available_balance)
                        }, status=400)
                    messages.error(request, err)
                    return redirect("listing", listing_id=product.id)

                # Əvvəlki lider alıcı (bildiriş üçün)
                previous_leader = highest_bid.bidder if highest_bid else None

                # Təklifin qeydə alınması
                new_bid = Bid.objects.create(bidder=request.user, listing=product, amount=bid_amount)
                success_msg = f"{bid_amount} ₼ məbləğində təklifiniz qəbul olundu və cari lider oldunuz!"

                # Anti-Sniping (BR-6) Yoxlanışı: Son 2 dəqiqədə təklif verilərsə vaxtı 2 dəqiqə uzadır
                anti_sniping_triggered = product.trigger_anti_sniping()
                if anti_sniping_triggered:
                    success_msg += " ⏳ Qeyd: Son 2 dəqiqədə təklif verildiyi üçün hərrac vaxtı ədalətli rəqabət naminə (Anti-Sniping) 2 dəqiqə uzadıldı!"

                # Rəqiblərin Avtomatik Təkliflərini (AutoBid / Proxy Bids) icra edirik
                process_auto_bids(product, exclude_user=request.user)

                # Satıcıya bildiriş
                try:
                    Notification.objects.create(
                        recipient=product.creator,
                        sender=request.user,
                        notification_type='bid',
                        title="Məhsulunuza yeni təklif gəldi!",
                        message=f"'{product.title}' elanınıza {request.user.username} tərəfindən {bid_amount} ₼ təklif verildi.",
                        listing=product
                    )
                except Exception:
                    pass

                # Əvvəlki liderə 'outbid' bildirişi
                if previous_leader and previous_leader != request.user:
                    try:
                        Notification.objects.create(
                            recipient=previous_leader,
                            sender=request.user,
                            notification_type='outbid',
                            title=f"'{product.title}' üzrə təklifiniz keçildi!",
                            message=f"{request.user.username} {bid_amount} ₼ təklif verərək yeni lider oldu.",
                            listing=product
                        )
                    except Exception:
                        pass

                if is_ajax:
                    return JsonResponse({
                        'success': True,
                        'message': success_msg,
                        'current_bid': str(product.current_bid),
                        'next_min_bid': str(product.next_minimum_bid),
                        'min_increment': str(product.min_increment),
                        'bids_count': product.bids.count(),
                        'anti_sniping_triggered': anti_sniping_triggered,
                        'new_end_time': product.end_time.strftime("%d %b %Y, %H:%M") if product.end_time else None,
                        'user_deposit_balance': str(request.user.deposit_balance),
                        'user_active_commitment': str(request.user.get_active_bids_commitment(exclude_listing_id=product.id)),
                        'user_available_balance': str(request.user.get_available_balance(exclude_listing_id=product.id)),
                        'new_bid': {
                            'id': new_bid.id,
                            'bidder': request.user.username,
                            'amount': str(new_bid.amount),
                            'time': new_bid.created_at.strftime("%d %b, %H:%M:%S")
                        }
                    })

                messages.success(request, success_msg)

            except Exception as e:
                err = f"Təklif qəbul edilmədi: {e}"
                if is_ajax:
                    return JsonResponse({'success': False, 'error': err}, status=400)
                messages.error(request, err)

        # Avtomatik Təklif / Maksimum Limit (Proxy / Auto Bidding)
        elif "auto_bid_submit" in request.POST:
            try:
                max_amount = Decimal(request.POST.get("max_amount", "0"))
                if max_amount < next_min_bid:
                    err = f"Maksimum limit ən azı cari minimum təklifdən ({next_min_bid} ₼) böyük olmalıdır."
                    if is_ajax:
                        return JsonResponse({'success': False, 'error': err}, status=400)
                    messages.error(request, err)
                    return redirect("listing", listing_id=product.id)

                req_dep = product.get_required_deposit(max_amount)
                avail = request.user.get_available_balance(exclude_listing_id=product.id)
                if req_dep > avail:
                    err = f"Təyin etdiyiniz {max_amount} ₼ maksimum limit üçün tələb olunan {product.deposit_percentage}% beh ({req_dep} ₼) sərbəst cüzdan balansınızdan ({avail} ₼) çoxdur."
                    if is_ajax:
                        return JsonResponse({'success': False, 'error': err}, status=400)
                    messages.error(request, err)
                    return redirect("listing", listing_id=product.id)

                AutoBid.objects.update_or_create(
                    user=request.user,
                    listing=product,
                    defaults={'max_amount': max_amount, 'is_active': True}
                )

                # Əgər istifadəçi hazırda lider deyilsə ilkin təklif verir
                highest_bid = product.bids.order_by('-amount').first()
                if not highest_bid or highest_bid.bidder != request.user:
                    Bid.objects.create(bidder=request.user, listing=product, amount=next_min_bid)
                    product.trigger_anti_sniping()

                # Digər avtomatik təkliflərlə rəqabət
                process_auto_bids(product)

                auto_msg = f"Avtomatik Təklif aktivləşdirildi! Maksimum limitiniz: {max_amount} ₼. Sistem sizin adınızdan addım-addım təklif verəcək."
                if is_ajax:
                    return JsonResponse({
                        'success': True,
                        'message': auto_msg,
                        'current_bid': str(product.current_bid),
                        'next_min_bid': str(product.next_minimum_bid),
                        'user_auto_bid_max': str(max_amount),
                    })
                messages.success(request, auto_msg)
                return redirect("listing", listing_id=product.id)

            except Exception as e:
                err = f"Avtomatik təklif təyin edilərkən xəta: {e}"
                if is_ajax:
                    return JsonResponse({'success': False, 'error': err}, status=400)
                messages.error(request, err)
                return redirect("listing", listing_id=product.id)

        # Avtomatik Təklifi Ləğv Etmək
        elif "cancel_auto_bid" in request.POST:
            AutoBid.objects.filter(user=request.user, listing=product).update(is_active=False)
            messages.info(request, "Avtomatik təklif limitiniz ləğv edildi.")
            return redirect("listing", listing_id=product.id)

        # Şərh yazmaq
        elif "comment_submit" in request.POST:
            content = request.POST.get("comment", "").strip()
            if content:
                Comment.objects.create(user=request.user, listing=product, content=content)
                messages.success(request, "Şərhiniz əlavə olundu!")

                if product.creator != request.user:
                    Notification.objects.create(
                        recipient=product.creator,
                        sender=request.user,
                        notification_type='comment',
                        title="Məhsulunuza yeni şərh gəldi!",
                        message=f"{request.user.username} '{product.title}' elanınıza şərh yazdı.",
                        listing=product
                    )
            else:
                messages.error(request, "Şərh mətni boş ola bilməz.")

        # İstək siyahısı (Watchlist)
        elif "watchlist_submit" in request.POST:
            if in_watchlist:
                Watchlist.objects.filter(user=request.user, listing=product).delete()
                messages.success(request, "İstək siyahısından çıxarıldı.")
            else:
                Watchlist.objects.create(user=request.user, listing=product)
                messages.success(request, "İstək siyahısına əlavə edildi!")
            request.session["watchlist_count"] = Watchlist.objects.filter(user=request.user, is_unread=True).count()

        return redirect("listing", listing_id=product.id)

    comments = product.comments.select_related('user').all().order_by("-created_at")
    bids = all_bids
    gallery_images = product.gallery_images.all()

    is_following_seller = False
    if request.user.is_authenticated and product.creator and product.creator != request.user:
        is_following_seller = Follow.objects.filter(follower=request.user, following=product.creator).exists()

    user_deposit_balance = Decimal('0.00')
    user_active_commitment = Decimal('0.00')
    user_available_balance = Decimal('0.00')
    user_auto_bid = None
    if request.user.is_authenticated:
        user_deposit_balance = request.user.deposit_balance
        user_active_commitment = request.user.get_active_bids_commitment(exclude_listing_id=product.id)
        user_available_balance = request.user.get_available_balance(exclude_listing_id=product.id)
        user_auto_bid = AutoBid.objects.filter(user=request.user, listing=product, is_active=True).first()

    required_deposit_next_bid = product.get_required_deposit(next_min_bid)

    return render(request, "auctions/listing.html", {
        "product": product,
        "comments": comments,
        "bids": bids,
        "gallery_images": gallery_images,
        "in_watchlist": in_watchlist,
        "current_bid": current_bid,
        "next_min_bid": next_min_bid,
        "is_following_seller": is_following_seller,
        "user_deposit_balance": user_deposit_balance,
        "user_active_commitment": user_active_commitment,
        "user_available_balance": user_available_balance,
        "user_auto_bid": user_auto_bid,
        "deposit_percentage": product.deposit_percentage,
        "required_deposit_next_bid": required_deposit_next_bid,
        "anti_sniping_enabled": product.anti_sniping_enabled,
        "anti_sniping_count": product.anti_sniping_count,
        "ai_analysis": _build_ai_price_analysis(product, current_bid, len(all_bids), live_viewers=_track_live_viewers(request, product)),
    })


def listing_live_bids(request, listing_id):
    """Canlı təklif tarixçəsi və cari qiymət məlumatlarını JSON olaraq qaytarır (Səhifəni yeniləmədən izləmə)."""
    product = get_object_or_404(Listing, pk=listing_id)
    product.check_and_update_status()

    highest_bid = product.bids.order_by('-amount').first()
    current_bid = highest_bid.amount if highest_bid else product.starting_bid
    next_min_bid = product.next_minimum_bid

    recent_bids = []
    bids_qs = product.bids.select_related('bidder').order_by('-amount', '-created_at')[:25]
    for b in bids_qs:
        recent_bids.append({
            'id': b.id,
            'bidder': b.bidder.username,
            'amount': str(b.amount),
            'time': b.created_at.strftime("%d %b, %H:%M:%S"),
            'is_leader': (highest_bid and b.id == highest_bid.id),
            'is_me': (request.user.is_authenticated and b.bidder_id == request.user.id),
        })

    is_creator = (request.user.is_authenticated and product.creator_id == request.user.id)
    is_current_leader = (request.user.is_authenticated and highest_bid and highest_bid.bidder_id == request.user.id)

    user_deposit_balance = None
    user_active_commitment = None
    user_available_balance = None
    user_auto_bid = None
    if request.user.is_authenticated:
        user_deposit_balance = str(request.user.deposit_balance)
        user_active_commitment = str(request.user.get_active_bids_commitment(exclude_listing_id=product.id))
        user_available_balance = str(request.user.get_available_balance(exclude_listing_id=product.id))
        user_auto_bid = AutoBid.objects.filter(user=request.user, listing=product, is_active=True).first()

    seconds_left = None
    if product.end_time and product.is_active:
        seconds_left = max(0, int((product.end_time - timezone.now()).total_seconds()))

    live_viewers = _track_live_viewers(request, product)

    return JsonResponse({
        'success': True,
        'listing_id': product.id,
        'is_active': product.is_active,
        'live_viewers': live_viewers,
        'current_bid': str(current_bid),
        'next_min_bid': str(next_min_bid),
        'min_increment': str(product.min_increment),
        'bids_count': product.bids.count(),
        'has_expired': product.has_expired,
        'is_creator': is_creator,
        'is_current_leader': is_current_leader,
        'leader_username': highest_bid.bidder.username if highest_bid else None,
        'user_deposit_balance': user_deposit_balance,
        'user_active_commitment': user_active_commitment,
        'user_available_balance': user_available_balance,
        'user_auto_bid_max': str(user_auto_bid.max_amount) if user_auto_bid else None,
        'deposit_percentage': product.deposit_percentage,
        'anti_sniping_count': product.anti_sniping_count,
        'end_time_display': product.end_time.strftime("%d %b %Y, %H:%M") if product.end_time else None,
        'seconds_left': seconds_left,
        'bids': recent_bids,
        'winner': product.winner.username if product.winner else None
    })


# ==============================================================================
# İSTƏK SİYAHISI VƏ KATEQORİYALAR
# ==============================================================================
@login_required
def watchlist(request):
    close_expired_auctions()
    items = request.user.watchlist_items.select_related('listing__creator').prefetch_related(
        Prefetch('listing__bids', queryset=Bid.objects.order_by('-amount'))
    ).all()
    Watchlist.objects.filter(user=request.user, is_unread=True).update(is_unread=False)
    request.session["watchlist_count"] = 0

    return render(request, "auctions/watchlist.html", {
        "items": items
    })


def auto_galleries_view(request):
    """Avto Qalereyalar və Rəsmi Dilerlərin limitli / son 1 ədəd avtomobil hərracları bölməsi."""
    close_expired_auctions()
    selected_tag = request.GET.get('tag', '').strip()

    base_qs = Listing.objects.filter(
        is_active=True
    ).filter(
        Q(is_auto_gallery=True) | Q(category='vehicles')
    ).select_related('creator').prefetch_related(
        Prefetch('bids', queryset=Bid.objects.order_by('-amount'))
    ).order_by('-is_vip', '-is_auto_gallery', '-created_at')

    total_gallery_count = base_qs.count()
    listings = base_qs.filter(gallery_tag=selected_tag) if selected_tag else base_qs

    return render(request, "auctions/auto_galleries.html", {
        "listings": listings,
        "selected_tag": selected_tag,
        "total_gallery_count": total_gallery_count,
    })


def _track_live_viewers(request, product):
    """Elan səhifəsinə son 30 saniyədə real vaxtda baxan unikal ziyarətçilərin sayını qaytarır."""
    if not request.session.session_key:
        request.session.save()
    viewer_key = f"u:{request.user.id}" if request.user.is_authenticated else f"s:{request.session.session_key}"
    now = timezone.now()
    cutoff = now - timezone.timedelta(seconds=30)

    ListingPresence.objects.update_or_create(
        listing=product,
        viewer_key=viewer_key,
        defaults={'last_seen': now},
    )
    ListingPresence.objects.filter(listing=product, last_seen__lt=cutoff).delete()
    return ListingPresence.objects.filter(listing=product, last_seen__gte=cutoff).count()


def _build_ai_price_analysis(product, current_bid, bid_count, live_viewers=1):
    """FireSale AI Qiymət Analizi: təxmini yekun qiymət, rəqabət dərəcəsi və REAL canlı izləyici sayı."""
    base = Decimal(current_bid or product.starting_bid or Decimal('1.00'))
    inc = Decimal(product.min_increment or Decimal('1.00'))

    if bid_count >= 5:
        low_mult, high_mult = Decimal('1.12'), Decimal('1.32')
        heat_label, heat_color, confidence = "🔥 Qızğın Rəqabət", "danger", 94
    elif bid_count >= 2:
        low_mult, high_mult = Decimal('1.08'), Decimal('1.22')
        heat_label, heat_color, confidence = "⚡ Aktiv Maraq", "warning", 91
    else:
        low_mult, high_mult = Decimal('1.05'), Decimal('1.18')
        heat_label, heat_color, confidence = "💎 Sərfəli Fürsət", "success", 88

    est_low = (base * low_mult).quantize(Decimal('1.00'))
    est_high = (base * high_mult).quantize(Decimal('1.00'))
    rec_bid = (base + inc * Decimal('2')).quantize(Decimal('0.01'))

    return {
        "est_low": est_low,
        "est_high": est_high,
        "heat_label": heat_label,
        "heat_color": heat_color,
        "recommended_bid": rec_bid,
        "confidence": confidence,
        "live_viewers": max(1, int(live_viewers or 1)),
    }


def listing_certificate_view(request, listing_id):
    """QR kodla skan olunan Rəsmi FireSale Zəmanət və Ekspertiza Sertifikatı."""
    product = get_object_or_404(Listing.objects.select_related('creator', 'winner'), pk=listing_id)
    return render(request, "auctions/certificate.html", {"product": product})


def leaderboard_view(request):
    """FireSale Liderlər Cədvəli: Top Avtosalonlar / Satıcılar və Ən Aktiv Alıcılar."""
    top_sellers = User.objects.filter(role__in=['SELLER', 'ADMIN']).annotate(
        num_listings=Count('listings')
    ).order_by('-reputation_score', '-num_listings')[:10]

    top_bidders = User.objects.annotate(
        num_bids=Count('bids', distinct=True),
        num_won=Count('won_listings', distinct=True),
    ).order_by('-num_won', '-num_bids', '-reputation_score')[:10]

    return render(request, "auctions/leaderboard.html", {
        "top_sellers": top_sellers,
        "top_bidders": top_bidders,
    })


def archive_view(request):
    """Satılmış və başa çatmış hərracların qiymət arxivi ('Neçəyə satıldı?')."""
    close_expired_auctions()
    selected_cat = request.GET.get('category', '').strip()

    qs = Listing.objects.filter(is_active=False).select_related('creator', 'winner').prefetch_related(
        Prefetch('bids', queryset=Bid.objects.order_by('-amount'))
    ).annotate(num_bids=Count('bids')).order_by('-end_time', '-created_at')

    if selected_cat:
        qs = qs.filter(category=selected_cat)

    total_sold = Listing.objects.filter(is_active=False, winner__isnull=False).count()
    return render(request, "auctions/archive.html", {
        "listings": qs,
        "categories": Listing.CATEGORY_CHOICES,
        "selected_category": selected_cat,
        "total_sold": total_sold,
    })


@login_required
def toggle_expert_verified_view(request, listing_id):
    """Admin/Ekspert elanı 'FireSale Ekspert Təsdiqi ✓' ilə işarələyir və ya ləğv edir."""
    if not request.user.is_admin_user:
        messages.error(request, "Yalnız administratorlar ekspert təsdiqi verə bilər.")
        return redirect("listing", listing_id=listing_id)

    product = get_object_or_404(Listing, pk=listing_id)
    product.is_expert_verified = not product.is_expert_verified
    product.save(update_fields=['is_expert_verified'])
    if product.is_expert_verified:
        messages.success(request, f"'{product.title}' elanına 'FireSale Ekspert Təsdiqi ✓' verildi!")
    else:
        messages.info(request, f"'{product.title}' elanından ekspert təsdiqi çıxarıldı.")
    return redirect("listing", listing_id=listing_id)


def categories(request):
    close_expired_auctions()
    selected_category = request.GET.get('category', '').strip()

    if selected_category:
        listings = Listing.objects.filter(
            category=selected_category, is_active=True
        ).select_related('creator').prefetch_related(
            Prefetch('bids', queryset=Bid.objects.order_by('-amount'))
        ).order_by("-created_at")
    else:
        listings = []

    return render(request, "auctions/categories.html", {
        "categories": Listing.CATEGORY_CHOICES,
        "listings": listings,
        "selected_category": selected_category
    })


# ==============================================================================
# PROFİL VƏ MƏLUMATLARIN YENİLƏNMƏSİ (FT-9, PROBLEM 4)
# ==============================================================================
@login_required
def profile_view(request, username=None):
    close_expired_auctions()

    if username and username != request.user.username:
        profile_user = get_object_or_404(User, username=username)
        is_self = False
    else:
        profile_user = request.user
        is_self = True

    # Profil redaktəsi (FT-9)
    profile_form = None
    if is_self:
        if request.method == "POST" and "update_profile" in request.POST:
            profile_form = UserProfileForm(request.POST, request.FILES, instance=request.user)
            if profile_form.is_valid():
                profile_form.save()
                messages.success(request, "Profil şəkliniz, görünüşünüz və məlumatlarınız uğurla yeniləndi!")
                return redirect("my_profile")
        else:
            profile_form = UserProfileForm(instance=request.user)

    active_listings = profile_user.listings.filter(is_active=True).select_related('creator').prefetch_related(
        Prefetch('bids', queryset=Bid.objects.order_by('-amount'))
    ).order_by("-created_at")
    closed_listings = profile_user.listings.filter(is_active=False).select_related('creator').prefetch_related(
        Prefetch('bids', queryset=Bid.objects.order_by('-amount'))
    ).order_by("-created_at")

    # İştirak edilmiş təkliflər
    user_bids_all = Bid.objects.filter(bidder=profile_user).select_related('listing__creator').prefetch_related(
        Prefetch('listing__bids', queryset=Bid.objects.order_by('-amount'))
    ).order_by("-amount")
    bidded_dict = {}
    for b in user_bids_all:
        if b.listing_id not in bidded_dict:
            bidded_dict[b.listing_id] = {
                'listing': b.listing,
                'my_bid': b.amount,
                'current_bid': b.listing.current_bid,
                'is_leading': (b.listing.current_bid == b.amount and b.listing.is_active),
                'is_winner': (b.listing.winner == profile_user),
                'is_active': b.listing.is_active,
            }
    bidded_items = list(bidded_dict.values())

    # Qazanılmış hərraclar
    won_listings = Listing.objects.filter(winner=profile_user).select_related('creator', 'auction_result').prefetch_related(
        Prefetch('bids', queryset=Bid.objects.order_by('-amount'))
    ).order_by("-created_at")

    # İzləyicilər və İzlənilənlər siyahısı
    my_following_ids = set(request.user.following_relations.values_list('following_id', flat=True)) if request.user.is_authenticated else set()

    followers_relations = profile_user.follower_relations.select_related('follower').all()
    followers_data = []
    for rel in followers_relations:
        followers_data.append({
            'user': rel.follower,
            'is_following': rel.follower_id in my_following_ids,
            'is_me': (request.user.is_authenticated and rel.follower == request.user),
            'followed_since': rel.created_at,
        })

    following_relations = profile_user.following_relations.select_related('following').all()
    following_data = []
    for rel in following_relations:
        following_data.append({
            'user': rel.following,
            'is_following': rel.following_id in my_following_ids,
            'is_me': (request.user.is_authenticated and rel.following == request.user),
            'followed_since': rel.created_at,
        })

    is_following = False
    if not is_self and request.user.is_authenticated:
        is_following = Follow.objects.filter(follower=request.user, following=profile_user).exists()

    return render(request, "auctions/profile.html", {
        "profile_user": profile_user,
        "is_self": is_self,
        "is_following": is_following,
        "profile_form": profile_form,
        "active_listings": active_listings,
        "closed_listings": closed_listings,
        "bidded_items": bidded_items,
        "won_listings": won_listings,
        "followers_data": followers_data,
        "following_data": following_data,
        "followers_count": len(followers_data),
        "following_count": len(following_data),
    })


# ==============================================================================
# İSTİFADƏÇİ VƏ PROFİL AXTARIŞI (İzləmə və Profillərə Baxış)
# ==============================================================================
@login_required
def users_search(request):
    """Bütün istifadəçilərin axtarışı, süzgəclənməsi və izlənməsi."""
    close_expired_auctions()
    
    q = request.GET.get('q', '').strip()
    role_filter = request.GET.get('role', '').strip()

    users_qs = User.objects.all().exclude(pk=request.user.pk)

    if q:
        users_qs = users_qs.filter(
            models.Q(username__icontains=q) |
            models.Q(first_name__icontains=q) |
            models.Q(last_name__icontains=q) |
            models.Q(email__icontains=q) |
            models.Q(phone__icontains=q)
        )

    if role_filter in ['ADMIN', 'SELLER', 'BUYER']:
        users_qs = users_qs.filter(role=role_filter)

    users_qs = users_qs.annotate(
        num_followers=Count('follower_relations', distinct=True),
        num_following=Count('following_relations', distinct=True),
        num_active_listings=Count('listings', filter=Q(listings__is_active=True), distinct=True)
    ).order_by('-reputation_score', 'username')

    my_following_ids = set(request.user.following_relations.values_list('following_id', flat=True))

    users_list = []
    for u in users_qs:
        users_list.append({
            'user': u,
            'is_following': u.id in my_following_ids,
            'followers_count': u.num_followers,
            'following_count': u.num_following,
            'active_listings_count': u.num_active_listings,
        })

    return render(request, "auctions/users_search.html", {
        "users_list": users_list,
        "q": q,
        "role_filter": role_filter,
        "total_users": len(users_list),
    })


@login_required
def toggle_follow(request, user_id):
    target_user = get_object_or_404(User, pk=user_id)

    if target_user != request.user:
        follow_rel = Follow.objects.filter(follower=request.user, following=target_user)
        if follow_rel.exists():
            follow_rel.delete()
            messages.info(request, f"{target_user.username} artıq izlənilmir.")
        else:
            Follow.objects.create(follower=request.user, following=target_user)
            messages.success(request, f"{target_user.username} izlənilir.")
            Notification.objects.create(
                recipient=target_user,
                sender=request.user,
                notification_type='follow',
                title="Yeni izləyiciniz var!",
                message=f"{request.user.username} sizi izləməyə başladı."
            )

    return redirect(request.META.get('HTTP_REFERER', reverse('profile', kwargs={'username': target_user.username})))


# ==============================================================================
# BİLDİRİŞLƏR (FT-10)
# ==============================================================================
@login_required
def notifications_view(request):
    all_notifications = request.user.notifications.select_related('sender', 'listing').all()
    unread_count = all_notifications.filter(is_read=False).count()

    return render(request, "auctions/notifications.html", {
        "notifications": all_notifications,
        "unread_count": unread_count,
    })


@login_required
def mark_notification_read(request, notif_id):
    notif = get_object_or_404(Notification, pk=notif_id, recipient=request.user)
    notif.is_read = True
    notif.save()

    if notif.listing:
        return redirect("listing", listing_id=notif.listing.id)
    elif notif.sender:
        return redirect("profile", username=notif.sender.username)
    return redirect("notifications")


@login_required
def mark_all_notifications_read(request):
    request.user.notifications.filter(is_read=False).update(is_read=True)
    messages.success(request, "Bütün bildirişlər oxunmuş olaraq qeyd edildi.")
    return redirect(request.META.get('HTTP_REFERER', reverse('notifications')))


# ==============================================================================
# İNZİBATÇI (ADMIN) İDARƏETMƏSİ (FT-7)
# ==============================================================================
@login_required
def toggle_user_status(request, user_id):
    """İnzibatçı tərəfindən qaydaları pozan istifadəçinin bloklanması/aktivləşdirilməsi (FT-7)."""
    if not request.user.is_admin_user:
        messages.error(request, "Bu əməliyyat yalnız Administratorlara icazəlidir.")
        return redirect("index")

    target_user = get_object_or_404(User, pk=user_id)
    if target_user.is_superuser:
        messages.error(request, "Baş administratorun statusu dəyişdirilə bilməz.")
        return redirect("profile", username=target_user.username)

    if target_user.status == 'ACTIVE':
        target_user.status = 'BLOCKED'
        messages.warning(request, f"{target_user.username} adlı istifadəçi bloklandı (BLOCKED).")
    else:
        target_user.status = 'ACTIVE'
        messages.success(request, f"{target_user.username} adlı istifadəçi aktivləşdirildi (ACTIVE).")

    target_user.save()
    return redirect("profile", username=target_user.username)


@login_required
def cancel_listing(request, listing_id):
    """İnzibatçı və ya satıcı tərəfindən qayda pozuntusu olan elanın ləğv edilməsi (BR-11, FT-7)."""
    item = get_object_or_404(Listing, pk=listing_id)
    if not (request.user.is_admin_user or request.user == item.creator):
        messages.error(request, "Bu elanı ləğv etmək hüququnuz yoxdur.")
        return redirect("listing", listing_id=item.id)

    item.is_active = False
    item.save()
    messages.info(request, f"'{item.title}' hərracı dayandırıldı və ləğv edildi.")
    return redirect("listing", listing_id=item.id)


# ==============================================================================
# XƏTA BİLDİRMƏ VƏ ŞİKAYƏT SİSTEMİ (REPORT / BUG REPORTING)
# ==============================================================================
def report_issue(request, listing_id=None):
    """Xəta və ya şikayət bildirmə görünüşü (Supabase & Admin sync)."""
    close_expired_auctions()

    target_listing = None
    if listing_id:
        target_listing = get_object_or_404(Listing, pk=listing_id)

    if request.method == "POST":
        form = ReportForm(request.POST, request.FILES)
        if form.is_valid():
            report = form.save(commit=False)
            if request.user.is_authenticated:
                report.reporter = request.user
                report.reporter_email = report.reporter_email or request.user.email
            if target_listing:
                report.listing = target_listing
            report.save()

            # Adminlərə bildiriş göndəririk (Ali və bütün adminlər)
            admin_users = User.objects.filter(Q(role='ADMIN') | Q(is_superuser=True))
            for admin in admin_users:
                try:
                    Notification.objects.create(
                        recipient=admin,
                        sender=request.user if request.user.is_authenticated else None,
                        notification_type='report',
                        title=f"⚠️ Yeni Xəta/Şikayət: {report.title}",
                        message=f"[{report.get_report_type_display()}] {report.description[:100]}... (Status: {report.get_status_display()})",
                        listing=report.listing
                    )
                except Exception:
                    pass

            messages.success(request, "Təşəkkür edirik! Xəta/şikayət bildirişiniz qeydə alındı və Supabase bazasına ötürüldü. Tezliklə araşdırılacaq.")

            if target_listing:
                return redirect("listing", listing_id=target_listing.id)
            return redirect(request.META.get('HTTP_REFERER', reverse('index')))
    else:
        initial_data = {}
        if request.user.is_authenticated:
            initial_data['reporter_email'] = request.user.email
        if target_listing:
            initial_data['listing'] = target_listing.id
            initial_data['title'] = f"Şikayət: {target_listing.title}"
            initial_data['report_type'] = 'fake_product'
        form = ReportForm(initial=initial_data)

    return render(request, "auctions/report.html", {
        "form": form,
        "target_listing": target_listing
    })


@login_required
def admin_reports_view(request):
    """Admin üçün xətaların və şikayətlərin idarəetmə siyahısı."""
    if not request.user.is_admin_user:
        messages.error(request, "Bu səhifə yalnız Administratorlar üçündür.")
        return redirect("index")

    status_filter = request.GET.get('status', '').strip()
    reports_qs = Report.objects.select_related('reporter', 'listing').all()
    if status_filter:
        reports_qs = reports_qs.filter(status=status_filter)

    return render(request, "auctions/admin_reports.html", {
        "reports": reports_qs,
        "status_filter": status_filter,
        "total_reports": reports_qs.count()
    })


# ==============================================================================
# CÜZDAN SİSTEMİ (BALANS ARTIRMA, NAĞDLAŞDIRMA VƏ TARİXÇƏ)
# ==============================================================================
@login_required
def wallet_view(request):
    """İstifadəçinin cüzdanı, balans artımı/çıxarışı və əməliyyat tarixçəsi."""
    user = request.user
    deposit_form = WalletDepositForm()
    withdraw_form = WalletWithdrawForm()

    if request.method == "POST":
        action = request.POST.get("action")

        # 1. Balansın artırılması (Top-up Deposit: Visa/Mastercard, m10, Paydo, PayPal)
        if action == "deposit":
            payment_method = request.POST.get("payment_method", "visa_mastercard")
            raw_amount = request.POST.get("amount", "").strip()
            try:
                amount = Decimal(raw_amount)
            except Exception:
                amount = Decimal("0.00")

            if amount < Decimal("1.00"):
                messages.error(request, "Minimum mədaxil məbləği 1.00 ₼ olmalıdır.")
                return redirect("wallet")

            import random
            auth_code = f"AUTH-{random.randint(100000, 999999)}"
            rrn = f"{timezone.now().strftime('%y%m%d')}{random.randint(100000, 999999)}"
            card_last4 = None

            if payment_method == "m10":
                m10_phone = request.POST.get("m10_phone", "").strip()
                if not m10_phone:
                    messages.error(request, "m10 ilə ödəniş üçün mobil nömrənizi daxil edin.")
                    return redirect("wallet")
                digits = "".join(c for c in m10_phone if c.isdigit())
                card_last4 = digits[-4:] if len(digits) >= 4 else "m10"
                method_label = "m10"
                tx_desc = f"m10 cüzdanı ilə balans artırılması ({m10_phone}) [RRN: {rrn}]"
            elif payment_method == "paydo":
                paydo_account = request.POST.get("paydo_account", "").strip()
                if not paydo_account:
                    messages.error(request, "Paydo ilə ödəniş üçün Paydo e-poçt və ya ID daxil edin.")
                    return redirect("wallet")
                method_label = "Paydo"
                tx_desc = f"Paydo ilə balans artırılması ({paydo_account}) [RRN: {rrn}]"
            elif payment_method == "paypal":
                paypal_email = request.POST.get("paypal_email", "").strip()
                if not paypal_email or "@" not in paypal_email:
                    messages.error(request, "PayPal ilə ödəniş üçün düzgün PayPal e-poçtu daxil edin.")
                    return redirect("wallet")
                method_label = "PayPal"
                tx_desc = f"PayPal ilə balans artırılması ({paypal_email}) [RRN: {rrn}]"
            else:
                # Visa / Mastercard
                card_num = request.POST.get("card_number", "").replace(" ", "").strip()
                if len(card_num) < 4:
                    messages.error(request, "Zəhmət olmasa Visa / Mastercard kart nömrəsini daxil edin.")
                    return redirect("wallet")
                card_last4 = card_num[-4:]
                card_brand = "Visa" if card_num.startswith("4") else ("Mastercard" if card_num.startswith("5") or card_num.startswith("2") else "Visa/Mastercard")
                method_label = f"{card_brand} (*{card_last4})"
                tx_desc = f"{card_brand} ilə balans artırılması (*{card_last4}) [3D Secure - RRN: {rrn}]"

            user.deposit_balance += amount
            user.save(update_fields=["deposit_balance"])

            WalletTransaction.objects.create(
                user=user,
                transaction_type="DEPOSIT",
                amount=amount,
                balance_after=user.deposit_balance,
                status="SUCCESS",
                card_last_four=card_last4,
                description=tx_desc
            )

            Notification.objects.create(
                recipient=user,
                notification_type="payment",
                title=f"Cüzdan balansı artırıldı ({method_label})",
                message=f"{method_label} vasitəsilə hesabınıza +{amount} ₼ mədaxil edildi. Təsdiq kodu: {auth_code}, RRN: {rrn}. Cari balansınız: {user.deposit_balance} ₼."
            )

            messages.success(request, f"Təbriklər! {method_label} ilə {amount} ₼ dərhal cüzdanınıza əlavə edildi (RRN: {rrn}).")
            return redirect("wallet")

        # 2. Balansdan çıxarış (Withdraw)
        elif action == "withdraw":
            withdraw_form = WalletWithdrawForm(request.POST)
            if withdraw_form.is_valid():
                amount = withdraw_form.cleaned_data["amount"]
                card_num = withdraw_form.cleaned_data["card_number"].replace(" ", "")
                card_last4 = card_num[-4:] if len(card_num) >= 4 else "0000"

                available_for_withdraw = user.get_available_balance()
                if amount > available_for_withdraw:
                    commitment = user.get_active_bids_commitment()
                    if commitment > Decimal('0.00'):
                        messages.error(request, f"Çıxarış Xətası: Aktiv hərraclarda lider olduğunuz təkliflər üçün {commitment} ₼ rezerv edilib. Hazırda yalnız sərbəst {available_for_withdraw} ₼ məbləğində vəsait çıxara bilərsiniz.")
                    else:
                        messages.error(request, f"Balansınızda kifayət qədər vəsait yoxdur. Cari balansınız: {user.deposit_balance} ₼.")
                else:
                    user.deposit_balance -= amount
                    user.save(update_fields=["deposit_balance"])

                    WalletTransaction.objects.create(
                        user=user,
                        transaction_type="WITHDRAW",
                        amount=-amount,
                        balance_after=user.deposit_balance,
                        status="SUCCESS",
                        card_last_four=card_last4,
                        description=f"Bank kartına nağdlaşdırma (*{card_last4})"
                    )

                    Notification.objects.create(
                        recipient=user,
                        notification_type="payment",
                        title="Vəsait çıxarışı təsdiqləndi",
                        message=f"*{card_last4} nömrəli karta {amount} ₼ köçürmə icra edildi. Qalan balansınız: {user.deposit_balance} ₼."
                    )

                    messages.success(request, f"{amount} ₼ məbləğində vəsait *{card_last4} nömrəli karta köçürüldü.")
                    return redirect("wallet")

    transactions = user.wallet_transactions.select_related('listing').all()[:50]
    total_deposited = user.wallet_transactions.filter(transaction_type="DEPOSIT", status="SUCCESS").aggregate(models.Sum('amount'))['amount__sum'] or Decimal('0.00')
    total_spent = user.wallet_transactions.filter(transaction_type="AUCTION_PAYMENT", status="SUCCESS").aggregate(models.Sum('amount'))['amount__sum'] or Decimal('0.00')
    total_earned = user.wallet_transactions.filter(transaction_type="AUCTION_EARNINGS", status="SUCCESS").aggregate(models.Sum('amount'))['amount__sum'] or Decimal('0.00')

    active_commitment = user.get_active_bids_commitment()
    available_balance = user.get_available_balance()
    leading_listings = user.get_active_leading_listings()

    return render(request, "auctions/wallet.html", {
        "deposit_form": deposit_form,
        "withdraw_form": withdraw_form,
        "transactions": transactions,
        "total_deposited": total_deposited,
        "total_spent": abs(total_spent),
        "total_earned": total_earned,
        "active_commitment": active_commitment,
        "available_balance": available_balance,
        "leading_listings": leading_listings,
    })


# ==============================================================================
# HƏRRAC QALİBİNİN SİFARİŞ, ESCROW ÖDƏNİŞ VƏ ANBAR/KURYER ÇATDIRILMA SİSTEMİ
# ==============================================================================
def _generate_tracking_code(delivery_id):
    import random
    return f"AH-{timezone.now().strftime('%y%m')}-{delivery_id:04d}{random.randint(10, 99)}"


@login_required
def checkout_view(request, listing_id):
    """Qazanılmış hərracın sifariş rəsmiləşdirilməsi, Escrow ödənişi və Platforma Anbarı/Kuryer izlənməsi."""
    product = get_object_or_404(Listing.objects.select_related('creator', 'winner'), pk=listing_id)
    highest_bid = product.bids.order_by('-amount').first()

    if not highest_bid:
        messages.error(request, "Bu hərracda heç bir təklif olmadığı üçün sifariş mövcud deyil.")
        return redirect("listing", listing_id=product.id)

    auction_result, _ = AuctionResult.objects.get_or_create(
        listing=product,
        defaults={'winning_bid': highest_bid}
    )

    # Qalib, satıcı (ödənildikdə) və ya admin daxil ola bilər
    is_seller_viewing_paid = (product.creator == request.user and auction_result.payment_status == 'PAID')
    if product.winner != request.user and not request.user.is_admin_user and not is_seller_viewing_paid:
        messages.error(request, "Bu hərracın qalibi olmadığınız üçün ödəniş səhifəsinə daxil ola bilməzsiniz.")
        return redirect("listing", listing_id=product.id)

    delivery = getattr(auction_result, 'delivery', None)
    price = highest_bid.amount if highest_bid else product.starting_bid
    user = request.user

    # İlkin çatdırılma məlumatları (İstifadəçinin kimlik və məkan profilindən avtomatik gəlir)
    initial_data = {
        'delivery_method': delivery.delivery_method if delivery else 'CITY_COURIER',
        'delivery_name': f"{user.first_name} {user.last_name}".strip() or user.username,
        'delivery_phone': user.phone or "",
        'delivery_city': user.city or "Bakı",
        'delivery_address': user.address or "",
        'delivery_notes': auction_result.delivery_notes or "",
    }

    form = CheckoutOrderForm(initial=initial_data)
    delivery_form = DeliveryUpdateForm(instance=delivery) if delivery else None

    if request.method == "POST":
        action = request.POST.get("action")

        # 1. Cüzdandan Ödəniş və ya Kartla Ödəniş (Escrow + Kuryer/Karqo)
        if action in ["pay_wallet", "pay_card"]:
            if auction_result.payment_status == 'PAID':
                messages.info(request, "Bu sifariş artıq ödənilib.")
                return redirect("checkout", listing_id=product.id)

            form = CheckoutOrderForm(request.POST)
            if form.is_valid():
                delivery_method = form.cleaned_data['delivery_method']
                delivery_fee = Delivery.DELIVERY_FEES.get(delivery_method, Decimal('5.00'))
                total_price = price + delivery_fee

                delivery_name = form.cleaned_data['delivery_name']
                delivery_phone = form.cleaned_data['delivery_phone']
                delivery_city = form.cleaned_data['delivery_city']
                delivery_address = form.cleaned_data['delivery_address']
                delivery_notes = form.cleaned_data['delivery_notes']

                # İstifadəçinin profil məlumatlarını da yeniləyirik
                if not user.phone:
                    user.phone = delivery_phone
                if not user.city:
                    user.city = delivery_city
                if not user.address:
                    user.address = delivery_address
                user.save()

                with transaction.atomic():
                    # Kartla birbaşa ödənişdirsə, çatışmayan məbləği avtomatik cüzdana daxil edirik
                    if action == "pay_card":
                        card_num = request.POST.get("card_number", "").replace(" ", "")
                        card_last4 = card_num[-4:] if len(card_num) >= 4 else "9999"
                        missing_amount = max(Decimal('0.00'), total_price - user.deposit_balance)
                        import random
                        rrn = f"{timezone.now().strftime('%y%m%d')}{random.randint(100000, 999999)}"
                        if missing_amount > 0:
                            user.deposit_balance += missing_amount
                            user.save(update_fields=['deposit_balance'])
                            WalletTransaction.objects.create(
                                user=user,
                                transaction_type='DEPOSIT',
                                amount=missing_amount,
                                balance_after=user.deposit_balance,
                                status='SUCCESS',
                                card_last_four=card_last4,
                                description=f"'{product.title}' sifarişi üçün 3D Secure kart mədaxili (*{card_last4}) [RRN: {rrn}]"
                            )

                    # Cüzdan balansı yoxlanışı
                    if user.deposit_balance < total_price:
                        messages.error(
                            request,
                            f"Cüzdanınızda kifayət qədər vəsait yoxdur. Tələb olunan (məhsul + çatdırılma): {total_price} ₼, Cüzdanınız: {user.deposit_balance} ₼."
                        )
                        return render(request, "auctions/checkout.html", {
                            "product": product,
                            "highest_bid": highest_bid,
                            "auction_result": auction_result,
                            "delivery": delivery,
                            "delivery_form": delivery_form,
                            "price": price,
                            "delivery_fees": Delivery.DELIVERY_FEES,
                            "form": form,
                        })

                    # 1. Alıcının cüzdanından ümumi məbləğ (məhsul + çatdırılma) çıxılır
                    user.deposit_balance -= total_price
                    user.reputation_score = min(Decimal('100.00'), user.reputation_score + Decimal('2.00'))
                    user.save(update_fields=['deposit_balance', 'reputation_score'])

                    # 2. Alıcı əməliyyat tarixçəsi yazılır (Pul satıcıya HƏLƏ köçürülmür — Escrow-da saxlanılır!)
                    WalletTransaction.objects.create(
                        user=user,
                        transaction_type='AUCTION_PAYMENT',
                        amount=-total_price,
                        balance_after=user.deposit_balance,
                        status='SUCCESS',
                        listing=product,
                        description=f"'{product.title}' sifarişi (Məhsul: {price} ₼ + Çatdırılma: {delivery_fee} ₼ · Platforma Escrow)"
                    )

                    # 3. AuctionResult yenilənir
                    auction_result.payment_status = 'PAID'
                    auction_result.paid_at = timezone.now()
                    auction_result.delivery_city = delivery_city
                    auction_result.delivery_address = delivery_address
                    auction_result.delivery_phone = delivery_phone
                    auction_result.delivery_notes = delivery_notes
                    auction_result.save()

                    # 4. Delivery (Platforma Anbarı & Kuryer/Karqo + Escrow) yaradılır
                    delivery, _ = Delivery.objects.update_or_create(
                        auction_result=auction_result,
                        defaults={
                            'delivery_method': delivery_method,
                            'delivery_fee': delivery_fee,
                            'status': 'AWAITING_SELLER_DROPOFF',
                            'escrow_amount': price,
                            'commission_rate': product.creator.get_commission_rate(),
                            'escrow_released': False,
                        }
                    )

                    seller = product.creator
                    # 5. Bildirişlər göndərilir
                    Notification.objects.create(
                        recipient=seller,
                        sender=user,
                        notification_type='delivery',
                        title=f"'{product.title}' ödənildi — Məhsulu AuctionHub anbarına təhvil verin!",
                        message=(
                            f"Alıcı {user.username} ödənişi etdi ({price} ₼ platforma Escrow hesabında saxlanılır). "
                            f"Zəhmət olmasa məhsulu AuctionHub anbarına təhvil verin. Məhsul əlimizə çatıb yoxlanıldıqdan dərhal sonra {price} ₼ cüzdanınıza köçürüləcək."
                        ),
                        listing=product
                    )
                    Notification.objects.create(
                        recipient=user,
                        notification_type='delivery',
                        title=f"'{product.title}' ödənişi uğurla tamamlandı (Escrow təminatı)!",
                        message=(
                            f"Cəmi {total_price} ₼ (məhsul: {price} ₼ + çatdırılma: {delivery_fee} ₼) ödənildi. "
                            f"Məhsul satıcıdan bizim anbara gəlib yoxlanıldıqdan sonra seçdiyiniz kuryer/karqo ilə ünvanınıza göndəriləcək. Etibarlılıq balınız +2% artdı."
                        ),
                        listing=product
                    )
                    # Adminlərə bildiriş
                    admins = User.objects.filter(Q(role='ADMIN') | Q(is_superuser=True)).exclude(id=user.id)
                    for adm in admins:
                        Notification.objects.create(
                            recipient=adm,
                            sender=user,
                            notification_type='delivery',
                            title=f"Yeni sifariş: '{product.title}' anbara gözlənilir",
                            message=f"Alıcı {user.username} {total_price} ₼ ödədi. Satıcı ({seller.username}) məhsulu anbara təhvil verdikdə təsdiqləyib alıcıya göndərin.",
                            listing=product
                        )

                messages.success(
                    request,
                    f"Təbriklər! Cəmi {total_price} ₼ ödənildi. Məbləğ platforma təminatındadır — məhsul anbarımıza gəlib yoxlanıldıqdan sonra kuryer/karqo ilə sizə göndəriləcək."
                )
                return redirect("checkout", listing_id=product.id)

        # 2. Satıcı: Məhsulu AuctionHub anbarına göndərdim
        elif action == "seller_sent_to_hub":
            if delivery and (product.creator == request.user or request.user.is_admin_user):
                if delivery.status == 'AWAITING_SELLER_DROPOFF':
                    delivery.status = 'SENT_TO_HUB'
                    delivery.sent_to_hub_at = timezone.now()
                    delivery.save(update_fields=['status', 'sent_to_hub_at', 'updated_at'])

                    admins = User.objects.filter(Q(role='ADMIN') | Q(is_superuser=True))
                    for adm in admins:
                        Notification.objects.create(
                            recipient=adm,
                            sender=request.user,
                            notification_type='delivery',
                            title=f"Satıcı '{product.title}' məhsulunu anbara göndərdi",
                            message=f"Satıcı {product.creator.username} məhsulu AuctionHub anbarına yola saldı. Anbara çatdıqda təsdiqləyin.",
                            listing=product
                        )
                    Notification.objects.create(
                        recipient=product.winner,
                        sender=request.user,
                        notification_type='delivery',
                        title=f"'{product.title}' anbarımıza yola salındı",
                        message="Satıcı məhsulu AuctionHub anbarına göndərdi. Anbarımıza çatdıqdan sonra yoxlanılıb sizə kuryer/karqo ilə göndəriləcək.",
                        listing=product
                    )
                    messages.success(request, "Status yeniləndi: Məhsul AuctionHub anbarına göndərildi. Anbarımıza çatdıqda ödənişiniz cüzdanınıza köçürüləcək.")
            return redirect("checkout", listing_id=product.id)

        # 3. Admin: Məhsul anbarımıza çatdı → Satıcıya Escrow ödənişini köçür!
        elif action == "admin_receive_at_hub":
            if delivery and request.user.is_admin_user:
                with transaction.atomic():
                    delivery.status = 'RECEIVED_AT_HUB'
                    delivery.received_at_hub_at = timezone.now()
                    if not delivery.tracking_code:
                        delivery.tracking_code = _generate_tracking_code(delivery.id)
                    delivery.save(update_fields=['status', 'received_at_hub_at', 'tracking_code', 'updated_at'])

                    released = delivery.release_escrow_to_seller()

                    Notification.objects.create(
                        recipient=product.winner,
                        sender=request.user,
                        notification_type='delivery',
                        title=f"'{product.title}' anbarımıza çatdı və yoxlanıldı!",
                        message=f"Məhsulunuz AuctionHub anbarına qəbul edildi və yoxlanıldı (İzləmə kodu: {delivery.tracking_code}). Tezliklə kuryer/karqo ilə sizə göndəriləcək.",
                        listing=product
                    )

                if released:
                    messages.success(request, f"Məhsul anbara qəbul edildi! Satıcıya ({product.creator.username}) {delivery.escrow_amount} ₼ avtomatik köçürüldü.")
                else:
                    messages.info(request, "Məhsul anbara qəbul edildi (satıcı ödənişi artıq köçürülmüşdü).")
            return redirect("checkout", listing_id=product.id)

        # 4. Admin: Kuryer / Karqo təyin et və göndəriş statusunu yenilə
        elif action == "admin_update_delivery":
            if delivery and request.user.is_admin_user:
                delivery_form = DeliveryUpdateForm(request.POST, instance=delivery)
                if delivery_form.is_valid():
                    with transaction.atomic():
                        updated_delivery = delivery_form.save(commit=False)
                        if not updated_delivery.tracking_code:
                            updated_delivery.tracking_code = _generate_tracking_code(updated_delivery.id)

                        now = timezone.now()
                        if updated_delivery.status in ['RECEIVED_AT_HUB', 'SHIPPED_TO_BUYER', 'IN_TRANSIT', 'DELIVERED']:
                            if not updated_delivery.received_at_hub_at:
                                updated_delivery.received_at_hub_at = now
                            if not updated_delivery.escrow_released:
                                updated_delivery.save()
                                updated_delivery.release_escrow_to_seller()
                        if updated_delivery.status in ['SHIPPED_TO_BUYER', 'IN_TRANSIT'] and not updated_delivery.shipped_to_buyer_at:
                            updated_delivery.shipped_to_buyer_at = now
                        if updated_delivery.status == 'DELIVERED' and not updated_delivery.delivered_at:
                            updated_delivery.delivered_at = now
                        updated_delivery.save()

                        carrier_label = updated_delivery.get_carrier_display() if updated_delivery.carrier else "AuctionHub Çatdırılma"
                        Notification.objects.create(
                            recipient=product.winner,
                            sender=request.user,
                            notification_type='delivery',
                            title=f"Çatdırılma yeniləndi: {updated_delivery.get_status_display()}",
                            message=(
                                f"'{product.title}' sifarişinizin statusu: {updated_delivery.get_status_display()}. "
                                f"Daşıyıcı: {carrier_label} | İzləmə kodu: {updated_delivery.tracking_code}."
                            ),
                            listing=product
                        )
                    messages.success(request, f"Çatdırılma məlumatları yeniləndi ({updated_delivery.get_status_display()}).")
                else:
                    messages.error(request, "Çatdırılma formasında xəta var. Məlumatları yoxlayın.")
            return redirect("checkout", listing_id=product.id)

        # 5. Alıcı: Məhsulu təhvil aldım
        elif action == "buyer_confirm_delivered":
            if delivery and (product.winner == request.user or request.user.is_admin_user):
                if delivery.status in ['SHIPPED_TO_BUYER', 'IN_TRANSIT', 'RECEIVED_AT_HUB']:
                    delivery.status = 'DELIVERED'
                    delivery.delivered_at = timezone.now()
                    delivery.save(update_fields=['status', 'delivered_at', 'updated_at'])

                    Notification.objects.create(
                        recipient=product.creator,
                        sender=request.user,
                        notification_type='delivery',
                        title=f"'{product.title}' alıcıya uğurla çatdırıldı!",
                        message=f"Alıcı {product.winner.username} məhsulu təhvil aldığını təsdiqlədi.",
                        listing=product
                    )
                    messages.success(request, "Məhsulu təhvil aldığınız təsdiqləndi! Xeyirli olsun.")
            return redirect("checkout", listing_id=product.id)

        # 6. Sifarişdən İmtina (Cərimə & Etibarlılıq balının düşməsi!)
        elif action == "cancel_order":
            old_score = user.reputation_score
            user.reputation_score = max(Decimal('0.00'), user.reputation_score - Decimal('15.00'))
            user.save(update_fields=['reputation_score'])

            auction_result.payment_status = 'CANCELLED'
            auction_result.save()

            WalletTransaction.objects.create(
                user=user,
                transaction_type='PENALTY',
                amount=Decimal('0.00'),
                balance_after=user.deposit_balance,
                status='SUCCESS',
                listing=product,
                description=f"'{product.title}' hərracını qazandıqdan sonra ödənişdən imtina (Cərimə: Etibarlılıq balı -15%)"
            )

            Notification.objects.create(
                recipient=user,
                notification_type='lost',
                title="Sifarişdən imtina edildi (Etibarlılıq balınız azaldı)",
                message=f"'{product.title}' üçün ödənişdən imtina etdiyinizə görə etibarlılıq balınız {old_score}%-dən {user.reputation_score}%-ə endirildi.",
                listing=product
            )
            Notification.objects.create(
                recipient=product.creator,
                sender=user,
                notification_type='closed',
                title=f"Qalib '{product.title}' ödənişindən imtina etdi",
                message=f"Alıcı {user.username} məhsulun ödənişindən imtina etdi. Hərrac yenidən aktivləşdirilə bilər.",
                listing=product
            )

            messages.warning(request, f"Sifarişdən imtina edildi. Qaydaları pozduğunuz üçün etibarlılıq balınız 15% endirildi (Yeni etibarlılıq: {user.reputation_score}%).")
            return redirect("my_profile")

    total_paid = (price + delivery.delivery_fee) if delivery else price
    return render(request, "auctions/checkout.html", {
        "product": product,
        "highest_bid": highest_bid,
        "auction_result": auction_result,
        "delivery": delivery,
        "delivery_form": delivery_form,
        "price": price,
        "total_paid": total_paid,
        "delivery_fees": Delivery.DELIVERY_FEES,
        "form": form,
    })


@login_required
def admin_deliveries_view(request):
    """Adminlər üçün Platforma Anbarı (Hub), Kuryer / Karqo və Escrow İdarəetmə Paneli."""
    if not request.user.is_admin_user:
        messages.error(request, "Bu bölməyə daxil olmaq üçün Administrator icazəniz olmalıdır.")
        return redirect("index")

    if request.method == "POST":
        delivery_id = request.POST.get("delivery_id")
        action = request.POST.get("action")
        delivery = get_object_or_404(
            Delivery.objects.select_related('auction_result__listing__creator', 'auction_result__listing__winner'),
            pk=delivery_id
        )
        product = delivery.auction_result.listing

        if action == "receive_at_hub":
            with transaction.atomic():
                delivery.status = 'RECEIVED_AT_HUB'
                delivery.received_at_hub_at = timezone.now()
                if not delivery.tracking_code:
                    delivery.tracking_code = _generate_tracking_code(delivery.id)
                delivery.save(update_fields=['status', 'received_at_hub_at', 'tracking_code', 'updated_at'])

                released = delivery.release_escrow_to_seller()
                Notification.objects.create(
                    recipient=product.winner,
                    sender=request.user,
                    notification_type='delivery',
                    title=f"'{product.title}' anbarımıza çatdı və yoxlanıldı!",
                    message=f"Məhsul AuctionHub anbarına çatdı (İzləmə kodu: {delivery.tracking_code}). Tezliklə kuryer/karqo ilə göndəriləcək.",
                    listing=product
                )
            if released:
                messages.success(
                    request,
                    f"#{delivery.id} '{product.title}' anbara qəbul edildi — {delivery.seller_payout_amount} ₼ satıcıya ({product.creator.username}) köçürüldü, {delivery.commission_amount} ₼ FireSale komissiyası (5%) tutuldu!"
                )
            else:
                messages.info(request, f"#{delivery.id} anbara qəbul edildi.")
            return redirect("admin_deliveries")

        elif action == "refund_at_hub":
            reason = request.POST.get("refund_reason", "").strip() or "Məhsul anbar yoxlanışından keçmədi"
            with transaction.atomic():
                refunded = delivery.refund_escrow_to_buyer(reason=reason)
            if refunded:
                messages.warning(
                    request,
                    f"#{delivery.id} '{product.title}' anbar yoxlanışından imtina edildi — ödəniş alıcıya tam geri qaytarıldı (Refund)!"
                )
            else:
                messages.error(request, "Bu sifariş artıq ödənilib və ya geri qaytarılıb.")
            return redirect("admin_deliveries")

        elif action == "update_shipping":
            new_status = request.POST.get("status", delivery.status)
            carrier = request.POST.get("carrier") or delivery.carrier
            courier_name = request.POST.get("courier_name", "").strip()
            courier_phone = request.POST.get("courier_phone", "").strip()
            tracking_code = request.POST.get("tracking_code", "").strip() or delivery.tracking_code or _generate_tracking_code(delivery.id)
            hub_notes = request.POST.get("hub_notes", "").strip()

            with transaction.atomic():
                delivery.status = new_status
                delivery.carrier = carrier
                delivery.courier_name = courier_name or delivery.courier_name
                delivery.courier_phone = courier_phone or delivery.courier_phone
                delivery.tracking_code = tracking_code
                if hub_notes:
                    delivery.hub_notes = hub_notes

                now = timezone.now()
                if new_status in ['RECEIVED_AT_HUB', 'SHIPPED_TO_BUYER', 'IN_TRANSIT', 'DELIVERED']:
                    if not delivery.received_at_hub_at:
                        delivery.received_at_hub_at = now
                    if not delivery.escrow_released:
                        delivery.save()
                        delivery.release_escrow_to_seller()
                if new_status in ['SHIPPED_TO_BUYER', 'IN_TRANSIT'] and not delivery.shipped_to_buyer_at:
                    delivery.shipped_to_buyer_at = now
                if new_status == 'DELIVERED' and not delivery.delivered_at:
                    delivery.delivered_at = now
                delivery.save()

                carrier_label = delivery.get_carrier_display() if delivery.carrier else "AuctionHub Kuryer"
                Notification.objects.create(
                    recipient=product.winner,
                    sender=request.user,
                    notification_type='delivery',
                    title=f"Çatdırılma yeniləndi: {delivery.get_status_display()}",
                    message=f"'{product.title}' — Daşıyıcı: {carrier_label}, İzləmə kodu: {delivery.tracking_code}.",
                    listing=product
                )
            messages.success(request, f"#{delivery.id} çatdırılma məlumatları yeniləndi: {delivery.get_status_display()}.")
            return redirect("admin_deliveries")

    status_filter = request.GET.get('status', '')
    deliveries_qs = Delivery.objects.select_related(
        'auction_result',
        'auction_result__listing',
        'auction_result__listing__creator',
        'auction_result__listing__winner',
    ).all()

    if status_filter:
        deliveries_qs = deliveries_qs.filter(status=status_filter)

    all_deliveries = Delivery.objects.all()
    escrow_held_total = all_deliveries.filter(escrow_released=False, escrow_refunded=False).aggregate(Sum('escrow_amount'))['escrow_amount__sum'] or Decimal('0.00')
    escrow_released_total = all_deliveries.filter(escrow_released=True).aggregate(Sum('seller_payout_amount'))['seller_payout_amount__sum'] or Decimal('0.00')
    commission_total = all_deliveries.filter(escrow_released=True).aggregate(Sum('commission_amount'))['commission_amount__sum'] or Decimal('0.00')

    return render(request, "auctions/admin_deliveries.html", {
        "deliveries": deliveries_qs,
        "status_filter": status_filter,
        "total_deliveries": all_deliveries.count(),
        "awaiting_hub_count": all_deliveries.filter(status__in=['AWAITING_SELLER_DROPOFF', 'SENT_TO_HUB']).count(),
        "at_hub_count": all_deliveries.filter(status='RECEIVED_AT_HUB').count(),
        "in_transit_count": all_deliveries.filter(status__in=['SHIPPED_TO_BUYER', 'IN_TRANSIT']).count(),
        "delivered_count": all_deliveries.filter(status='DELIVERED').count(),
        "escrow_held_total": escrow_held_total,
        "escrow_released_total": escrow_released_total,
        "commission_total": commission_total,
        "carrier_choices": Delivery.CARRIER_CHOICES,
        "status_choices": Delivery.STATUS_CHOICES,
    })


# ==============================================================================
# AYLİQ ABUNƏLİK PAKETLƏRİ (PULSUZ / EKONOM / SUPER / LİMİTSİZ)
# ==============================================================================
def plans_view(request):
    """Avto Qalereyalar və Satıcılar üçün Aylıq Abunəlik Paketləri."""
    plans_data = [
        {
            "code": "FREE",
            "name": "Pulsuz Paket",
            "price": Decimal("0.00"),
            "limit": "3 aktiv elan",
            "badge": "Başlanğıc",
            "color": "secondary",
            "features": [
                "Eyni anda 3 aktiv hərrac elanı",
                "Standart axtarış nəticələri",
                "Escrow və Anbar çatdırılma dəstəyi",
                "5% satış komissiyası",
            ],
        },
        {
            "code": "ECONOMY",
            "name": "Ekonom Paket",
            "price": Decimal("49.00"),
            "limit": "10 aktiv elan",
            "badge": "Avtosalonlar üçün",
            "color": "primary",
            "features": [
                "Eyni anda 10 aktiv hərrac elanı",
                "Avto Qalereyalar bölməsində yerləşdirmə",
                "Son 1 ədəd / Limitli buraxılış etiketləri",
                "Prioritet dəstək xidməti",
            ],
        },
        {
            "code": "SUPER",
            "name": "Super Paket",
            "price": Decimal("99.00"),
            "limit": "20 aktiv elan",
            "badge": "Ən Çox Seçilən",
            "color": "warning",
            "features": [
                "Eyni anda 20 aktiv hərrac elanı",
                "Avto Qalereyalar + VIN / Ekspertiza bloku",
                "Təsdiqlənmiş Qalereya nişanı",
                "Aylıq 1 pulsuz VIP önə çıxarma",
            ],
        },
        {
            "code": "UNLIMITED",
            "name": "Limitsiz Paket",
            "price": Decimal("199.00"),
            "limit": "Limitsiz elan",
            "badge": "Rəsmi Diler / PRO",
            "color": "danger",
            "features": [
                "Limitsiz sayda aktiv hərrac və avtomobil",
                "Satış komissiyası 5% yox, cəmi 2%!",
                "Rəsmi Diler / Qızılı Təsdiq nişanı",
                "VIP önə çıxarma və sponsor üstünlüyü",
                "Şəxsi menecer və korporativ hesabat",
            ],
        },
    ]

    if request.method == "POST":
        if not request.user.is_authenticated:
            messages.info(request, "Paket seçmək üçün əvvəlcə hesabınıza daxil olun.")
            return redirect("login")

        plan_code = request.POST.get("plan_code", "").strip().upper()
        if plan_code not in User.SUBSCRIPTION_PRICES:
            messages.error(request, "Yanlış paket seçimi.")
            return redirect("plans")

        price = User.SUBSCRIPTION_PRICES[plan_code]
        user = request.user

        if price > Decimal("0.00"):
            if user.deposit_balance < price:
                messages.error(
                    request,
                    f"Cüzdanınızda kifayət qədər vəsait yoxdur (Tələb olunan: {price} ₼, Balansınız: {user.deposit_balance} ₼). Zəhmət olmasa balansınızı artırın."
                )
                return redirect("wallet")

            with transaction.atomic():
                user.deposit_balance -= price
                user.subscription_plan = plan_code
                user.subscription_expires_at = timezone.now() + timezone.timedelta(days=30)
                if user.role == 'BUYER':
                    user.role = 'SELLER'
                user.save(update_fields=['deposit_balance', 'subscription_plan', 'subscription_expires_at', 'role'])

                WalletTransaction.objects.create(
                    user=user,
                    transaction_type='SUBSCRIPTION',
                    amount=-price,
                    balance_after=user.deposit_balance,
                    status='SUCCESS',
                    description=f"FireSale aylıq abunəlik paketi aktivləşdirildi: {user.get_subscription_plan_display()} (30 gün)"
                )
                Notification.objects.create(
                    recipient=user,
                    notification_type='payment',
                    title=f"Abunəlik paketi aktivləşdirildi: {plan_code}",
                    message=f"{price} ₼ ödənişlə 30 günlük {user.get_subscription_plan_display()} aktiv edildi."
                )
            messages.success(request, f"Təbriklər! {user.get_subscription_plan_display()} 30 gün müddətinə aktivləşdirildi.")
        else:
            user.subscription_plan = 'FREE'
            user.subscription_expires_at = None
            user.save(update_fields=['subscription_plan', 'subscription_expires_at'])
            messages.info(request, "Pulsuz paketə (3 aktiv elan) keçid edildi.")

        return redirect("plans")

    active_count = request.user.get_active_listings_count() if request.user.is_authenticated else 0
    listing_limit = request.user.get_listing_limit() if request.user.is_authenticated else 3

    return render(request, "auctions/plans.html", {
        "plans": plans_data,
        "active_count": active_count,
        "listing_limit": listing_limit,
    })


# ==============================================================================
# VIP ÖNƏ ÇIXARMA (ELAN REKLAMI / BOOST)
# ==============================================================================
@login_required
def promote_vip_view(request, listing_id):
    """Yalnız elanın öz sahibi elanını VIP olaraq önə çıxara bilər (3 gün: 10 ₼, 7 gün: 20 ₼, 30 gün: 50 ₼)."""
    listing_obj = get_object_or_404(Listing, pk=listing_id)
    if listing_obj.creator != request.user:
        messages.error(request, "Yalnız öz yerləşdirdiyiniz elanı VIP olaraq önə çıxara bilərsiniz.")
        return redirect("listing", listing_id=listing_id)

    if request.method == "POST":
        use_free_vip = request.POST.get("use_free_vip") == "1"
        user = request.user

        if use_free_vip and user.free_vip_credits > 0:
            days = 7
            with transaction.atomic():
                user.free_vip_credits -= 1
                user.save(update_fields=['free_vip_credits'])
                base_time = listing_obj.vip_until if (listing_obj.vip_until and listing_obj.vip_until > timezone.now()) else timezone.now()
                listing_obj.is_vip = True
                listing_obj.vip_until = base_time + timezone.timedelta(days=days)
                listing_obj.save(update_fields=['is_vip', 'vip_until'])
                Notification.objects.create(
                    recipient=user,
                    notification_type='payment',
                    title=f"Pulsuz VIP Aktivdir: '{listing_obj.title}'",
                    message="Bonus Çarxından qazandığınız Pulsuz VIP kuponu ilə elanınız 7 günlük önə çıxarıldı!",
                    listing=listing_obj
                )
            messages.success(request, f"Əla! Pulsuz VIP kuponunuzla '{listing_obj.title}' 7 günlük VIP olaraq önə çıxarıldı (0 ₼)!")
            return redirect("listing", listing_id=listing_id)

        vip_packages = {
            "3": (3, Decimal("10.00")),
            "7": (7, Decimal("20.00")),
            "30": (30, Decimal("50.00")),
        }
        days_key = request.POST.get("days", "7")
        days, price = vip_packages.get(days_key, (7, Decimal("20.00")))

        if user.deposit_balance < price:
            messages.error(
                request,
                f"VIP reklam üçün cüzdanınızda kifayət qədər vəsait yoxdur (Tələb olunan: {price} ₼, Balansınız: {user.deposit_balance} ₼)."
            )
            return redirect("wallet")

        with transaction.atomic():
            user.deposit_balance -= price
            user.save(update_fields=['deposit_balance'])

            base_time = listing_obj.vip_until if (listing_obj.vip_until and listing_obj.vip_until > timezone.now()) else timezone.now()
            listing_obj.is_vip = True
            listing_obj.vip_until = base_time + timezone.timedelta(days=days)
            listing_obj.save(update_fields=['is_vip', 'vip_until'])

            WalletTransaction.objects.create(
                user=user,
                transaction_type='VIP_PROMOTION',
                amount=-price,
                balance_after=user.deposit_balance,
                status='SUCCESS',
                listing=listing_obj,
                description=f"'{listing_obj.title}' elanı {days} günlük VIP önə çıxarıldı ({price} ₼)"
            )
            Notification.objects.create(
                recipient=user,
                notification_type='payment',
                title=f"VIP Reklam Aktivdir: '{listing_obj.title}'",
                message=f"Elanınız {days} gün müddətinə VIP statusu ilə bütün siyahıların ən başında göstəriləcək!",
                listing=listing_obj
            )

        messages.success(request, f"Əla! '{listing_obj.title}' elanı {days} günlük VIP olaraq önə çıxarıldı ({price} ₼)!")

    return redirect("listing", listing_id=listing_id)


# ==============================================================================
# ALICI RƏYLƏRİ VƏ 5 ULDUZ REYTİNQİ (REVIEWS)
# ==============================================================================
@login_required
def submit_review_view(request, listing_id):
    """Alıcıların satıcı və avto qalereyalar haqqında 1–5 ulduzlu rəyləri."""
    listing_obj = get_object_or_404(Listing, pk=listing_id)
    if listing_obj.creator == request.user:
        messages.error(request, "Öz elanınıza rəy yaza bilməzsiniz.")
        return redirect("listing", listing_id=listing_id)

    if request.method == "POST":
        try:
            rating = int(request.POST.get("rating", 5))
        except ValueError:
            rating = 5
        rating = max(1, min(5, rating))
        comment = request.POST.get("comment", "").strip()
        if not comment:
            messages.error(request, "Zəhmət olmasa rəy mətnini daxil edin.")
            return redirect("listing", listing_id=listing_id)

        Review.objects.update_or_create(
            reviewer=request.user,
            listing=listing_obj,
            defaults={
                "seller": listing_obj.creator,
                "rating": rating,
                "comment": comment,
            }
        )
        Notification.objects.create(
            recipient=listing_obj.creator,
            sender=request.user,
            notification_type='comment',
            title=f"Yeni {rating}★ rəy aldınız!",
            message=f"{request.user.username} '{listing_obj.title}' üçün {rating} ulduzlu rəy yazdı: \"{comment[:80]}\"",
            listing=listing_obj
        )
        messages.success(request, f"{rating} ulduzlu rəyiniz uğurla qeydə alındı!")

    return redirect("listing", listing_id=listing_id)


# ==============================================================================
# RƏSMİ HÜQUQİ SƏHİFƏLƏR (TERMS, PRIVACY, REFUND, ABOUT)
# ==============================================================================
def legal_view(request):
    """FireSale Rəsmi İstifadəçi Razılaşması, Məxfilik, Escrow/Refund və Əlaqə səhifəsi."""
    active_tab = request.GET.get("tab", "terms")
    return render(request, "auctions/legal.html", {"active_tab": active_tab})


def faq_view(request):
    """Tez-tez Verilən Suallar (FAQ) və Kömək Mərkəzi."""
    return render(request, "auctions/faq.html")


# ==============================================================================
# GÜNDƏLİK BONUS ÇARXI (LUCKY WHEEL — PULSUZ VIP & BALANS BONUSU)
# ==============================================================================
WHEEL_PRIZES = [
    {"index": 0, "label": "+5 ₼ Bonus", "type": "cash", "amount": Decimal("5.00"), "color": "#2563eb"},
    {"index": 1, "label": "Pulsuz VIP (7 gün)", "type": "vip", "amount": Decimal("0.00"), "color": "#f59e0b"},
    {"index": 2, "label": "+10 ₼ Bonus", "type": "cash", "amount": Decimal("10.00"), "color": "#10b981"},
    {"index": 3, "label": "Pulsuz VIP (7 gün)", "type": "vip", "amount": Decimal("0.00"), "color": "#ff4d00"},
    {"index": 4, "label": "+25 ₼ Bonus", "type": "cash", "amount": Decimal("25.00"), "color": "#8b5cf6"},
    {"index": 5, "label": "+2% Etibarlılıq", "type": "rep", "amount": Decimal("2.00"), "color": "#ec4899"},
]


@login_required
def lucky_wheel_view(request):
    """Gündəlik Bonus Çarxı səhifəsi."""
    user = request.user
    can_spin = True
    if not user.is_admin_user and user.last_wheel_spin_at:
        if (timezone.now() - user.last_wheel_spin_at).total_seconds() < 86400:
            can_spin = False

    return render(request, "auctions/lucky_wheel.html", {
        "can_spin": can_spin,
        "prizes": WHEEL_PRIZES,
    })


@login_required
def lucky_wheel_spin_api(request):
    """Bonus Çarxını fırladır və hədiyyəni (Balans / Pulsuz VIP / Etibarlılıq) dərhal hesaba əlavə edir."""
    if request.method != "POST":
        return JsonResponse({"ok": False, "error": "Yalnız POST sorğusu"}, status=405)

    user = request.user
    if not user.is_admin_user and user.last_wheel_spin_at:
        secs = (timezone.now() - user.last_wheel_spin_at).total_seconds()
        if secs < 86400:
            hours_left = int((86400 - secs) // 3600) + 1
            return JsonResponse({"ok": False, "error": f"Bu gün artıq fırlatmısınız. {hours_left} saat sonra yenidən cəhd edin!"}, status=400)

    import random
    prize = random.choice(WHEEL_PRIZES)

    with transaction.atomic():
        user.last_wheel_spin_at = timezone.now()
        if prize["type"] == "cash":
            user.deposit_balance += prize["amount"]
            user.save(update_fields=['deposit_balance', 'last_wheel_spin_at'])
            WalletTransaction.objects.create(
                user=user,
                transaction_type='DEPOSIT',
                amount=prize["amount"],
                balance_after=user.deposit_balance,
                status='SUCCESS',
                description=f"FireSale Gündəlik Bonus Çarxı hədiyyəsi: {prize['label']}"
            )
            detail_msg = f"Təbriklər! Cüzdanınıza +{prize['amount']} ₼ bonus əlavə edildi!"
        elif prize["type"] == "vip":
            user.free_vip_credits += 1
            user.save(update_fields=['free_vip_credits', 'last_wheel_spin_at'])
            detail_msg = "Təbriklər! 1 ədəd PULSUZ VIP Kuponu (7 günlük) qazandınız! İstənilən elanınızda 0 ₼ ilə aktivləşdirə bilərsiniz."
        else:
            user.reputation_score = min(Decimal('100.00'), user.reputation_score + prize["amount"])
            user.save(update_fields=['reputation_score', 'last_wheel_spin_at'])
            detail_msg = f"Təbriklər! Etibarlılıq balınız +2% artaraq {user.reputation_score}% oldu!"

        Notification.objects.create(
            recipient=user,
            notification_type='payment',
            title=f"Bonus Çarxı Hədiyyəsi: {prize['label']}",
            message=detail_msg,
        )

    return JsonResponse({
        "ok": True,
        "index": prize["index"],
        "label": prize["label"],
        "message": detail_msg,
        "new_balance": str(user.deposit_balance),
        "free_vip_credits": user.free_vip_credits,
    })


# ==============================================================================
# 1. İNDİ AL (BUY IT NOW) — 1 KLİKLƏ DƏRHAL SATIN ALMA
# ==============================================================================
@login_required
def buy_now_view(request, listing_id):
    """Hərracın bitməsini gözləmədən sabit 'İndi Al' qiyməti ilə dərhal satın alma."""
    product = get_object_or_404(Listing, pk=listing_id)
    if request.method != "POST":
        return redirect("listing", listing_id=product.id)

    if not product.is_active:
        messages.error(request, "Bu hərrac artıq başa çatıb.")
        return redirect("listing", listing_id=product.id)

    if not product.buy_now_price:
        messages.error(request, "Bu elan üçün 'İndi Al' qiyməti təyin edilməyib.")
        return redirect("listing", listing_id=product.id)

    if product.creator == request.user:
        messages.error(request, "Öz elanınızı satın ala bilməzsiniz.")
        return redirect("listing", listing_id=product.id)

    with transaction.atomic():
        winning_bid = Bid.objects.create(
            bidder=request.user,
            listing=product,
            amount=product.buy_now_price
        )
        product.is_active = False
        product.winner = request.user
        product.save(update_fields=['is_active', 'winner'])

        AuctionResult.objects.update_or_create(
            listing=product,
            defaults={'winning_bid': winning_bid, 'payment_status': 'PENDING'}
        )

        Notification.objects.create(
            recipient=product.creator,
            sender=request.user,
            notification_type='won',
            title=f"'{product.title}' İndi Al qiyməti ilə satıldı!",
            message=f"{request.user.username} məhsulunuzu {product.buy_now_price} ₼ 'İndi Al' qiyməti ilə dərhal satın aldı.",
            listing=product
        )
        Notification.objects.create(
            recipient=request.user,
            sender=product.creator,
            notification_type='won',
            title=f"Təbriklər! '{product.title}' məhsulunu İndi Al ilə aldınız!",
            message=f"{product.buy_now_price} ₼ qiyməti ilə sifarişiniz yaradıldı. Ödəniş və kuryer/karqo seçimini tamamlayın.",
            listing=product
        )

    messages.success(request, f"Təbriklər! '{product.title}' {product.buy_now_price} ₼ 'İndi Al' qiyməti ilə sizin oldu. İndi ödəniş və çatdırılmanı tamamlayın.")
    return redirect("checkout", listing_id=product.id)


# ==============================================================================
# 2. AVTOMATİK RƏSMİ PDF QƏBZ / ALQI-SATQI AKTI (REPORTLAB)
# ==============================================================================
@login_required
def download_receipt_pdf_view(request, listing_id):
    """Ödənilmiş sifariş üçün rəsmi FireSale PDF Alqı-Satqı Qəbzi yaradır."""
    import io
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas

    product = get_object_or_404(Listing.objects.select_related('creator', 'winner'), pk=listing_id)
    auction_result = get_object_or_404(AuctionResult, listing=product)
    if request.user not in [product.winner, product.creator] and not request.user.is_admin_user:
        messages.error(request, "Bu qəbzi yükləmək üçün icazəniz yoxdur.")
        return redirect("index")

    delivery = getattr(auction_result, 'delivery', None)

    def ascii_safe(text):
        repl = {
            'ə': 'e', 'Ə': 'E', 'ğ': 'g', 'Ğ': 'G', 'ı': 'i', 'İ': 'I',
            'ö': 'o', 'Ö': 'O', 'ü': 'u', 'Ü': 'U', 'ş': 's', 'Ş': 'S',
            'ç': 'c', 'Ç': 'C', '₼': 'AZN',
        }
        s = str(text or '')
        for k, v in repl.items():
            s = s.replace(k, v)
        return s.encode('ascii', 'ignore').decode('ascii')

    buf = io.BytesIO()
    p = canvas.Canvas(buf, pagesize=A4)
    width, height = A4

    # Header band
    p.setFillColorRGB(0.06, 0.09, 0.16)
    p.rect(0, height - 95, width, 95, fill=True, stroke=False)
    p.setFillColorRGB(1, 0.42, 0)
    p.setFont("Helvetica-Bold", 24)
    p.drawString(45, height - 52, "FireSale")
    p.setFillColorRGB(1, 1, 1)
    p.setFont("Helvetica", 11)
    p.drawString(45, height - 74, "Resmi Elektron Alqi-Satqi Qebzi ve Escrow Akti (firesale.az)")
    p.setFont("Helvetica-Bold", 11)
    p.drawRightString(width - 45, height - 55, f"Sifaris #FS-{auction_result.id:05d}")
    p.setFont("Helvetica", 9)
    p.drawRightString(width - 45, height - 72, f"Tarix: {(auction_result.paid_at or timezone.now()).strftime('%d.%m.%Y %H:%M')}")

    y = height - 135
    p.setFillColorRGB(0.1, 0.1, 0.1)
    p.setFont("Helvetica-Bold", 13)
    p.drawString(45, y, "1. Mehsul ve Teref Melumatlari")
    y -= 24
    p.setFont("Helvetica", 11)
    rows = [
        ("Mehsulun adi:", ascii_safe(product.title)),
        ("Satici / Qalereya:", ascii_safe(product.gallery_name or product.seller_name or product.creator.username)),
        ("Alici (Qalib):", ascii_safe(product.winner.get_full_name() or product.winner.username) if product.winner else "-"),
        ("Odenis Statusu:", ascii_safe(auction_result.get_payment_status_display())),
        ("Catdirilma Unvani:", ascii_safe(f"{auction_result.delivery_city or ''}, {auction_result.delivery_address or ''} ({auction_result.delivery_phone or ''})")),
    ]
    for label, val in rows:
        p.setFont("Helvetica-Bold", 10)
        p.drawString(50, y, label)
        p.setFont("Helvetica", 10)
        p.drawString(185, y, val[:72])
        y -= 20

    y -= 15
    p.setFont("Helvetica-Bold", 13)
    p.drawString(45, y, "2. Maliyye, Komissiya ve Catdirilma")
    y -= 24
    price = auction_result.winning_bid.amount if auction_result.winning_bid else product.starting_bid
    fee = delivery.delivery_fee if delivery else Decimal("0.00")
    total = price + fee
    rate = delivery.commission_rate if (delivery and delivery.commission_rate) else product.creator.get_commission_rate()
    commission = delivery.commission_amount if (delivery and delivery.commission_amount) else (price * rate / Decimal("100.00")).quantize(Decimal("0.01"))
    fin_rows = [
        ("Mehsul Qiymeti:", f"{price} AZN"),
        ("Kuryer / Karqo Haqqi:", f"{fee} AZN"),
        ("Yekun Odenilen Mebleg:", f"{total} AZN"),
        (f"FireSale Komissiyasi ({rate}%):", f"{commission} AZN"),
        ("Escrow Statusu:", "Saticiya kocurulub" if (delivery and delivery.escrow_released) else ("Aliciya geri qaytarilib" if (delivery and delivery.escrow_refunded) else "Platforma Escrow hesabinda qorunur")),
        ("Izleme Kodu:", ascii_safe(delivery.tracking_code if (delivery and delivery.tracking_code) else "Anbara catdiqda teyin edilecek")),
        ("Dasiyici / Kuryer:", ascii_safe(delivery.get_carrier_display() if (delivery and delivery.carrier) else "FireSale Anbar Catdirilma")),
    ]
    for label, val in fin_rows:
        p.setFont("Helvetica-Bold", 10)
        p.drawString(50, y, label)
        p.setFont("Helvetica", 10)
        p.drawString(215, y, val)
        y -= 20

    y -= 30
    p.setStrokeColorRGB(0.85, 0.85, 0.85)
    p.line(45, y, width - 45, y)
    y -= 20
    p.setFont("Helvetica-Oblique", 9)
    p.setFillColorRGB(0.4, 0.4, 0.4)
    p.drawString(45, y, "Bu sened FireSale (firesale.az) platformasi terefinden avtomatik elektron qaydada yaradilmisdir.")

    p.showPage()
    p.save()
    buf.seek(0)
    response = HttpResponse(buf.getvalue(), content_type="application/pdf")
    response["Content-Disposition"] = f'attachment; filename="FireSale_Qebz_{auction_result.id}.pdf"'
    return response


# ==============================================================================
# 3. ALICI-SATICI DAXİLİ MESAJLAŞMA (CHAT)
# ==============================================================================
@login_required
def messages_inbox_view(request):
    """İstifadəçinin bütün daxili mesajlaşma (Chat) söhbətləri."""
    user = request.user
    msgs = DirectMessage.objects.filter(Q(sender=user) | Q(recipient=user)).select_related('sender', 'recipient', 'listing').order_by('-created_at')
    peers = []
    seen = set()
    for m in msgs:
        other = m.recipient if m.sender_id == user.id else m.sender
        if other.id not in seen:
            seen.add(other.id)
            unread = DirectMessage.objects.filter(sender=other, recipient=user, is_read=False).count()
            peers.append({"user": other, "last_msg": m, "unread": unread})

    return render(request, "auctions/messages_chat.html", {
        "peers": peers,
        "active_peer": None,
        "thread_messages": [],
    })


@login_required
def messages_thread_view(request, username):
    """Konkret satıcı / alıcı ilə canlı mesajlaşma səhifəsi."""
    user = request.user
    other = get_object_or_404(User, username=username)
    listing_id = request.GET.get("listing") or request.POST.get("listing_id")
    linked_listing = Listing.objects.filter(pk=listing_id).first() if listing_id else None

    if request.method == "POST":
        body = request.POST.get("body", "").strip()
        if body and other != user:
            DirectMessage.objects.create(
                sender=user,
                recipient=other,
                listing=linked_listing,
                body=body,
            )
            Notification.objects.create(
                recipient=other,
                sender=user,
                notification_type='comment',
                title=f"Yeni mesaj: {user.username}",
                message=body[:120],
                listing=linked_listing,
            )
        return redirect("messages_thread", username=other.username)

    # Oxunmamışları oxunmuş kimi işarələ
    DirectMessage.objects.filter(sender=other, recipient=user, is_read=False).update(is_read=True)

    thread_messages = DirectMessage.objects.filter(
        Q(sender=user, recipient=other) | Q(sender=other, recipient=user)
    ).select_related('sender', 'recipient', 'listing').order_by('created_at')

    msgs = DirectMessage.objects.filter(Q(sender=user) | Q(recipient=user)).select_related('sender', 'recipient').order_by('-created_at')
    peers = []
    seen = set()
    for m in msgs:
        p_user = m.recipient if m.sender_id == user.id else m.sender
        if p_user.id not in seen:
            seen.add(p_user.id)
            unread = DirectMessage.objects.filter(sender=p_user, recipient=user, is_read=False).count()
            peers.append({"user": p_user, "last_msg": m, "unread": unread})
    if other.id not in seen and other.id != user.id:
        peers.insert(0, {"user": other, "last_msg": None, "unread": 0})

    return render(request, "auctions/messages_chat.html", {
        "peers": peers,
        "active_peer": other,
        "thread_messages": thread_messages,
        "linked_listing": linked_listing,
    })


@login_required
def chat_api_conversations(request):
    """Sağ alt üzən Chat (İtemsatış tərzi) üçün söhbətlər siyahısı JSON API."""
    user = request.user
    msgs = DirectMessage.objects.filter(Q(sender=user) | Q(recipient=user)).select_related('sender', 'recipient').order_by('-created_at')
    peers = []
    seen = set()
    for m in msgs:
        other = m.recipient if m.sender_id == user.id else m.sender
        if other.id not in seen:
            seen.add(other.id)
            unread = DirectMessage.objects.filter(sender=other, recipient=user, is_read=False).count()
            peers.append({
                "username": other.username,
                "name": other.get_full_name() or other.username,
                "avatar": other.avatar.url if other.avatar else "",
                "initial": other.username[:1].upper(),
                "last_body": m.body[:60],
                "last_time": timezone.localtime(m.created_at).strftime("%H:%M"),
                "unread": unread,
            })

    # Əgər hələ söhbət yoxdursa, avtosalonlar və aktiv satıcıları təklif et
    suggested = []
    if len(peers) < 4:
        for u in User.objects.exclude(id=user.id).exclude(id__in=seen).filter(role__in=['SELLER', 'ADMIN']).order_by('-reputation_score')[:5]:
            suggested.append({
                "username": u.username,
                "name": u.get_full_name() or u.username,
                "avatar": u.avatar.url if u.avatar else "",
                "initial": u.username[:1].upper(),
                "role": u.get_role_display(),
            })

    total_unread = DirectMessage.objects.filter(recipient=user, is_read=False).count()
    return JsonResponse({"peers": peers, "suggested": suggested, "total_unread": total_unread})


@login_required
def chat_api_thread(request, username):
    """Sağ alt üzən Chat üçün mesajları oxumaq və anında göndərmək JSON API."""
    user = request.user
    other = get_object_or_404(User, username=username)

    if request.method == "POST":
        body = request.POST.get("body", "").strip()
        if body and other != user:
            m = DirectMessage.objects.create(sender=user, recipient=other, body=body)
            Notification.objects.create(
                recipient=other,
                sender=user,
                notification_type='comment',
                title=f"Yeni mesaj: {user.username}",
                message=body[:120],
            )
            return JsonResponse({
                "ok": True,
                "message": {
                    "id": m.id,
                    "is_me": True,
                    "body": m.body,
                    "time": timezone.localtime(m.created_at).strftime("%H:%M"),
                }
            })
        return JsonResponse({"ok": False}, status=400)

    DirectMessage.objects.filter(sender=other, recipient=user, is_read=False).update(is_read=True)
    thread = DirectMessage.objects.filter(
        Q(sender=user, recipient=other) | Q(sender=other, recipient=user)
    ).order_by('created_at')[:60]

    data = [
        {
            "id": m.id,
            "is_me": m.sender_id == user.id,
            "body": m.body,
            "time": timezone.localtime(m.created_at).strftime("%H:%M"),
        }
        for m in thread
    ]
    return JsonResponse({
        "peer": {
            "username": other.username,
            "name": other.get_full_name() or other.username,
            "role": other.get_role_display(),
        },
        "messages": data,
    })


# ==============================================================================
# 4. ADMİN ANALİTİKA & MALİYYƏ GƏLİR DASHBOARD-U
# ==============================================================================
@login_required
def admin_analytics_view(request):
    """Adminlər üçün FireSale Biznes, Gəlir (Komissiya + VIP + Abunəlik) və Hərrac Analitikası."""
    if not request.user.is_admin_user:
        messages.error(request, "Bu bölməyə daxil olmaq üçün Administrator icazəniz olmalıdır.")
        return redirect("index")

    commission_revenue = Delivery.objects.filter(escrow_released=True).aggregate(Sum('commission_amount'))['commission_amount__sum'] or Decimal('0.00')
    vip_revenue = abs(WalletTransaction.objects.filter(transaction_type='VIP_PROMOTION', status='SUCCESS').aggregate(Sum('amount'))['amount__sum'] or Decimal('0.00'))
    sub_revenue = abs(WalletTransaction.objects.filter(transaction_type='SUBSCRIPTION', status='SUCCESS').aggregate(Sum('amount'))['amount__sum'] or Decimal('0.00'))
    delivery_fee_revenue = Delivery.objects.filter(escrow_refunded=False).aggregate(Sum('delivery_fee'))['delivery_fee__sum'] or Decimal('0.00')
    total_platform_revenue = commission_revenue + vip_revenue + sub_revenue + delivery_fee_revenue

    total_gmv = AuctionResult.objects.filter(payment_status='PAID').aggregate(Sum('winning_bid__amount'))['winning_bid__amount__sum'] or Decimal('0.00')
    total_users = User.objects.count()
    total_listings = Listing.objects.count()
    active_listings = Listing.objects.filter(is_active=True).count()
    auto_gallery_count = Listing.objects.filter(Q(is_auto_gallery=True) | Q(category='vehicles')).count()
    vip_listings_count = Listing.objects.filter(is_vip=True, is_active=True).count()
    total_bids = Bid.objects.count()

    top_listings = Listing.objects.annotate(num_bids=Count('bids')).select_related('creator').order_by('-num_bids', '-created_at')[:6]
    cat_map = dict(Listing.CATEGORY_CHOICES)
    cat_stats = [
        {"label": cat_map.get(row['category'], 'Digər'), "count": row['c']}
        for row in Listing.objects.values('category').annotate(c=Count('id')).order_by('-c')
    ]

    return render(request, "auctions/admin_analytics.html", {
        "commission_revenue": commission_revenue,
        "vip_revenue": vip_revenue,
        "sub_revenue": sub_revenue,
        "delivery_fee_revenue": delivery_fee_revenue,
        "total_platform_revenue": total_platform_revenue,
        "total_gmv": total_gmv,
        "total_users": total_users,
        "total_listings": total_listings,
        "active_listings": active_listings,
        "auto_gallery_count": auto_gallery_count,
        "vip_listings_count": vip_listings_count,
        "total_bids": total_bids,
        "top_listings": top_listings,
        "cat_stats": cat_stats,
    })
