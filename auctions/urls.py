from django.urls import path, re_path
from django.conf import settings
from django.conf.urls.static import static
from django.views.static import serve
from . import views

urlpatterns = [
    path("", views.index, name="index"),
    path("login", views.login_view, name="login"),
    path("logout", views.logout_view, name="logout"),
    path("register", views.register, name="register"),
    path("auth/google/login/", views.google_oauth_login, name="google_oauth_login"),
    path("auth/google/callback/", views.google_oauth_callback, name="google_oauth_callback"),
    path("auth/social/<str:provider>/", views.social_auth_view, name="social_auth"),
    path("set-language/<str:lang_code>/", views.set_language_view, name="set_language"),
    path("create/", views.create_listing, name="create"),
    path("listing/<int:listing_id>", views.listing, name="listing"),
    path("listing/<int:listing_id>/live-bids/", views.listing_live_bids, name="listing_live_bids"),
    path("watchlist/", views.watchlist, name="watchlist"),
    path("categories/", views.categories, name="categories"),
    path("auto-galleries/", views.auto_galleries_view, name="auto_galleries"),
    path("archive/", views.archive_view, name="archive"),
    path("leaderboard/", views.leaderboard_view, name="leaderboard"),
    path("lucky-wheel/", views.lucky_wheel_view, name="lucky_wheel"),
    path("lucky-wheel/spin/", views.lucky_wheel_spin_api, name="lucky_wheel_spin"),
    path("listing/<int:listing_id>/certificate/", views.listing_certificate_view, name="listing_certificate"),
    path("manage/verify-listing/<int:listing_id>/", views.toggle_expert_verified_view, name="toggle_expert_verified"),
    path("plans/", views.plans_view, name="plans"),
    path("legal/", views.legal_view, name="legal"),
    path("faq/", views.faq_view, name="faq"),
    path("listing/<int:listing_id>/vip/", views.promote_vip_view, name="promote_vip"),
    path("listing/<int:listing_id>/review/", views.submit_review_view, name="submit_review"),
    path("listing/<int:listing_id>/buy-now/", views.buy_now_view, name="buy_now"),
    path("checkout/<int:listing_id>/receipt.pdf", views.download_receipt_pdf_view, name="download_receipt_pdf"),
    path("messages/", views.messages_inbox_view, name="messages_inbox"),
    path("messages/<str:username>/", views.messages_thread_view, name="messages_thread"),
    path("api/chat/conversations/", views.chat_api_conversations, name="chat_api_conversations"),
    path("api/chat/thread/<str:username>/", views.chat_api_thread, name="chat_api_thread"),
    
    # Profile & Social
    path("profile/", views.profile_view, name="my_profile"),
    path("profile/<str:username>/", views.profile_view, name="profile"),
    path("users/", views.users_search, name="users_search"),
    path("follow/<int:user_id>/", views.toggle_follow, name="toggle_follow"),
    
    # Notifications
    path("notifications/", views.notifications_view, name="notifications"),
    path("notifications/read/<int:notif_id>/", views.mark_notification_read, name="mark_notification_read"),
    path("notifications/read-all/", views.mark_all_notifications_read, name="mark_all_notifications_read"),

    # Wallet & Checkout
    path("wallet/", views.wallet_view, name="wallet"),
    path("checkout/<int:listing_id>/", views.checkout_view, name="checkout"),

    # Report & Bug reporting
    path("report/", views.report_issue, name="report_issue"),
    path("report/listing/<int:listing_id>/", views.report_issue, name="report_listing"),
    path("manage/reports/", views.admin_reports_view, name="admin_reports"),
    path("manage/deliveries/", views.admin_deliveries_view, name="admin_deliveries"),
    path("manage/analytics/", views.admin_analytics_view, name="admin_analytics"),
    path("manage/email-preview/", views.welcome_email_preview, name="welcome_email_preview"),

    # Admin actions (FT-7)
    path("manage/toggle-user/<int:user_id>/", views.toggle_user_status, name="toggle_user_status"),
    path("manage/cancel-listing/<int:listing_id>/", views.cancel_listing, name="cancel_listing"),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
else:
    urlpatterns += [
        re_path(r'^media/(?P<path>.*)$', serve, {'document_root': settings.MEDIA_ROOT}),
    ]
