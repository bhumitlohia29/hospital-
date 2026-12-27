from django.urls import path
from .views import NotificationList, mark_read

urlpatterns = [
    path('notifications/', NotificationList.as_view(), name='notifications'),
    path('notifications/<int:pk>/read/', mark_read, name='notification-read'),
]
