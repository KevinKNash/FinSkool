from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.template.loader import render_to_string
from django.urls import reverse
from django.views.decorators.http import require_GET, require_POST

from apps.cart.services import get_cart_summary

from .models import Order
from .services import CheckoutError, checkout_cart


def _wants_json(request):
    accept = request.headers.get('Accept', '')
    return (
        request.headers.get('X-Requested-With') == 'XMLHttpRequest'
        or 'application/json' in accept
    )


@require_POST
def checkout_view(request):
    """Complete a demo order from the authenticated user's cart."""
    if not request.user.is_authenticated:
        if _wants_json(request):
            return JsonResponse(
                {
                    'ok': False,
                    'auth_required': True,
                    'error': 'Please log in or create an account to complete checkout.',
                },
                status=401,
            )
        return redirect(f"{reverse('accounts:login')}?next=/")

    receipt_email = request.POST.get('receipt_email') or request.user.email
    try:
        order = checkout_cart(request.user, receipt_email)
    except CheckoutError as exc:
        if _wants_json(request):
            return JsonResponse({'ok': False, 'error': str(exc)}, status=400)
        messages.error(request, str(exc))
        return redirect('/')

    receipt_url = reverse('orders:receipt', args=[order.order_number])
    if _wants_json(request):
        _, items, _, count, total = get_cart_summary(request)
        drawer_html = render_to_string(
            'partials/_cart_drawer_inner.html',
            {'cart_items': items, 'cart_count': count, 'cart_total': total},
            request=request,
        )
        return JsonResponse(
            {
                'ok': True,
                'order_number': order.order_number,
                'receipt_url': receipt_url,
                'cart_count': count,
                'drawer_html': drawer_html,
                'message': f'Order {order.order_number} complete! Lessons unlocked.',
            }
        )

    messages.success(request, f'Order {order.order_number} complete!')
    return redirect(receipt_url)


@login_required
@require_GET
def receipt_view(request, order_number):
    """Show the order receipt and unlocked lessons to the order owner or staff."""
    order = get_object_or_404(
        Order.objects.prefetch_related('items__lesson__course'),
        order_number=order_number,
    )
    if order.user_id != request.user.id and not request.user.is_staff:
        raise Http404('Order not found.')

    return render(request, 'orders/receipt.html', {'order': order})
