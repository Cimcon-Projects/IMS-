from django.urls import path
from . import views

urlpatterns = [
    path('users/', views.create_user, name='user_create'),
    path('users/list/', views.get_all_users, name='user_list'),
    path('users/<int:user_id>/', views.update_user, name='user_update'),
    path('login/', views.login_user, name='user_login'),
    path('guest-login/', views.guest_login, name='guest_login'),
]