from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),

    path('oms_dashboard/', include('oms_dashboard.urls')),
    path('ams_dashboard/', include('ams_dashboard.urls')),
    path('reports_analytics/', include('reports_analytics.urls')),
    path('grievances/', include('grievances.urls')),
    path('user_management/', include('user_management.urls')),
    path('configuration/', include('configuration.urls')),
]
