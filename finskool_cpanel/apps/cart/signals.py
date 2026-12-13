from django.contrib.auth.signals import user_logged_in
from django.dispatch import receiver

from .services import merge_session_cart_to_user


@receiver(user_logged_in)
def handle_user_logged_in(sender, request, user, **kwargs):
    """Merge any anonymous guest cart into the user's cart upon login/signup."""
    if request is not None:
        merge_session_cart_to_user(request, user)
