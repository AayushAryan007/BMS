from django.urls import path
from django.views.generic import RedirectView
from . import views

urlpatterns = [
    # Root redirect
    path('', RedirectView.as_view(pattern_name='login', permanent=False), name='home'),
    
    # Authentication
    path('register/', views.register, name='register'),
    path('login/', views.user_login, name='login'),
    path('logout/', views.user_logout, name='logout'),
    path('login-redirect/', views.login_redirect_view, name='login_redirect'),
    
    # Admin URLs
    path('admin-dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('admin-dashboard/departments/', views.admin_departments, name='admin_departments'),
    path('admin-dashboard/departments/add/', views.admin_add_department, name='admin_add_department'),
    path('admin-dashboard/departments/edit/<int:department_id>/', views.admin_edit_department, name='admin_edit_department'),
    path('admin-dashboard/departments/delete/<int:department_id>/', views.admin_delete_department, name='admin_delete_department'),
    path('admin-dashboard/users/', views.admin_users, name='admin_users'),
    path('admin-dashboard/users/add/', views.admin_add_user, name='admin_add_user'),
    path('admin-dashboard/users/edit/<int:user_id>/', views.admin_edit_user, name='admin_edit_user'),
    path('admin-dashboard/users/delete/<int:user_id>/', views.admin_delete_user, name='admin_delete_user'),
    path('admin-dashboard/budgets/', views.admin_budgets, name='admin_budgets'),
    path('admin-dashboard/budgets/add/', views.admin_add_budget, name='admin_add_budget'),
    path('admin-dashboard/budgets/edit/<int:budget_id>/', views.admin_edit_budget, name='admin_edit_budget'),
    path('admin-dashboard/budgets/delete/<int:budget_id>/', views.admin_delete_budget, name='admin_delete_budget'),
    path('admin-dashboard/budget-requests/', views.admin_budget_requests, name='admin_budget_requests'),
    path('admin-dashboard/budget-requests/<int:request_id>/approve/', views.admin_approve_budget_request, name='admin_approve_budget_request'),
    path('admin-dashboard/budget-requests/<int:request_id>/reject/', views.admin_reject_budget_request, name='admin_reject_budget_request'),
    
    # Manager URLs
    path('manager-dashboard/', views.manager_dashboard, name='manager_dashboard'),
    path('manager-dashboard/components/', views.manager_components, name='manager_components'),
    path('manager-dashboard/components/add/', views.manager_add_component, name='manager_add_component'),
    path('manager-dashboard/components/edit/<int:component_id>/', views.manager_edit_component, name='manager_edit_component'),
    path('manager-dashboard/components/delete/<int:component_id>/', views.manager_delete_component, name='manager_delete_component'),
    path('manager-dashboard/expenses/', views.manager_expenses, name='manager_expenses'),
    path('manager-dashboard/expenses/add/', views.manager_add_expense, name='manager_add_expense'),
    path('manager-dashboard/expenses/edit/<int:expense_id>/', views.manager_edit_expense, name='manager_edit_expense'),
    path('manager-dashboard/expenses/delete/<int:expense_id>/', views.manager_delete_expense, name='manager_delete_expense'),
    path('manager-dashboard/request-budget/', views.manager_request_budget, name='manager_request_budget'),
    
    # Accountant URLs
    path('accountant-dashboard/', views.accountant_dashboard, name='accountant_dashboard'),
    path('accountant-dashboard/expenses/', views.accountant_expenses, name='accountant_expenses'),
    path('accountant-dashboard/expenses/<int:expense_id>/approve/', views.accountant_approve_expense, name='accountant_approve_expense'),
    path('accountant-dashboard/expenses/<int:expense_id>/reject/', views.accountant_reject_expense, name='accountant_reject_expense'),
    path('accountant-dashboard/reports/', views.accountant_reports, name='accountant_reports'),
]