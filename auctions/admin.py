from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import User, Listing, ProductImage, Bid, AuctionResult, Delivery, Notification, Comment, Watchlist, Follow, Report, Review, DirectMessage


class UserAdmin(BaseUserAdmin):
    list_display = ('username', 'email', 'role', 'subscription_plan', 'status', 'deposit_balance', 'reputation_score', 'phone', 'is_staff')
    list_filter = ('role', 'subscription_plan', 'status', 'is_staff', 'is_superuser')
    search_fields = ('username', 'email', 'phone')
    fieldsets = BaseUserAdmin.fieldsets + (
        ('FireSale Məlumatları', {'fields': ('phone', 'role', 'subscription_plan', 'subscription_expires_at', 'status', 'deposit_balance', 'reputation_score')}),
    )


class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 1


class ListingAdmin(admin.ModelAdmin):
    list_display = ('title', 'creator', 'category', 'is_expert_verified', 'is_auto_gallery', 'gallery_name', 'starting_bid', 'reserve_price', 'current_bid', 'is_active', 'winner')
    list_filter = ('is_active', 'is_expert_verified', 'is_auto_gallery', 'gallery_tag', 'category', 'created_at')
    search_fields = ('title', 'description', 'creator__username', 'seller_name', 'gallery_name')
    inlines = [ProductImageInline]


class BidAdmin(admin.ModelAdmin):
    list_display = ('listing', 'bidder', 'amount', 'created_at')
    list_filter = ('created_at',)
    search_fields = ('listing__title', 'bidder__username')


class AuctionResultAdmin(admin.ModelAdmin):
    list_display = ('listing', 'winning_bid', 'payment_status', 'closed_at')
    list_filter = ('payment_status', 'closed_at')
    search_fields = ('listing__title', 'winning_bid__bidder__username')


class DeliveryAdmin(admin.ModelAdmin):
    list_display = ('id', 'auction_result', 'delivery_method', 'delivery_fee', 'status', 'escrow_amount', 'escrow_released', 'carrier', 'tracking_code', 'updated_at')
    list_filter = ('status', 'delivery_method', 'escrow_released', 'carrier')
    search_fields = ('tracking_code', 'courier_name', 'auction_result__listing__title')
    readonly_fields = ('created_at', 'updated_at', 'escrow_released_at', 'sent_to_hub_at', 'received_at_hub_at', 'shipped_to_buyer_at', 'delivered_at')


class NotificationAdmin(admin.ModelAdmin):
    list_display = ('recipient', 'notification_type', 'title', 'is_read', 'created_at')
    list_filter = ('notification_type', 'is_read', 'created_at')
    search_fields = ('recipient__username', 'title', 'message')


class ReportAdmin(admin.ModelAdmin):
    list_display = ('title', 'report_type', 'reporter', 'listing', 'status', 'created_at')
    list_filter = ('status', 'report_type', 'created_at')
    search_fields = ('title', 'description', 'reporter__username', 'reporter_email', 'listing__title')
    readonly_fields = ('created_at', 'updated_at')
    fieldsets = (
        ('Şikayət / Xəta Məlumatları', {'fields': ('title', 'report_type', 'description', 'screenshot', 'listing')}),
        ('Bildirən Şəxs', {'fields': ('reporter', 'reporter_email')}),
        ('İdarəetmə və Nəticə', {'fields': ('status', 'admin_notes', 'created_at', 'updated_at')}),
    )


admin.site.register(User, UserAdmin)
admin.site.register(Listing, ListingAdmin)
admin.site.register(ProductImage)
admin.site.register(Bid, BidAdmin)
admin.site.register(AuctionResult, AuctionResultAdmin)
admin.site.register(Delivery, DeliveryAdmin)
admin.site.register(Notification, NotificationAdmin)
admin.site.register(Comment)
admin.site.register(Watchlist)
admin.site.register(Follow)
admin.site.register(Report, ReportAdmin)
admin.site.register(Review)
admin.site.register(DirectMessage)
