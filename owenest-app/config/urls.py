from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/auth/", include("apps.accounts.urls")),
    path("api/nests/", include("apps.nests.urls")),
    path("api/", include("apps.expenses.urls")),
    path("api/ledger/", include("apps.ledger.urls")),
]
