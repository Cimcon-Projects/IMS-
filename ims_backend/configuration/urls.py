from django.urls import path
from . import views

urlpatterns = [
    path('', views.index, name='configuration_index'),
    # path('zones/', views.get_zones, name='get_zones'),
    path('process-hindi-excel/', views.process_hindi_excel_to_json, name='process_hindi_excel_to_json'),
    path('data/', views.get_configuration_data, name='get_configuration_data'),
    path('zones/<int:zone_id>/', views.update_zone, name='update_zone'),
    path('wuas/<int:wua_id>/', views.update_wua, name='update_wua'),
    path('tcs/<int:tc_id>/', views.update_tc, name='update_tc'),
    path('villages/<int:village_id>/', views.update_village, name='update_village'),
    path('oms/<int:oms_id>/', views.update_oms, name='update_oms'),
    path('farmers/<int:farmer_id>/', views.update_farmer, name='update_farmer'),
]
