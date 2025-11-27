from django.urls import path
from . import views
from finance.views import admin_dashboard

urlpatterns = [
    # Auth and redirect
    path('', views.user_login, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('login-redirect/', views.login_redirect_view, name='login_redirect'),

    # Manager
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
    path('manager-dashboard/history/', views.manager_history, name='manager_history'),

    # Admin
    path('admin-dashboard/', admin_dashboard, name='admin_dashboard'),
    path('admin-dashboard/entities/', views.all_entities, name='all_entities'),
    path('admin-dashboard/components/view/', views.view_components, name='view_components'),
    path('admin-dashboard/components/add/', views.add_component, name='add_component'),

    path('admin-dashboard/budget/', views.admin_budget, name='admin_budget'),
    path('admin-dashboard/budgets/', views.admin_budgets, name='admin_budgets'),
    path('admin-dashboard/budgets/add/', views.admin_add_budget, name='admin_add_budget'),
    path('admin-dashboard/budgets/<int:budget_id>/edit/', views.admin_edit_budget, name='admin_edit_budget'),
    path('admin-dashboard/budgets/<int:budget_id>/delete/', views.admin_delete_budget, name='admin_delete_budget'),

    path('admin-dashboard/departments/', views.admin_departments, name='admin_departments'),
    path('admin-dashboard/departments/add/', views.admin_add_department, name='admin_add_department'),
    path('admin-dashboard/departments/<int:department_id>/edit/', views.admin_edit_department, name='admin_edit_department'),
    path('admin-dashboard/departments/<int:department_id>/delete/', views.admin_delete_department, name='admin_delete_department'),

    path('admin-dashboard/users/', views.admin_users, name='admin_users'),
    path('admin-dashboard/users/add/', views.admin_add_user, name='admin_add_user'),
    path('admin-dashboard/users/<int:user_id>/edit/', views.admin_edit_user, name='admin_edit_user'),
    path('admin-dashboard/users/<int:user_id>/delete/', views.admin_delete_user, name='admin_delete_user'),

    # Budget requests workflow
    path('admin-dashboard/budget-requests/', views.admin_budget_requests, name='admin_budget_requests'),
    path('admin-dashboard/budget-requests/<int:request_id>/approve/', views.admin_approve_budget_request, name='admin_approve_budget_request'),
    path('admin-dashboard/budget-requests/<int:request_id>/reject/', views.admin_reject_budget_request, name='admin_reject_budget_request'),
    path('admin-dashboard/budget-requests/<int:request_id>/revise/', views.admin_revise_budget_request, name='admin_revise_budget_request'),
]