from django.conf import settings
from django.contrib import admin
from django.urls import include, path, re_path
from django.views.static import serve

admin.site.site_header = 'TheFinSkool Administration'
admin.site.site_title = 'TheFinSkool Admin'
admin.site.index_title = 'Course, Lesson & Order Management'

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('apps.catalog.urls')),
    path('accounts/', include('apps.accounts.urls')),
    path('cart/', include('apps.cart.urls')),
    path('orders/', include('apps.orders.urls')),
    path('library/', include('apps.library.urls')),
    # Public thumbnails only; paid video files stay behind /library/stream/<id>/.
    re_path(
        r'^media/lessons/thumbnails/(?P<path>.*)$',
        serve,
        {'document_root': settings.MEDIA_ROOT / 'lessons' / 'thumbnails'},
    ),
]
