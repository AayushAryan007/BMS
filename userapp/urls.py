from django.urls import path
from . import views

urlpatterns = [
    # Authentication
    path('register/', views.register, name='register'),
    path('login/', views.user_login, name='login'),
    path('logout/', views.user_logout, name='logout'),
    path('login-redirect/', views.login_redirect_view, name='login_redirect'),
    
    # Admin URLs
    path('admin-dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('admin-dashboard/all-entities/', views.all_entities, name='all_entities'),  # Add this line
    path('admin-dashboard/components/', views.view_components, name='view_components'),
    path('admin-dashboard/add-component/', views.add_component, name='add_component'),
    path('admin-dashboard/budget/', views.admin_budget, name='admin_budget'),
    path('admin-dashboard/budgets/', views.admin_budgets, name='admin_budgets'),
    path('admin-dashboard/budgets/add/', views.admin_add_budget, name='admin_add_budget'),
    path('admin-dashboard/budgets/<int:budget_id>/edit/', views.admin_edit_budget, name='admin_edit_budget'),
    path('admin-dashboard/budgets/<int:budget_id>/delete/', views.admin_delete_budget, name='admin_delete_budget'),
    path('admin-dashboard/requests/', views.admin_budget_requests, name='admin_budget_requests'),
    path('admin-dashboard/budget-requests/', views.admin_budget_requests, name='admin_budget_requests'),  # Add alias
    path('admin-dashboard/budget-requests/approve/<int:request_id>/', views.admin_approve_budget_request, name='admin_approve_budget_request'),
    path('admin-dashboard/budget-requests/reject/<int:request_id>/', views.admin_reject_budget_request, name='admin_reject_budget_request'),
    path('admin-dashboard/departments/', views.admin_departments, name='admin_departments'),
    path('admin-dashboard/departments/add/', views.admin_add_department, name='admin_add_department'),
    path('admin-dashboard/departments/<int:department_id>/edit/', views.admin_edit_department, name='admin_edit_department'),
    path('admin-dashboard/departments/<int:department_id>/delete/', views.admin_delete_department, name='admin_delete_department'),
    path('admin-dashboard/users/', views.admin_users, name='admin_users'),
    path('admin-dashboard/users/add/', views.admin_add_user, name='admin_add_user'),
    path('admin-dashboard/users/<int:user_id>/edit/', views.admin_edit_user, name='admin_edit_user'),
    path('admin-dashboard/users/<int:user_id>/delete/', views.admin_delete_user, name='admin_delete_user'),
    
    # Manager URLs
    path('manager-dashboard/', views.manager_dashboard, name='manager_dashboard'),
    path('manager-dashboard/components/', views.manager_components, name='manager_components'),
    path('manager-dashboard/components/add/', views.manager_add_component, name='manager_add_component'),
    path('manager-dashboard/components/<int:component_id>/edit/', views.manager_edit_component, name='manager_edit_component'),
    path('manager-dashboard/components/<int:component_id>/delete/', views.manager_delete_component, name='manager_delete_component'),
    path('manager-dashboard/expenses/', views.manager_expenses, name='manager_expenses'),
    path('manager-dashboard/expenses/add/', views.manager_add_expense, name='manager_add_expense'),
    path('manager-dashboard/expenses/<int:expense_id>/edit/', views.manager_edit_expense, name='manager_edit_expense'),
    path('manager-dashboard/expenses/<int:expense_id>/delete/', views.manager_delete_expense, name='manager_delete_expense'),
    path('manager-dashboard/request-budget/', views.manager_request_budget, name='manager_request_budget'),
    
    # Accountant URLs
    path('accountant-dashboard/', views.accountant_dashboard, name='accountant_dashboard'),
    path('accountant-dashboard/expenses/', views.accountant_expenses, name='accountant_expenses'),
    path('accountant-dashboard/expenses/<int:expense_id>/approve/', views.accountant_approve_expense, name='accountant_approve_expense'),
    path('accountant-dashboard/expenses/<int:expense_id>/reject/', views.accountant_reject_expense, name='accountant_reject_expense'),
    path('accountant-dashboard/reports/', views.accountant_reports, name='accountant_reports'),
]