import logging
import threading

from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.utils import timezone

logger = logging.getLogger(__name__)


def build_welcome_email_context(user, site_url="https://firesale-az.onrender.com", auth_method="google"):
    from .models import Listing

    now = timezone.now()
    featured_listings = list(
        Listing.objects.filter(is_active=True, end_time__gt=now)
        .order_by("-is_vip", "-created_at")[:3]
    )
    display_name = (user.get_full_name() or "").strip() or user.username
    return {
        "user": user,
        "display_name": display_name,
        "site_url": site_url.rstrip("/"),
        "auth_method": auth_method,
        "featured_listings": featured_listings,
    }


def _deliver_welcome_email(subject, text_body, html_body, recipient_email):
    try:
        msg = EmailMultiAlternatives(
            subject=subject,
            body=text_body,
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=[recipient_email],
        )
        msg.attach_alternative(html_body, "text/html")
        msg.send(fail_silently=False)
        return True, None
    except Exception as exc:
        logger.warning("Welcome email failed for %s: %s", recipient_email, exc)
        return False, str(exc)


def send_welcome_email(user, request=None, auth_method="google", async_send=True):
    """Qeydiyyatdan keçən istifadəçiyə FireSale Xoş Gəlmisiniz HTML e-poçtu göndərir."""
    recipient = (getattr(user, "email", "") or "").strip()
    if not recipient:
        return False, "İstifadəçinin e-poçt ünvanı yoxdur."

    if request is not None:
        site_url = request.build_absolute_uri("/").rstrip("/")
        if "onrender.com" in site_url and site_url.startswith("http://"):
            site_url = site_url.replace("http://", "https://", 1)
    else:
        site_url = "https://firesale-az.onrender.com"

    context = build_welcome_email_context(user, site_url=site_url, auth_method=auth_method)
    subject = f"🔥 FireSale-ə Xoş Gəlmisiniz, {context['display_name']}!"
    html_body = render_to_string("auctions/emails/welcome_email.html", context)
    text_body = (
        f"Xoş gəlmisiniz, {context['display_name']}!\n\n"
        f"FireSale onlayn hərrac platformasına uğurla qoşuldunuz (@{user.username}).\n"
        f"İlkin depozit balansınız: {user.deposit_balance} AZN\n\n"
        f"Xüsusi təkliflər:\n"
        f"- Gündəlik Şans Çarxı: Pulsuz VIP və bonus qazanın ({site_url}/lucky-wheel/)\n"
        f"- Canlı Hərraclar: {site_url}/auctions/\n"
        f"- Abunəlik Planları (Unlimited plan cəmi 2% komissiya): {site_url}/plans/\n\n"
        f"Platforma Qaydaları:\n"
        f"1. Verilən hər təklif rəsmi öhdəlikdir.\n"
        f"2. Bütün ödənişləri yalnız FireSale Escrow sistemi üzərindən edin.\n"
        f"3. Süni qiymət artırma və saxta elan qadağandır.\n"
        f"Tam qaydalar: {site_url}/legal/\n\n"
        f"— FireSale Azerbaijan Komandası"
    )

    if async_send:
        threading.Thread(
            target=_deliver_welcome_email,
            args=(subject, text_body, html_body, recipient),
            daemon=True,
        ).start()
        return True, None
    return _deliver_welcome_email(subject, text_body, html_body, recipient)
