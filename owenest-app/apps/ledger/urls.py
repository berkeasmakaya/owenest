from django.urls import path
from rest_framework.routers import SimpleRouter

from . import views

router = SimpleRouter(use_regex_path=False)
router.register("transactions", views.TransactionViewSet, basename="transaction")
router.register("plans", views.PlanViewSet, basename="plan")
router.register("loans", views.LoanViewSet, basename="loan")
router.register("cards", views.CardViewSet, basename="card")

urlpatterns = [
    path("overview/", views.overview),
    path("group-shares/", views.shares),
    path("budgets/", views.set_budgets),
    path("debts/", views.debts),
    path("month/", views.month),
    path("wallet/", views.wallet),
    path("opening/", views.opening),
    path("cards/<int:pk>/paid/", views.card_paid),
    path("cards/<int:pk>/detail/", views.card_detail),
    *router.urls,
]
