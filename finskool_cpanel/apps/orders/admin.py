from django.contrib import admin

from .models import Order, OrderItem


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ('lesson', 'unit_price_usd')
    can_delete = False


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = (
        'order_number',
        'user',
        'receipt_email',
        'total_usd',
        'status',
        'payment_provider',
        'created_at',
    )
    list_filter = ('status', 'payment_provider', 'created_at')
    search_fields = ('order_number', 'user__email', 'receipt_email', 'provider_reference')
    readonly_fields = ('order_number', 'provider_reference', 'created_at')
    inlines = [OrderItemInline]
