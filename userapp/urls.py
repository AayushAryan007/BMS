from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

urlpatterns = [
    path('', auth_views.LoginView.as_view(template_name='login.html'), name='login'),
    path('login-redirect/', views.login_redirect_view, name='login_redirect'),
    path('admin-dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('admin-dashboard/all-entities/', views.all_entities, name='all_entities'),
    path('admin-dashboard/view-components/', views.view_components, name='view_components'),
    path('admin-dashboard/add-component/', views.add_component, name='add_component'),
    path('manager-dashboard/', views.manager_dashboard, name='manager_dashboard'),
    path('logout/', views.logout_view, name='logout'),
]