from django.urls import path
from rest_framework.routers import SimpleRouter

from . import views

router = SimpleRouter(use_regex_path=False)
router.register("transactions", views.TransactionViewSet, basename="transaction")
router.register("plans", views.PlanViewSet, basename="plan")

urlpatterns = [
    path("overview/", views.overview),
    path("group-shares/", views.shares),
    path("budgets/", views.set_budgets),
    *router.urls,
]
