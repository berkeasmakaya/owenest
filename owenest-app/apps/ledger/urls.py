from rest_framework.routers import SimpleRouter

from .views import TransactionViewSet

router = SimpleRouter(use_regex_path=False)
router.register("transactions", TransactionViewSet, basename="transaction")

urlpatterns = router.urls
