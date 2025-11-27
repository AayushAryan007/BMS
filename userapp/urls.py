from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

urlpatterns = [
    path('', auth_views.LoginView.as_view(template_name='login.html'), name='login'),
    path('login-redirect/', views.login_redirect_view, name='login_redirect'),
    
    # Admin URLs
    path('admin-dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('admin-dashboard/all-entities/', views.all_entities, name='all_entities'),
    path('admin-dashboard/view-components/', views.view_components, name='view_components'),
    path('admin-dashboard/add-component/', views.add_component, name='add_component'),
    path('admin-dashboard/budget/', views.admin_budget, name='admin_budget'),
    path('admin-dashboard/requests/', views.admin_requests, name='admin_requests'),
    path('admin-dashboard/requests/<int:request_id>/approve/', views.admin_approve_request, name='admin_approve_request'),
    path('admin-dashboard/requests/<int:request_id>/reject/', views.admin_reject_request, name='admin_reject_request'),
    
    # Manager URLs
    path('manager-dashboard/', views.manager_dashboard, name='manager_dashboard'),
    path('manager-dashboard/components/', views.manager_components, name='manager_components'),
    path('manager-dashboard/add-component/', views.manager_add_component, name='manager_add_component'),
    path('manager-dashboard/expenses/', views.manager_expenses, name='manager_expenses'),
    path('manager-dashboard/add-expense/', views.manager_add_expense, name='manager_add_expense'),
    path('manager-dashboard/request-budget/', views.manager_request_budget, name='manager_request_budget'),
    
    path('logout/', views.logout_view, name='logout'),
]