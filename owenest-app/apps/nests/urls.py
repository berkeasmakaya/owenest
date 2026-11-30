from rest_framework.routers import DefaultRouter

from .views import NestViewSet

router = DefaultRouter()
router.register("", NestViewSet, basename="nest")

urlpatterns = router.urls
