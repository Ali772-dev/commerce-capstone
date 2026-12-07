from .models import Notification, Listing, DirectMessage, Bid
from .translations import SUPPORTED_LANGUAGES, SUPPORTED_LANG_CODES, TRANSLATIONS


def notifications_processor(request):
    lang = request.session.get('site_lang') or request.COOKIES.get('firesale_lang') or 'az'
    if lang not in SUPPORTED_LANG_CODES:
        lang = 'az'

    current_lang_obj = next((item for item in SUPPORTED_LANGUAGES if item['code'] == lang), SUPPORTED_LANGUAGES[0])

    latest_bids = Bid.objects.select_related('listing', 'bidder').filter(listing__is_active=True).order_by('-created_at')[:8]

    context = {
        'current_lang': lang,
        'current_lang_obj': current_lang_obj,
        'supported_languages': SUPPORTED_LANGUAGES,
        'nav_categories': Listing.CATEGORY_CHOICES,
        'live_ticker_bids': latest_bids,
        't': TRANSLATIONS.get(lang, TRANSLATIONS['az']),
        'unread_notifications_count': 0,
        'unread_messages_count': 0,
        'latest_notifications': [],
    }

    if hasattr(request, 'user') and request.user.is_authenticated:
        unread_notifications = Notification.objects.filter(recipient=request.user, is_read=False)
        context['unread_notifications_count'] = unread_notifications.count()
        context['latest_notifications'] = Notification.objects.filter(recipient=request.user).order_by('-created_at')[:5]
        context['unread_messages_count'] = DirectMessage.objects.filter(recipient=request.user, is_read=False).count()

    return context
