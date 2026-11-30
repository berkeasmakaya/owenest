from django.urls import path

from .views import ActivityList

urlpatterns = [path("nests/<int:nest_pk>/activity/", ActivityList.as_view())]
