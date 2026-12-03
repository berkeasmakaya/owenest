from django.urls import path
from rest_framework.routers import SimpleRouter

from . import views

router = SimpleRouter(use_regex_path=False)
router.register("assets", views.AssetViewSet, basename="asset")
router.register("trades", views.TradeViewSet, basename="trade")
router.register("moves", views.CashMoveViewSet, basename="cash-move")
router.register("goals", views.GoalViewSet, basename="goal")

urlpatterns = [path("summary/", views.overview), path("prices/", views.prices), *router.urls]
