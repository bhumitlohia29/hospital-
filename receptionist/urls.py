from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.contrib.auth import views as auth_views
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from apps.patients.views import home, patient_dashboard, landing, profile_page, invoice_page, patient_landing, emergency_landing
from apps.admin_panel.views import admin_dashboard
from apps.emergency.views import sos_page, emergency_map, driver_dashboard

urlpatterns = [
    # Digital Admin Panel — Django default /admin/ hata diya, sab /admin-dashboard/ se connect
    path('admin/', lambda request: __import__('django.shortcuts', fromlist=['redirect']).redirect('/admin-dashboard/')),
    # Auth - private admin needs login
    path('login/', auth_views.LoginView.as_view(template_name='login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(next_page='/'), name='logout'),
    path('accounts/login/', auth_views.LoginView.as_view(template_name='login.html'), name='login-accounts'),
    # Web pages (mobile-first) - animated landing
    path('', landing, name='landing'),
    path('home/', home, name='home'),
    path('patient/', patient_landing, name='patient-landing'),
    path('emergency/', emergency_landing, name='emergency-landing'),
    path('dashboard/', patient_dashboard, name='patient-dashboard'),
    path('profile/', profile_page, name='profile-page'),
    path('invoice/<int:pk>/', invoice_page, name='invoice-page'),
    path('admin-dashboard/', admin_dashboard, name='admin-dashboard'),
    path('sos/', sos_page, name='sos'),
    path('map/', emergency_map, name='emergency-map'),
    path('driver/', driver_dashboard, name='driver-dashboard'),
    # Auth (JWT)
    path('api/auth/login/', TokenObtainPairView.as_view(), name='login-jwt'),
    path('api/auth/refresh/', TokenRefreshView.as_view(), name='token-refresh'),
    # App APIs
    path('api/', include('apps.patients.urls')),
    path('api/', include('apps.admin_panel.urls')),
    path('api/', include('apps.emergency.urls')),
    path('api/', include('apps.notifications.urls')),
    path('api/', include('apps.chatbot.urls')),
    # Docs
    path('api/schema/', SpectacularAPIView.as_view(), name='schema'),
    path('api/docs/', SpectacularSwaggerView.as_view(url_name='schema'), name='docs'),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
