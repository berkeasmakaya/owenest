from rest_framework.routers import SimpleRouter

from .views import ExpenseViewSet, SettlementViewSet

router = SimpleRouter(use_regex_path=False)
router.register("nests/<int:nest_pk>/expenses", ExpenseViewSet, basename="expense")
router.register("nests/<int:nest_pk>/settlements", SettlementViewSet, basename="settlement")

urlpatterns = router.urls
