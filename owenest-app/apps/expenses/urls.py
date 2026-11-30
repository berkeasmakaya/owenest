from django.urls import path

from .views import ExpenseViewSet, SettlementViewSet

list_actions = {"get": "list", "post": "create"}
detail_actions = {"get": "retrieve", "put": "update", "patch": "partial_update", "delete": "destroy"}

urlpatterns = [
    path("nests/<int:nest_pk>/expenses/", ExpenseViewSet.as_view(list_actions)),
    path("nests/<int:nest_pk>/expenses/<int:pk>/", ExpenseViewSet.as_view(detail_actions)),
    path("nests/<int:nest_pk>/settlements/", SettlementViewSet.as_view(list_actions)),
    path(
        "nests/<int:nest_pk>/settlements/<int:pk>/", SettlementViewSet.as_view({"get": "retrieve", "delete": "destroy"})
    ),
]
