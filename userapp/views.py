from django.shortcuts import redirect, render, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib.auth import logout
from django.contrib.auth.models import User
from django.contrib import messages
from django.db.models import Sum, Count
from django.core.exceptions import ValidationError
from datetime import date
from decimal import Decimal
from .decorators import role_required
from .models import Department, UserProfile
from finance.models import Component, Budget, Expense, BudgetRequest

@login_required
def login_redirect_view(request):
    """Redirect users based on their role"""
    try:
        profile = request.user.userprofile
        if profile.role == 'admin':
            return redirect('admin_dashboard')
        elif profile.role == 'manager':
            return redirect('manager_dashboard')
        else:
            messages.error(request, 'Invalid role assigned to your account.')
            logout(request)
            return redirect('login')
    except Exception as e:
        messages.error(request, 'No profile found for your account.')
        logout(request)
        return redirect('login')

@login_required
@role_required(['admin'])
def admin_dashboard(request):
    """Admin dashboard - only accessible by admin role"""
    return render(request, 'admin_dashboard.html', {
        'user': request.user,
        'role': request.user.userprofile.role
    })

@login_required
@role_required(['admin'])
def all_entities(request):
    """Display all entities - Users, Components, Departments"""
    
    # User statistics
    users_count = User.objects.count()
    admin_count = UserProfile.objects.filter(role='admin').count()
    manager_count = UserProfile.objects.filter(role='manager').count()
    
    # Component statistics
    components_count = Component.objects.count()
    total_component_value = Component.objects.aggregate(total=Sum('amount'))['total'] or 0
    component_departments = Component.objects.values('department').distinct().count()
    
    # Department statistics
    departments_count = Department.objects.count()
    departments_with_users = Department.objects.filter(userprofile__isnull=False).distinct().count()
    departments_with_components = Department.objects.filter(components__isnull=False).distinct().count()
    
    # Get all departments with their components
    departments_with_components_list = Department.objects.prefetch_related('components').all()
    
    context = {
        'user': request.user,
        'role': request.user.userprofile.role,
        'users_count': users_count,
        'admin_count': admin_count,
        'manager_count': manager_count,
        'components_count': components_count,
        'total_component_value': total_component_value,
        'component_departments': component_departments,
        'departments_count': departments_count,
        'departments_with_users': departments_with_users,
        'departments_with_components': departments_with_components,
        'departments_with_components_list': departments_with_components_list,
    }
    
    return render(request, 'all_entities.html', context)

@login_required
@role_required(['admin'])
def add_component(request):
    """Add new component"""
    if request.method == 'POST':
        name = request.POST.get('name')
        department_id = request.POST.get('department')
        amount = request.POST.get('amount') or 0  # Default to 0 if not provided
        
        try:
            department = Department.objects.get(id=department_id)
            Component.objects.create(
                name=name,
                department=department,
                amount=amount
            )
            messages.success(request, f'Component "{name}" created successfully!')
            return redirect('all_entities')
        except Department.DoesNotExist:
            messages.error(request, 'Invalid department selected.')
        except Exception as e:
            messages.error(request, f'Error creating component: {str(e)}')
    
    departments = Department.objects.all()
    context = {
        'user': request.user,
        'role': request.user.userprofile.role,
        'departments': departments,
    }
    return render(request, 'add_component.html', context)

@login_required
@role_required(['manager'])
def manager_dashboard(request):
    """Manager dashboard - only accessible by manager role"""
    
    # Get manager's department
    manager_profile = request.user.userprofile
    department = manager_profile.department
    
    if department:
        # Get department's components
        components = Component.objects.filter(department=department)
        components_count = components.count()
        
        # Get current month budget info
        current_month = date.today().replace(day=1)
        total_budget = Budget.get_total_budget_for_month(department, current_month)
        total_expenses = Expense.get_total_expenses_for_month(department, current_month)
        available_budget = total_budget - total_expenses
        
        # Calculate usage percentage
        if total_budget > 0:
            usage_percent = round((total_expenses / total_budget) * 100, 1)
        else:
            usage_percent = 0
        
        # Get team members in the same department
        team_members = UserProfile.objects.filter(department=department, role='manager').count()
        
        context = {
            'user': request.user,
            'role': request.user.userprofile.role,
            'department': department,
            'components_count': components_count,
            'total_budget': total_budget,
            'total_expenses': total_expenses,
            'available_budget': available_budget,
            'usage_percent': usage_percent,
            'team_members': team_members,
            'recent_components': components[:5],  # Last 5 components
            'current_month': current_month,
        }
    else:
        context = {
            'user': request.user,
            'role': request.user.userprofile.role,
            'department': None,
            'components_count': 0,
            'total_budget': 0,
            'total_expenses': 0,
            'available_budget': 0,
            'usage_percent': 0,
            'team_members': 0,
            'recent_components': [],
            'current_month': date.today().replace(day=1),
        }
    
    return render(request, 'manager_dashboard.html', context)


@login_required
@role_required(['manager'])
def manager_components(request):
    """Manager view and create components for their department"""
    
    manager_profile = request.user.userprofile
    department = manager_profile.department
    
    if not department:
        messages.error(request, 'You are not assigned to any department.')
        return redirect('manager_dashboard')
    
    # Get all components for manager's department with expense totals
    components = Component.objects.filter(department=department).annotate(
        total_expenses=Sum('expenses__amount')
    ).order_by('-created_at')
    
    context = {
        'user': request.user,
        'role': request.user.userprofile.role,
        'department': department,
        'components': components,
    }
    
    return render(request, 'manager_components.html', context)


@login_required
@role_required(['manager'])
def manager_add_component(request):
    """Manager add new component to their department"""
    
    manager_profile = request.user.userprofile
    department = manager_profile.department
    
    if not department:
        messages.error(request, 'You are not assigned to any department.')
        return redirect('manager_dashboard')
    
    if request.method == 'POST':
        name = request.POST.get('name')
        amount = request.POST.get('amount') or 0
        
        try:
            Component.objects.create(
                name=name,
                department=department,
                amount=amount
            )
            messages.success(request, f'Component "{name}" created successfully!')
            return redirect('manager_components')
        except Exception as e:
            messages.error(request, f'Error creating component: {str(e)}')
    
    context = {
        'user': request.user,
        'role': request.user.userprofile.role,
        'department': department,
    }
    
    return render(request, 'manager_add_component.html', context)

@login_required
@role_required(['admin'])
def view_components(request):
    """View all components grouped by department"""
    departments_with_components_list = Department.objects.prefetch_related('components').annotate(
        total_amount=Sum('components__amount'),
        components_count=Count('components')
    ).all()
    
    context = {
        'user': request.user,
        'role': request.user.userprofile.role,
        'departments_with_components_list': departments_with_components_list,
    }
    
    return render(request, 'view_components.html', context)

@login_required
@role_required(['manager'])
def manager_add_expense(request):
    """Manager add expense to a component"""
    
    manager_profile = request.user.userprofile
    department = manager_profile.department
    
    if not department:
        messages.error(request, 'You are not assigned to any department.')
        return redirect('manager_dashboard')
    
    if request.method == 'POST':
        component_id = request.POST.get('component')
        amount = request.POST.get('amount')
        description = request.POST.get('description')
        expense_date = request.POST.get('expense_date') or date.today()
        
        try:
            component = Component.objects.get(id=component_id, department=department)
            
            # Convert amount to Decimal
            expense_amount = Decimal(amount)
            
            # Create expense (validation happens in model's save method)
            expense = Expense(
                component=component,
                amount=expense_amount,
                description=description,
                expense_date=expense_date,
                created_by=request.user
            )
            expense.save()
            
            messages.success(request, f'Expense of ₹{amount} added successfully!')
            return redirect('manager_expenses')
            
        except Component.DoesNotExist:
            messages.error(request, 'Invalid component selected.')
        except ValidationError as e:
            # Handle validation errors properly
            if hasattr(e, 'message_dict'):
                for field, errors in e.message_dict.items():
                    for error in errors:
                        messages.error(request, error)
            elif hasattr(e, 'messages'):
                for error in e.messages:
                    messages.error(request, error)
            else:
                messages.error(request, str(e))
        except ValueError as e:
            messages.error(request, f'Invalid amount value: {str(e)}')
        except Exception as e:
            messages.error(request, f'Error adding expense: {str(e)}')
    
    # Get components for the form
    components = Component.objects.filter(department=department)
    
    # Get current month budget info
    current_month = date.today().replace(day=1)
    total_budget = Budget.get_total_budget_for_month(department, current_month)
    total_expenses = Expense.get_total_expenses_for_month(department, current_month)
    available_budget = total_budget - total_expenses
    
    context = {
        'user': request.user,
        'role': request.user.userprofile.role,
        'department': department,
        'components': components,
        'total_budget': total_budget,
        'total_expenses': total_expenses,
        'available_budget': available_budget,
        'current_month': current_month,
        'today': date.today().isoformat(),
    }
    
    return render(request, 'manager_add_expense.html', context)


@login_required
@role_required(['manager'])
def manager_expenses(request):
    """View all expenses for manager's department"""
    
    manager_profile = request.user.userprofile
    department = manager_profile.department
    
    if not department:
        messages.error(request, 'You are not assigned to any department.')
        return redirect('manager_dashboard')
    
    # Get all expenses for the department ordered by creation time (most recent first)
    expenses = Expense.objects.filter(
        component__department=department
    ).select_related('component', 'created_by').order_by('-created_at')
    
    # Get current month budget info
    current_month = date.today().replace(day=1)
    total_budget = Budget.get_total_budget_for_month(department, current_month)
    total_expenses = Expense.get_total_expenses_for_month(department, current_month)
    available_budget = total_budget - total_expenses
    
    context = {
        'user': request.user,
        'role': request.user.userprofile.role,
        'department': department,
        'expenses': expenses,
        'total_budget': total_budget,
        'total_expenses': total_expenses,
        'available_budget': available_budget,
        'current_month': current_month,
    }
    
    return render(request, 'manager_expenses.html', context)


@login_required
@role_required(['manager'])
def manager_request_budget(request):
    """Manager request budget increment"""
    
    manager_profile = request.user.userprofile
    department = manager_profile.department
    
    if not department:
        messages.error(request, 'You are not assigned to any department.')
        return redirect('manager_dashboard')
    
    if request.method == 'POST':
        requested_amount = request.POST.get('requested_amount')
        month = request.POST.get('month')
        reason = request.POST.get('reason')
        
        try:
            BudgetRequest.objects.create(
                department=department,
                requested_amount=requested_amount,
                month=month,
                reason=reason,
                requested_by=request.user
            )
            messages.success(request, f'Budget increment request of ₹{requested_amount} submitted successfully!')
            return redirect('manager_dashboard')
        except Exception as e:
            messages.error(request, f'Error submitting request: {str(e)}')
    
    # Get current month budget info
    current_month = date.today().replace(day=1)
    total_budget = Budget.get_total_budget_for_month(department, current_month)
    total_expenses = Expense.get_total_expenses_for_month(department, current_month)
    available_budget = total_budget - total_expenses
    
    # Get pending requests
    pending_requests = BudgetRequest.objects.filter(department=department, status='pending')
    
    context = {
        'user': request.user,
        'role': request.user.userprofile.role,
        'department': department,
        'total_budget': total_budget,
        'total_expenses': total_expenses,
        'available_budget': available_budget,
        'pending_requests': pending_requests,
        'current_month': current_month,
    }
    
    return render(request, 'manager_request_budget.html', context)


@login_required
@role_required(['admin'])
def admin_budget(request):
    """Admin view and create budgets"""
    
    if request.method == 'POST':
        department_id = request.POST.get('department')
        amount = request.POST.get('amount')
        budget_type = request.POST.get('budget_type')
        month = request.POST.get('month')
        notes = request.POST.get('notes', '')
        
        try:
            department = Department.objects.get(id=department_id)
            # Convert month string to date (YYYY-MM to YYYY-MM-01)
            month_date = date.fromisoformat(month + '-01')
            
            Budget.objects.create(
                department=department,
                amount=amount,
                budget_type=budget_type,
                month=month_date,
                notes=notes,
                created_by=request.user
            )
            messages.success(request, f'Budget of ₹{amount} created successfully for {department.name}!')
            return redirect('admin_budget')
        except Department.DoesNotExist:
            messages.error(request, 'Invalid department selected.')
        except Exception as e:
            messages.error(request, f'Error creating budget: {str(e)}')
    
    # Get all budgets grouped by department
    departments = Department.objects.all()
    budgets = Budget.objects.select_related('department', 'created_by').all()
    
    context = {
        'user': request.user,
        'role': request.user.userprofile.role,
        'departments': departments,
        'budgets': budgets,
        'current_month': date.today().replace(day=1),
    }
    
    return render(request, 'admin_budget.html', context)


@login_required
@role_required(['admin'])
def admin_requests(request):
    """Admin view and handle budget requests"""
    
    # Get all pending requests
    pending_requests = BudgetRequest.objects.filter(status='pending').select_related('department', 'requested_by')
    all_requests = BudgetRequest.objects.select_related('department', 'requested_by', 'reviewed_by').all()
    
    context = {
        'user': request.user,
        'role': request.user.userprofile.role,
        'pending_requests': pending_requests,
        'all_requests': all_requests,
    }
    
    return render(request, 'admin_requests.html', context)


@login_required
@role_required(['admin'])
def admin_approve_request(request, request_id):
    """Admin approve budget request"""
    
    if request.method == 'POST':
        try:
            budget_request = BudgetRequest.objects.get(id=request_id)
            admin_notes = request.POST.get('admin_notes', '')
            
            # Create budget increment
            Budget.objects.create(
                department=budget_request.department,
                amount=budget_request.requested_amount,
                budget_type='increment',
                month=budget_request.month,
                notes=f"Approved from request: {budget_request.reason}",
                created_by=request.user
            )
            
            # Update request status
            budget_request.status = 'approved'
            budget_request.reviewed_by = request.user
            budget_request.reviewed_at = date.today()
            budget_request.admin_notes = admin_notes
            budget_request.save()
            
            messages.success(request, f'Budget request approved and ₹{budget_request.requested_amount} added to {budget_request.department.name}!')
            
        except BudgetRequest.DoesNotExist:
            messages.error(request, 'Budget request not found.')
        except Exception as e:
            messages.error(request, f'Error approving request: {str(e)}')
    
    return redirect('admin_requests')


@login_required
@role_required(['admin'])
def admin_reject_request(request, request_id):
    """Admin reject budget request"""
    
    if request.method == 'POST':
        try:
            budget_request = BudgetRequest.objects.get(id=request_id)
            admin_notes = request.POST.get('admin_notes', '')
            
            # Update request status
            budget_request.status = 'rejected'
            budget_request.reviewed_by = request.user
            budget_request.reviewed_at = date.today()
            budget_request.admin_notes = admin_notes
            budget_request.save()
            
            messages.success(request, f'Budget request rejected.')
            
        except BudgetRequest.DoesNotExist:
            messages.error(request, 'Budget request not found.')
        except Exception as e:
            messages.error(request, f'Error rejecting request: {str(e)}')
    
    return redirect('admin_requests')

def logout_view(request):
    """Logout user"""
    logout(request)
    messages.success(request, 'You have been logged out successfully.')
    return redirect('login')
