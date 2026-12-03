from django.conf import settings
from django.contrib import admin
from django.urls import include, path

from apps.core.views import health

api_v1 = [
    path("health/", health),
    path("auth/", include("apps.accounts.urls")),
    path("nests/", include("apps.nests.urls")),
    path("", include("apps.expenses.urls")),
    path("", include("apps.activity.urls")),
    path("ledger/", include("apps.ledger.urls")),
    path("savings/", include("apps.savings.urls")),
    path("notifications/", include("apps.notifications.urls")),
    path("", include("apps.recurring.urls")),
]

urlpatterns = [
    path(settings.ADMIN_URL, admin.site.urls),
    path("api/v1/", include(api_v1)),
]

if settings.DEBUG:
    from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

    urlpatterns += [
        path("api/v1/schema/", SpectacularAPIView.as_view(), name="schema"),
        path("api/v1/docs/", SpectacularSwaggerView.as_view(url_name="schema")),
    ]
