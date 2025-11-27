from django.shortcuts import redirect, render, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.models import User
from django.contrib import messages
from django.db.models import Sum, Count
from django.db.models.functions import TruncMonth
from django.core.exceptions import ValidationError
from datetime import date, timedelta
from dateutil.relativedelta import relativedelta
from decimal import Decimal, InvalidOperation
from django.contrib import messages
from django.core.paginator import Paginator
from django.utils import timezone
from django.db.models import Q
from finance.models import Budget  # if needed for context
from finance.models import BudgetRequest  # model for requests (see below)
from userapp.models import Department
from django.core.paginator import Paginator
from finance.models import BudgetRequest
from .decorators import role_required
from .models import Department, UserProfile
from finance.models import Component, Budget, Expense, BudgetRequest
import json

# Authentication Views
def register(request):
    """User registration view"""
    if request.user.is_authenticated:
        return redirect('login_redirect')
    
    if request.method == 'POST':
        username = request.POST.get('username')
        email = request.POST.get('email')
        password = request.POST.get('password')
        password2 = request.POST.get('password2')
        first_name = request.POST.get('first_name', '')
        last_name = request.POST.get('last_name', '')
        
        # Validation
        if not all([username, email, password, password2]):
            messages.error(request, 'All fields are required.')
        elif password != password2:
            messages.error(request, 'Passwords do not match.')
        elif len(password) < 8:
            messages.error(request, 'Password must be at least 8 characters long.')
        elif User.objects.filter(username=username).exists():
            messages.error(request, 'Username already exists.')
        elif User.objects.filter(email=email).exists():
            messages.error(request, 'Email already registered.')
        else:
            try:
                # Create user
                user = User.objects.create_user(
                    username=username,
                    email=email,
                    password=password,
                    first_name=first_name,
                    last_name=last_name
                )
                
                # Create user profile with default role 'manager'
                UserProfile.objects.create(
                    user=user,
                    role='manager',
                    department=None
                )
                
                messages.success(request, 'Registration successful! Please login.')
                return redirect('login')
            except Exception as e:
                messages.error(request, f'Error creating account: {str(e)}')
    
    return render(request, 'register.html')


def user_login(request):
    """User login view"""
    if request.user.is_authenticated:
        return redirect('login_redirect')
    
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        
        if user is not None:
            login(request, user)
            # Redirect based on role
            return redirect('manager_dashboard')  # or your appropriate dashboard
        else:
            messages.error(request, 'Invalid username or password')
    
    return render(request, 'login.html')


def user_logout(request):
    """User logout view"""
    logout(request)
    messages.success(request, 'You have been logged out successfully.')
    return redirect('login')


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
    except Exception:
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
    """Admin view all entities"""
    
    # Count departments with assigned users
    departments_with_users = Department.objects.filter(userprofiles__isnull=False).distinct().count()
    
    # Count users by role
    admins_count = User.objects.filter(userprofile__role='admin').count()
    managers_count = User.objects.filter(userprofile__role='manager').count()
    accountants_count = User.objects.filter(userprofile__role='accountant').count()
    
    # Get all departments with manager count
    departments = Department.objects.all()
    for dept in departments:
        dept.manager_count = dept.userprofiles.filter(role='manager').count()
        dept.assigned_managers = dept.get_managers()
    
    # Count total components and budgets
    total_components = Component.objects.count()
    total_budgets = Budget.objects.count()
    total_expenses = Expense.objects.count()
    total_budget_requests = BudgetRequest.objects.count()
    
    context = {
        'user': request.user,
        'role': request.user.userprofile.role,
        'total_departments': Department.objects.count(),
        'departments_with_users': departments_with_users,
        'total_users': User.objects.exclude(is_superuser=True).count(),
        'admins_count': admins_count,
        'managers_count': managers_count,
        'accountants_count': accountants_count,
        'total_components': total_components,
        'total_budgets': total_budgets,
        'total_expenses': total_expenses,
        'total_budget_requests': total_budget_requests,
        'departments': departments,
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
    """Manager dashboard view"""
    manager_profile = request.user.userprofile
    department = manager_profile.department

    today = date.today()
    current_month_start = today.replace(day=1)

    # Get all components for this department
    components = Component.objects.filter(department=department)

    # Get expenses for current month grouped by component
    expense_dict = {
        comp.name: 0 for comp in components
    }
    current_month_expenses = Expense.objects.filter(
        component__department=department,
        expense_date__gte=current_month_start,
        expense_date__lte=today
    ).values('component__name').annotate(
        total=Sum('amount')
    )
    for expense in current_month_expenses:
        expense_dict[expense['component__name']] = float(expense['total'])

    # Prepare pie chart data: show ALL components
    pie_labels = list(expense_dict.keys())
    pie_data = list(expense_dict.values())

    # Get last 6 months of expenses grouped by component
    six_months_ago = today - timedelta(days=180)
    
    monthly_expenses = Expense.objects.filter(
        component__department=department,
        expense_date__gte=six_months_ago,
        expense_date__lte=today
    ).annotate(
        month=TruncMonth('expense_date')
    ).values('month', 'component__name').annotate(
        total=Sum('amount')
    ).order_by('month', 'component__name')
    
    # Prepare line chart data - get months
    months = []
    current = six_months_ago.replace(day=1)
    while current <= today:
        months.append(current.strftime('%b %Y'))
        current = current + relativedelta(months=1)
    
    # Create datasets for each component
    component_datasets = {}
    for comp in components:
        component_datasets[comp.name] = [0] * len(months)
    
    # Fill in the actual data
    for expense in monthly_expenses:
        month_str = expense['month'].strftime('%b %Y')
        if month_str in months:
            month_idx = months.index(month_str)
            comp_name = expense['component__name']
            if comp_name in component_datasets:
                component_datasets[comp_name][month_idx] = float(expense['total'])
    
    # Format datasets for Chart.js
    line_datasets = []
    colors = [
        '#3498db', '#e74c3c', '#2ecc71', '#f39c12', '#9b59b6', 
        '#1abc9c', '#34495e', '#e67e22', '#95a5a6', '#d35400'
    ]
    
    for idx, (comp_name, data) in enumerate(component_datasets.items()):
        line_datasets.append({
            'label': comp_name,
            'data': data,
            'borderColor': colors[idx % len(colors)],
            'backgroundColor': colors[idx % len(colors)] + '20',
            'tension': 0.4,
            'fill': True
        })
    
    # Get current month budget
    current_budget = Budget.objects.filter(
        department=department,
        month=current_month_start
    ).aggregate(
        total_budget=Sum('amount')
    )['total_budget'] or 0
    
    # Get current month total expenses
    current_month_total = Expense.objects.filter(
        component__department=department,
        expense_date__gte=current_month_start,
        expense_date__lte=today
    ).aggregate(
        total=Sum('amount')
    )['total'] or 0
    
    # Calculate remaining budget
    remaining_budget = current_budget - current_month_total
    budget_percentage = (current_month_total / current_budget * 100) if current_budget > 0 else 0
    
    # Get recent expenses
    recent_expenses = Expense.objects.filter(
        component__department=department
    ).select_related('component').order_by('-expense_date')[:5]
    
    # Get pending budget requests
    pending_requests = BudgetRequest.objects.filter(
        department=department,
        status='pending'
    ).count()
    
    # --- Double Bar Chart Data (Budget vs Expense for last 6 months) ---
    budget_months = []
    budget_data = []
    expense_data = []

    current = six_months_ago.replace(day=1)
    while current <= today:
        month_str = current.strftime('%b %Y')
        budget_months.append(month_str)

        # Get budget for this month
        budget = Budget.objects.filter(
            department=department,
            month=current
        ).aggregate(total=Sum('amount'))['total'] or 0

        # Get expenses for this month
        expenses = Expense.objects.filter(
            component__department=department,
            expense_date__gte=current,
            expense_date__lt=current + relativedelta(months=1)
        ).aggregate(total=Sum('amount'))['total'] or 0

        budget_data.append(float(budget))
        expense_data.append(float(expenses))

        current = current + relativedelta(months=1)

    context = {
        'user': request.user,
        'role': manager_profile.role,
        'department': department,
        'current_budget': current_budget,
        'current_month_total': current_month_total,
        'remaining_budget': remaining_budget,
        'budget_percentage': budget_percentage,
        'recent_expenses': recent_expenses,
        'pending_requests': pending_requests,
        'components_count': components.count(),
        'total_expenses_count': Expense.objects.filter(component__department=department).count(),
        
        # Chart data - properly JSON encoded
        'pie_labels': json.dumps(pie_labels),
        'pie_data': json.dumps(pie_data),
        'line_labels': json.dumps(months),
        'line_datasets': json.dumps(line_datasets),
        'bar_labels': json.dumps(budget_months),
        'bar_budget_data': json.dumps(budget_data),
        'bar_expense_data': json.dumps(expense_data),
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
    
    my_department = getattr(request.user.userprofile, 'department', None)
    first_day_this_month = date.today().replace(day=1)

    if request.method == 'POST':
        department_id = request.POST.get('department')
        amount_raw = request.POST.get('amount')
        reason = request.POST.get('reason', '').strip()

        if not (department_id and amount_raw and reason):
            messages.error(request, 'All fields are required.')
            return redirect('manager_request_budget')

        try:
            amount = Decimal(amount_raw).quantize(Decimal('0.01'))
            department = Department.objects.get(id=department_id)

            BudgetRequest.objects.create(
                department=department,
                requested_amount=amount,
                month=first_day_this_month,  # DateField
                reason=reason,
                requested_by=request.user,
                status='pending',
            )
            messages.success(request, 'Budget increment request submitted to Admin.')
            return redirect('manager_request_budget')

        except Department.DoesNotExist:
            messages.error(request, 'Invalid department.')
        except InvalidOperation:
            messages.error(request, 'Invalid amount format.')
        except Exception as e:
            messages.error(request, f'Error submitting request: {e}')
            return redirect('manager_request_budget')

    last_request = None
    if my_department:
        last_request = BudgetRequest.objects.filter(
            department=my_department, requested_by=request.user
        ).order_by('-requested_at').first()

    departments = Department.objects.all()
    context = {
        'my_department': my_department,
        'departments': departments,
        'last_request': last_request,
    }
    return render(request, 'manager_request_budget.html', context)


@login_required
@role_required(['admin'])
def admin_budget(request):
    current_month = timezone.now().strftime('%Y-%m')

    if request.method == 'POST':
        department_id = request.POST.get('department')
        budget_type = request.POST.get('budget_type')  # 'monthly' or 'incremental'
        amount_raw = request.POST.get('amount')

        if not department_id or not budget_type or not amount_raw:
            messages.error(request, 'All fields are required.')
            return redirect('admin_budget')

        try:
            amount = Decimal(amount_raw).quantize(Decimal('0.01'))
            department = Department.objects.get(id=department_id)

            if budget_type == 'monthly':
                # Replace (override) the base monthly budget record for this month
                Budget.objects.update_or_create(
                    department=department,
                    budget_type='monthly',
                    month=current_month,
                    defaults={'amount': amount}
                )
                messages.success(request, f'Monthly budget set to ₹{amount} for {department.name} ({current_month}).')

            elif budget_type == 'incremental':
                # Create a separate increment record; do NOT modify the base
                Budget.objects.create(
                    department=department,
                    budget_type='increment',
                    month=current_month,
                    amount=amount
                )
                messages.success(request, f'Increment ₹{amount} added for {department.name} ({current_month}).')

            return redirect('admin_budget')

        except Department.DoesNotExist:
            messages.error(request, 'Invalid department selected.')
        except (InvalidOperation, ValueError):
            messages.error(request, 'Invalid amount format.')
        except Exception as e:
            messages.error(request, f'Error creating budget: {e}')
        return redirect('admin_budget')

    departments = Department.objects.all()
    department_budgets = []

    for dept in departments:
        base_amount = Budget.objects.filter(
            department=dept,
            budget_type='monthly',
            month=current_month
        ).aggregate(total=Sum('amount'))['total'] or Decimal('0')

        increment_amount = Budget.objects.filter(
            department=dept,
            budget_type='increment',
            month=current_month
        ).aggregate(total=Sum('amount'))['total'] or Decimal('0')

        total_budget = base_amount + increment_amount

        total_expenses = Expense.objects.filter(
            component__department=dept,
            expense_date__startswith=current_month  # if expense_date is DateField this still works (YYYY-MM match)
        ).aggregate(total=Sum('amount'))['total'] or Decimal('0')

        remaining = total_budget - total_expenses

        if total_budget > 0:
            percentage_used_actual = (total_expenses / total_budget) * 100
            percentage_used_capped = min(max(percentage_used_actual, 0), 100)
        else:
            percentage_used_actual = Decimal('0')
            percentage_used_capped = Decimal('0')

        department_budgets.append({
            'department': dept,
            'budget_amount': total_budget,
            'base_amount': base_amount,
            'increment_amount': increment_amount,
            'total_expenses': total_expenses,
            'remaining': remaining,
            'percentage_used': percentage_used_capped,
            'actual_percentage': percentage_used_actual,
            'month': current_month,
        })

    context = {
        'user': request.user,
        'role': request.user.userprofile.role,
        'departments': departments,
        'department_budgets': department_budgets,
        'current_month': current_month,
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
def admin_budget_requests(request):
    status = request.GET.get('status')
    q = request.GET.get('q', '').strip()

    qs = (BudgetRequest.objects
          .select_related('department', 'requested_by')
          .order_by('-requested_at'))  # FIX: was '-created_at'

    if status in ('pending', 'approved', 'rejected'):
        qs = qs.filter(status=status)
    if q:
        qs = qs.filter(
            Q(department__name__icontains=q) |
            Q(reason__icontains=q) |
            Q(admin_notes__icontains=q) |
            Q(requested_by__username__icontains=q)
        )

    page_obj = Paginator(qs, 12).get_page(request.GET.get('page'))
    return render(request, 'admin_budget_requests.html', {
        'requests': page_obj.object_list,
        'page_obj': page_obj,
        'status_filter': status or '',
        'q': q,
    })

@login_required
@role_required(['admin'])
def admin_approve_budget_request(request, request_id):
    r = get_object_or_404(BudgetRequest, id=request_id)
    if r.status != 'pending':
        messages.error(request, 'Request is not pending.')
        return redirect('admin_budget_requests')
    try:
        month_key = r.month.strftime('%Y-%m')

        # Upsert the single increment row for (dept, month)
        inc_obj, created = Budget.objects.get_or_create(
            department=r.department,
            budget_type='increment',
            month=month_key,
            defaults={'amount': Decimal('0.00')}
        )
        inc_obj.amount = (inc_obj.amount + r.requested_amount).quantize(Decimal('0.01'))
        inc_obj.save()

        r.status = 'approved'
        r.reviewed_by = request.user
        r.reviewed_at = timezone.now()
        r.admin_notes = (r.admin_notes or '') + f"\nApproved +₹{r.requested_amount} on {timezone.now():%Y-%m-%d %H:%M}"
        r.save()
        messages.success(request, 'Request approved and increment applied.')
    except Exception as e:
        messages.error(request, f'Failed to approve: {e}')
    return redirect('admin_budget_requests')


@login_required
@role_required(['admin'])
def admin_reject_budget_request(request, request_id):
    r = get_object_or_404(BudgetRequest, id=request_id)
    if r.status != 'pending':
        messages.error(request, 'Request is not pending.')
        return redirect('admin_budget_requests')

    note = request.POST.get('note', '').strip()
    r.status = 'rejected'
    r.reviewed_by = request.user
    r.reviewed_at = timezone.now()
    if note:
        r.admin_notes = (r.admin_notes or '') + f"\nRejected: {note}"
    r.save()
    messages.success(request, 'Request rejected.')
    return redirect('admin_budget_requests')

@login_required
@role_required(['admin'])
def admin_revise_budget_request(request, request_id):
    r = get_object_or_404(BudgetRequest, id=request_id)
    if r.status != 'pending':
        messages.error(request, 'Request is not pending.')
        return redirect('admin_budget_requests')

    new_amount_raw = request.POST.get('new_amount')
    note = request.POST.get('note', '').strip()
    if not new_amount_raw:
        messages.error(request, 'New amount is required.')
        return redirect('admin_budget_requests')

    try:
        new_amount = Decimal(new_amount_raw).quantize(Decimal('0.01'))
        month_key = r.month.strftime('%Y-%m')

        # Set/overwrite the increment for this dept+month
        inc_obj, _ = Budget.objects.get_or_create(
            department=r.department,
            budget_type='increment',
            month=month_key,
            defaults={'amount': Decimal('0.00')}
        )
        inc_obj.amount = new_amount
        inc_obj.save()

        # Mark the request as revised (not rejected)
        r.status = 'revised'
        r.reviewed_by = request.user
        r.reviewed_at = timezone.now()
        r.admin_notes = (r.admin_notes or '') + f"\nRevised to ₹{new_amount}" + (f". {note}" if note else "")
        r.save()

        messages.success(request, 'Request revised and budget set to revised amount.')
    except InvalidOperation:
        messages.error(request, 'Invalid amount format.')
    except Exception as e:
        messages.error(request, f'Failed to revise: {e}')
    return redirect('admin_budget_requests')

@login_required
@role_required(['manager'])
def manager_history(request):
    qs = BudgetRequest.objects.filter(requested_by=request.user).order_by('-requested_at')
    paginator = Paginator(qs, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    return render(request, 'manager_history.html', {
        'requests': page_obj.object_list,
        'page_obj': page_obj,
    })

def logout_view(request):
    """Logout user"""
    logout(request)
    messages.success(request, 'You have been logged out successfully.')
    return redirect('login')

@login_required
@role_required(['manager'])
def manager_edit_component(request, component_id):
    """Edit component - only accessible by manager role"""
    manager_profile = request.user.userprofile
    department = manager_profile.department
    
    if not department:
        messages.error(request, "You are not assigned to any department.")
        return redirect('manager_dashboard')
    
    # Get the component and ensure it belongs to manager's department
    component = get_object_or_404(Component, id=component_id, department=department)
    
    if request.method == 'POST':
        name = request.POST.get('name', '').strip()
        
        if not name:
            messages.error(request, "Component name is required.")
        else:
            # Check if another component with same name exists (excluding current component)
            if Component.objects.filter(department=department, name=name).exclude(id=component_id).exists():
                messages.error(request, f"A component with name '{name}' already exists in your department.")
            else:
                component.name = name
                component.save()
                messages.success(request, f"Component '{name}' updated successfully!")
                return redirect('manager_components')
    
    context = {
        'user': request.user,
        'role': request.user.userprofile.role,
        'department': department,
        'component': component,
    }
    
    return render(request, 'manager_edit_component.html', context)


@login_required
@role_required(['manager'])
def manager_delete_component(request, component_id):
    """Delete component - only accessible by manager role"""
    if request.method != 'POST':
        return redirect('manager_components')
    
    manager_profile = request.user.userprofile
    department = manager_profile.department
    
    if not department:
        messages.error(request, "You are not assigned to any department.")
        return redirect('manager_dashboard')
    
    # Get the component and ensure it belongs to manager's department
    component = get_object_or_404(Component, id=component_id, department=department)
    
    # Check if component has any expenses
    if component.expenses.exists():
        messages.error(request, f"Cannot delete component '{component.name}' because it has associated expenses.")
    else:
        component_name = component.name
        component.delete()
        messages.success(request, f"Component '{component_name}' deleted successfully!")
    
    return redirect('manager_components')


@login_required
@role_required(['manager'])
def manager_edit_expense(request, expense_id):
    """Edit expense - only accessible by manager role"""
    manager_profile = request.user.userprofile
    department = manager_profile.department
    
    if not department:
        messages.error(request, "You are not assigned to any department.")
        return redirect('manager_dashboard')
    
    # Get the expense and ensure it belongs to manager's department
    expense = get_object_or_404(Expense, id=expense_id, component__department=department)
    
    # Check if expense is already approved
    if expense.status == 'approved':
        messages.error(request, "Cannot edit an approved expense.")
        return redirect('manager_expenses')
    
    if request.method == 'POST':
        component_id = request.POST.get('component')
        amount = request.POST.get('amount')
        description = request.POST.get('description', '').strip()
        expense_date = request.POST.get('expense_date')
        
        if not all([component_id, amount, expense_date]):
            messages.error(request, "All required fields must be filled.")
        else:
            try:
                component = Component.objects.get(id=component_id, department=department)
                amount = Decimal(amount)
                
                if amount <= 0:
                    messages.error(request, "Amount must be greater than 0.")
                else:
                    # Update old component amount
                    old_component = expense.component
                    old_component.amount -= expense.amount
                    old_component.save()
                    
                    # Update expense
                    expense.component = component
                    expense.amount = amount
                    expense.description = description
                    expense.expense_date = expense_date
                    expense.save()
                    
                    # Update new component amount
                    component.amount += amount
                    component.save()
                    
                    messages.success(request, "Expense updated successfully!")
                    return redirect('manager_expenses')
            except Component.DoesNotExist:
                messages.error(request, "Invalid component selected.")
            except (ValueError, InvalidOperation):
                messages.error(request, "Invalid amount format.")
    
    components = Component.objects.filter(department=department)
    
    context = {
        'user': request.user,
        'role': request.user.userprofile.role,
        'department': department,
        'expense': expense,
        'components': components,
    }
    
    return render(request, 'manager_edit_expense.html', context)


@login_required
@role_required(['manager'])
def manager_delete_expense(request, expense_id):
    """Delete expense - only accessible by manager role"""
    if request.method != 'POST':
        return redirect('manager_expenses')
    
    manager_profile = request.user.userprofile
    department = manager_profile.department
    
    if not department:
        messages.error(request, "You are not assigned to any department.")
        return redirect('manager_dashboard')
    
    # Get the expense and ensure it belongs to manager's department
    expense = get_object_or_404(Expense, id=expense_id, component__department=department)
    
    # Check if expense is already approved
    if expense.status == 'approved':
        messages.error(request, "Cannot delete an approved expense.")
    else:
        # Update component amount
        component = expense.component
        component.amount -= expense.amount
        component.save()
        
        expense.delete()
        messages.success(request, "Expense deleted successfully!")
    
    return redirect('manager_expenses')


# Admin Department Views
@login_required
@role_required(['admin'])
def admin_departments(request):
    """Admin view all departments"""
    departments = Department.objects.all().order_by('-created_at')
    
    # Add managers to each department
    for dept in departments:
        dept.assigned_managers = dept.get_managers()
    
    context = {
        'departments': departments,
    }
    
    return render(request, 'admin_departments.html', context)


@login_required
@role_required(['admin'])
def admin_add_department(request):
    """Admin add new department"""
    if request.method == 'POST':
        name = request.POST.get('name', '').strip()
        code = request.POST.get('code', '').strip()
        description = request.POST.get('description', '').strip()
        selected_managers = request.POST.getlist('managers')
        
        if not name:
            messages.error(request, 'Department name is required.')
        else:
            try:
                # Create department
                department = Department.objects.create(
                    name=name,
                    code=code if code else None,
                    description=description if description else None
                )
                
                # Assign selected managers to this department
                if selected_managers:
                    for manager_id in selected_managers:
                        try:
                            user = User.objects.get(id=manager_id)
                            profile = user.userprofile
                            if profile.role == 'manager':
                                profile.department = department
                                profile.save()
                        except (User.DoesNotExist, UserProfile.DoesNotExist):
                            pass
                
                messages.success(request, f'Department "{name}" created successfully!')
                return redirect('admin_departments')
                
            except Exception as e:
                messages.error(request, f'Error creating department: {str(e)}')
    
    # Get all managers with their department info
    manager_users = User.objects.filter(userprofile__role='manager').select_related('userprofile__department')
    
    context = {
        'managers': manager_users,
    }
    
    return render(request, 'admin_add_department.html', context)


@login_required
@role_required(['admin'])
def admin_edit_department(request, department_id):
    """Admin edit department"""
    department = get_object_or_404(Department, id=department_id)
    
    if request.method == 'POST':
        name = request.POST.get('name', '').strip()
        code = request.POST.get('code', '').strip()
        description = request.POST.get('description', '').strip()
        selected_managers = request.POST.getlist('managers')
        
        if not name:
            messages.error(request, 'Department name is required.')
        else:
            try:
                # Update department info
                department.name = name
                department.code = code if code else None
                department.description = description if description else None
                department.save()
                
                # First, unassign all current managers from this department
                UserProfile.objects.filter(department=department, role='manager').update(department=None)
                
                # Then assign selected managers
                if selected_managers:
                    for manager_id in selected_managers:
                        try:
                            user = User.objects.get(id=manager_id)
                            profile = user.userprofile
                            if profile.role == 'manager' and (not profile.department or profile.department.id == department.id):
                                profile.department = department
                                profile.save()
                        except (User.DoesNotExist, UserProfile.DoesNotExist):
                            pass
                
                messages.success(request, f'Department "{name}" updated successfully!')
                return redirect('admin_departments')
                
            except Exception as e:
                messages.error(request, f'Error updating department: {str(e)}')
    
    # Get all managers with their department info
    manager_users = User.objects.filter(userprofile__role='manager').select_related('userprofile__department')
    
    context = {
        'department': department,
        'managers': manager_users,
    }
    
    return render(request, 'admin_edit_department.html', context)


@login_required
@role_required(['admin'])
def admin_delete_department(request, department_id):
    """Admin delete department"""
    if request.method != 'POST':
        return redirect('admin_departments')
    
    department = get_object_or_404(Department, id=department_id)
    
    if department.userprofile_set.exists():
        messages.error(request, f'Cannot delete department "{department.name}" because it has assigned users.')
    elif department.components.exists():
        messages.error(request, f'Cannot delete department "{department.name}" because it has components.')
    else:
        department_name = department.name
        department.delete()
        messages.success(request, f'Department "{department_name}" deleted successfully!')
    
    return redirect('admin_departments')


# Admin User Views
@login_required
@role_required(['admin'])
def admin_users(request):
    """Admin view all users"""
    users = User.objects.select_related('userprofile__department').all()
    
    context = {
        'user': request.user,
        'role': request.user.userprofile.role,
        'users': users,
    }
    
    return render(request, 'admin_users.html', context)


@login_required
@role_required(['admin'])
def admin_add_user(request):
    """Admin add new user"""
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        email = request.POST.get('email', '').strip()
        password = request.POST.get('password')
        confirm_password = request.POST.get('confirm_password')
        first_name = request.POST.get('first_name', '').strip()
        last_name = request.POST.get('last_name', '').strip()
        user_type = request.POST.get('user_type')
        department_id = request.POST.get('department')
        
        # Validation - only username, password, and user_type are required
        if not username:
            messages.error(request, 'Username is required.')
        elif not password:
            messages.error(request, 'Password is required.')
        elif not confirm_password:
            messages.error(request, 'Please confirm your password.')
        elif password != confirm_password:
            messages.error(request, 'Passwords do not match.')
        elif len(password) < 6:
            messages.error(request, 'Password must be at least 6 characters long.')
        elif not user_type:
            messages.error(request, 'User type is required.')
        elif User.objects.filter(username=username).exists():
            messages.error(request, f'Username "{username}" already exists.')
        elif email and User.objects.filter(email=email).exists():
            messages.error(request, f'Email "{email}" already registered.')
        else:
            try:
                # Create user with optional email
                user = User.objects.create_user(
                    username=username,
                    email=email if email else '',  # Empty string if no email
                    password=password,
                    first_name=first_name,
                    last_name=last_name
                )
                
                # Get department if provided
                department = None
                if department_id:
                    try:
                        department = Department.objects.get(id=department_id)
                    except Department.DoesNotExist:
                        messages.error(request, 'Invalid department selected.')
                        user.delete()  # Rollback user creation
                        return render(request, 'admin_add_user.html', {
                            'user': request.user,
                            'role': request.user.userprofile.role,
                            'departments': Department.objects.all(),
                        })
                
                # Create user profile
                UserProfile.objects.create(
                    user=user,
                    role=user_type,
                    department=department
                )
                
                messages.success(request, f'User "{username}" created successfully!')
                return redirect('admin_users')
                
            except Exception as e:
                messages.error(request, f'Error creating user: {str(e)}')
    
    departments = Department.objects.all()
    context = {
        'user': request.user,
        'role': request.user.userprofile.role,
        'departments': departments,
    }
    
    return render(request, 'admin_add_user.html', context)


@login_required
@role_required(['admin'])
def admin_edit_user(request, user_id):
    """Admin edit user"""
    edit_user = get_object_or_404(User, id=user_id)
    
    if request.method == 'POST':
        email = request.POST.get('email', '').strip()
        first_name = request.POST.get('first_name', '').strip()
        last_name = request.POST.get('last_name', '').strip()
        role = request.POST.get('role')
        department_id = request.POST.get('department')
        password = request.POST.get('password', '').strip()
        
        if not all([email, role]):
            messages.error(request, 'Email and role are required.')
        elif User.objects.filter(email=email).exclude(id=user_id).exists():
            messages.error(request, f'Email "{email}" already registered.')
        else:
            try:
                edit_user.email = email
                edit_user.first_name = first_name
                edit_user.last_name = last_name
                
                if password:
                    edit_user.set_password(password)
                
                edit_user.save()
                
                profile = edit_user.userprofile
                profile.role = role
                
                if department_id:
                    profile.department = Department.objects.get(id=department_id)
                else:
                    profile.department = None
                
                profile.save()
                
                messages.success(request, f'User "{edit_user.username}" updated successfully!')
                return redirect('admin_users')
            except Department.DoesNotExist:
                messages.error(request, 'Invalid department selected.')
            except Exception as e:
                messages.error(request, f'Error updating user: {str(e)}')
    
    departments = Department.objects.all()
    context = {
        'user': request.user,
        'role': request.user.userprofile.role,
        'edit_user': edit_user,
        'departments': departments,
    }
    
    return render(request, 'admin_edit_user.html', context)


@login_required
@role_required(['admin'])
def admin_delete_user(request, user_id):
    """Admin delete user"""
    if request.method != 'POST':
        return redirect('admin_users')
    
    delete_user = get_object_or_404(User, id=user_id)
    
    if delete_user == request.user:
        messages.error(request, 'You cannot delete your own account.')
    else:
        username = delete_user.username
        delete_user.delete()
        messages.success(request, f'User "{username}" deleted successfully!')
    
    return redirect('admin_users')


# Admin Budget Views
@login_required
@role_required(['admin'])
def admin_budgets(request):
    """Admin view all budgets"""
    budgets = Budget.objects.select_related('department', 'created_by').order_by('-month', '-created_at')
    departments = Department.objects.all()
    
    context = {
        'user': request.user,
        'role': request.user.userprofile.role,
        'budgets': budgets,
        'departments': departments,
    }
    
    return render(request, 'admin_budgets.html', context)


@login_required
@role_required(['admin'])
def admin_add_budget(request):
    """Admin add new budget"""
    if request.method == 'POST':
        department_id = request.POST.get('department')
        amount = request.POST.get('amount')
        budget_type = request.POST.get('budget_type')
        month = request.POST.get('month')
        notes = request.POST.get('notes', '').strip()
        
        if not all([department_id, amount, budget_type, month]):
            messages.error(request, 'All required fields must be filled.')
        else:
            try:
                department = Department.objects.get(id=department_id)
                month_date = date.fromisoformat(month + '-01')
                
                Budget.objects.create(
                    department=department,
                    amount=Decimal(amount),
                    budget_type=budget_type,
                    month=month_date,
                    notes=notes,
                    created_by=request.user
                )
                
                messages.success(request, f'Budget of ₹{amount} created successfully for {department.name}!')
                return redirect('admin_budgets')
            except Department.DoesNotExist:
                messages.error(request, 'Invalid department selected.')
            except Exception as e:
                messages.error(request, f'Error creating budget: {str(e)}')
    
    departments = Department.objects.all()
    context = {
        'user': request.user,
        'role': request.user.userprofile.role,
        'departments': departments,
        'current_month': date.today().strftime('%Y-%m'),
    }
    
    return render(request, 'admin_add_budget.html', context)


@login_required
@role_required(['admin'])
def admin_edit_budget(request, budget_id):
    """Admin edit budget"""
    budget = get_object_or_404(Budget, id=budget_id)
    
    if request.method == 'POST':
        amount = request.POST.get('amount')
        budget_type = request.POST.get('budget_type')
        month = request.POST.get('month')
        notes = request.POST.get('notes', '').strip()
        
        if not all([amount, budget_type, month]):
            messages.error(request, 'All required fields must be filled.')
        else:
            try:
                budget.amount = Decimal(amount)
                budget.budget_type = budget_type
                budget.month = date.fromisoformat(month + '-01')
                budget.notes = notes
                budget.save()
                
                messages.success(request, 'Budget updated successfully!')
                return redirect('admin_budgets')
            except Exception as e:
                messages.error(request, f'Error updating budget: {str(e)}')
    
    context = {
        'user': request.user,
        'role': request.user.userprofile.role,
        'budget': budget,
    }
    
    return render(request, 'admin_edit_budget.html', context)


@login_required
@role_required(['admin'])
def admin_delete_budget(request, budget_id):
    """Admin delete budget"""
    if request.method != 'POST':
        return redirect('admin_budgets')
    
    budget = get_object_or_404(Budget, id=budget_id)
    budget.delete()
    messages.success(request, 'Budget deleted successfully!')
    
    return redirect('admin_budgets')


# Admin Budget Request Views
@login_required
@role_required(['admin'])
def admin_budget_requests(request):
    """Admin view all budget requests"""
    status = request.GET.get('status')
    q = request.GET.get('q', '').strip()

    qs = (BudgetRequest.objects
          .select_related('department', 'requested_by')
          .order_by('-requested_at'))  # FIX: was '-created_at'

    if status in ('pending', 'approved', 'rejected'):
        qs = qs.filter(status=status)
    if q:
        qs = qs.filter(
            Q(department__name__icontains=q) |
            Q(reason__icontains=q) |
            Q(admin_notes__icontains=q) |
            Q(requested_by__username__icontains=q)
        )

    page_obj = Paginator(qs, 12).get_page(request.GET.get('page'))
    return render(request, 'admin_budget_requests.html', {
        'requests': page_obj.object_list,
        'page_obj': page_obj,
        'status_filter': status or '',
        'q': q,
    })


@login_required
@role_required(['admin'])
def admin_approve_budget_request(request, request_id):
    r = get_object_or_404(BudgetRequest, id=request_id)
    if r.status != 'pending':
        messages.error(request, 'Request is not pending.')
        return redirect('admin_budget_requests')
    try:
        month_key = r.month.strftime('%Y-%m')

        # Upsert the single increment row for (dept, month)
        inc_obj, created = Budget.objects.get_or_create(
            department=r.department,
            budget_type='increment',
            month=month_key,
            defaults={'amount': Decimal('0.00')}
        )
        inc_obj.amount = (inc_obj.amount + r.requested_amount).quantize(Decimal('0.01'))
        inc_obj.save()

        r.status = 'approved'
        r.reviewed_by = request.user
        r.reviewed_at = timezone.now()
        r.admin_notes = (r.admin_notes or '') + f"\nApproved +₹{r.requested_amount} on {timezone.now():%Y-%m-%d %H:%M}"
        r.save()
        messages.success(request, 'Request approved and increment applied.')
    except Exception as e:
        messages.error(request, f'Failed to approve: {e}')
    return redirect('admin_budget_requests')


@login_required
@role_required(['admin'])
def admin_reject_budget_request(request, request_id):
    r = get_object_or_404(BudgetRequest, id=request_id)
    if r.status != 'pending':
        messages.error(request, 'Request is not pending.')
        return redirect('admin_budget_requests')

    note = request.POST.get('note', '').strip()
    r.status = 'rejected'
    r.reviewed_by = request.user
    r.reviewed_at = timezone.now()
    if note:
        r.admin_notes = (r.admin_notes or '') + f"\nRejected: {note}"
    r.save()
    messages.success(request, 'Request rejected.')
    return redirect('admin_budget_requests')

@login_required
@role_required(['admin'])
def admin_revise_budget_request(request, request_id):
    r = get_object_or_404(BudgetRequest, id=request_id)
    if r.status != 'pending':
        messages.error(request, 'Request is not pending.')
        return redirect('admin_budget_requests')

    new_amount_raw = request.POST.get('new_amount')
    note = request.POST.get('note', '').strip()
    if not new_amount_raw:
        messages.error(request, 'New amount is required.')
        return redirect('admin_budget_requests')

    try:
        new_amount = Decimal(new_amount_raw).quantize(Decimal('0.01'))
        month_key = r.month.strftime('%Y-%m')

        # Set/overwrite the increment for this dept+month
        inc_obj, _ = Budget.objects.get_or_create(
            department=r.department,
            budget_type='increment',
            month=month_key,
            defaults={'amount': Decimal('0.00')}
        )
        inc_obj.amount = new_amount
        inc_obj.save()

        # Mark the request as revised (not rejected)
        r.status = 'revised'
        r.reviewed_by = request.user
        r.reviewed_at = timezone.now()
        r.admin_notes = (r.admin_notes or '') + f"\nRevised to ₹{new_amount}" + (f". {note}" if note else "")
        r.save()

        messages.success(request, 'Request revised and budget set to revised amount.')
    except InvalidOperation:
        messages.error(request, 'Invalid amount format.')
    except Exception as e:
        messages.error(request, f'Failed to revise: {e}')
    return redirect('admin_budget_requests')

@login_required
@role_required(['manager'])
def manager_history(request):
    qs = BudgetRequest.objects.filter(requested_by=request.user).order_by('-requested_at')
    paginator = Paginator(qs, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    return render(request, 'manager_history.html', {
        'requests': page_obj.object_list,
        'page_obj': page_obj,
    })

def logout_view(request):
    """Logout user"""
    logout(request)
    messages.success(request, 'You have been logged out successfully.')
    return redirect('login')

@login_required
@role_required(['manager'])
def manager_edit_component(request, component_id):
    """Edit component - only accessible by manager role"""
    manager_profile = request.user.userprofile
    department = manager_profile.department
    
    if not department:
        messages.error(request, "You are not assigned to any department.")
        return redirect('manager_dashboard')
    
    # Get the component and ensure it belongs to manager's department
    component = get_object_or_404(Component, id=component_id, department=department)
    
    if request.method == 'POST':
        name = request.POST.get('name', '').strip()
        
        if not name:
            messages.error(request, "Component name is required.")
        else:
            # Check if another component with same name exists (excluding current component)
            if Component.objects.filter(department=department, name=name).exclude(id=component_id).exists():
                messages.error(request, f"A component with name '{name}' already exists in your department.")
            else:
                component.name = name
                component.save()
                messages.success(request, f"Component '{name}' updated successfully!")
                return redirect('manager_components')
    
    context = {
        'user': request.user,
        'role': request.user.userprofile.role,
        'department': department,
        'component': component,
    }
    
    return render(request, 'manager_edit_component.html', context)


@login_required
@role_required(['manager'])
def manager_delete_component(request, component_id):
    """Delete component - only accessible by manager role"""
    if request.method != 'POST':
        return redirect('manager_components')
    
    manager_profile = request.user.userprofile
    department = manager_profile.department
    
    if not department:
        messages.error(request, "You are not assigned to any department.")
        return redirect('manager_dashboard')
    
    # Get the component and ensure it belongs to manager's department
    component = get_object_or_404(Component, id=component_id, department=department)
    
    # Check if component has any expenses
    if component.expenses.exists():
        messages.error(request, f"Cannot delete component '{component.name}' because it has associated expenses.")
    else:
        component_name = component.name
        component.delete()
        messages.success(request, f"Component '{component_name}' deleted successfully!")
    
    return redirect('manager_components')


@login_required
@role_required(['manager'])
def manager_edit_expense(request, expense_id):
    """Edit expense - only accessible by manager role"""
    manager_profile = request.user.userprofile
    department = manager_profile.department
    
    if not department:
        messages.error(request, "You are not assigned to any department.")
        return redirect('manager_dashboard')
    
    # Get the expense and ensure it belongs to manager's department
    expense = get_object_or_404(Expense, id=expense_id, component__department=department)
    
    # Check if expense is already approved
    if expense.status == 'approved':
        messages.error(request, "Cannot edit an approved expense.")
        return redirect('manager_expenses')
    
    if request.method == 'POST':
        component_id = request.POST.get('component')
        amount = request.POST.get('amount')
        description = request.POST.get('description', '').strip()
        expense_date = request.POST.get('expense_date')
        
        if not all([component_id, amount, expense_date]):
            messages.error(request, "All required fields must be filled.")
        else:
            try:
                component = Component.objects.get(id=component_id, department=department)
                amount = Decimal(amount)
                
                if amount <= 0:
                    messages.error(request, "Amount must be greater than 0.")
                else:
                    # Update old component amount
                    old_component = expense.component
                    old_component.amount -= expense.amount
                    old_component.save()
                    
                    # Update expense
                    expense.component = component
                    expense.amount = amount
                    expense.description = description
                    expense.expense_date = expense_date
                    expense.save()
                    
                    # Update new component amount
                    component.amount += amount
                    component.save()
                    
                    messages.success(request, "Expense updated successfully!")
                    return redirect('manager_expenses')
            except Component.DoesNotExist:
                messages.error(request, "Invalid component selected.")
            except (ValueError, InvalidOperation):
                messages.error(request, "Invalid amount format.")
    
    components = Component.objects.filter(department=department)
    
    context = {
        'user': request.user,
        'role': request.user.userprofile.role,
        'department': department,
        'expense': expense,
        'components': components,
    }
    
    return render(request, 'manager_edit_expense.html', context)


@login_required
@role_required(['manager'])
def manager_delete_expense(request, expense_id):
    """Delete expense - only accessible by manager role"""
    if request.method != 'POST':
        return redirect('manager_expenses')
    
    manager_profile = request.user.userprofile
    department = manager_profile.department
    
    if not department:
        messages.error(request, "You are not assigned to any department.")
        return redirect('manager_dashboard')
    
    # Get the expense and ensure it belongs to manager's department
    expense = get_object_or_404(Expense, id=expense_id, component__department=department)
    
    # Check if expense is already approved
    if expense.status == 'approved':
        messages.error(request, "Cannot delete an approved expense.")
    else:
        # Update component amount
        component = expense.component
        component.amount -= expense.amount
        component.save()
        
        expense.delete()
        messages.success(request, "Expense deleted successfully!")
    
    return redirect('manager_expenses')


# Admin Department Views
@login_required
@role_required(['admin'])
def admin_departments(request):
    """Admin view all departments"""
    departments = Department.objects.all().order_by('-created_at')
    
    # Add managers to each department
    for dept in departments:
        dept.assigned_managers = dept.get_managers()
    
    context = {
        'departments': departments,
    }
    
    return render(request, 'admin_departments.html', context)


@login_required
@role_required(['admin'])
def admin_add_department(request):
    """Admin add new department"""
    if request.method == 'POST':
        name = request.POST.get('name', '').strip()
        code = request.POST.get('code', '').strip()
        description = request.POST.get('description', '').strip()
        selected_managers = request.POST.getlist('managers')
        
        if not name:
            messages.error(request, 'Department name is required.')
        else:
            try:
                # Create department
                department = Department.objects.create(
                    name=name,
                    code=code if code else None,
                    description=description if description else None
                )
                
                # Assign selected managers to this department
                if selected_managers:
                    for manager_id in selected_managers:
                        try:
                            user = User.objects.get(id=manager_id)
                            profile = user.userprofile
                            if profile.role == 'manager':
                                profile.department = department
                                profile.save()
                        except (User.DoesNotExist, UserProfile.DoesNotExist):
                            pass
                
                messages.success(request, f'Department "{name}" created successfully!')
                return redirect('admin_departments')
                
            except Exception as e:
                messages.error(request, f'Error creating department: {str(e)}')
    
    # Get all managers with their department info
    manager_users = User.objects.filter(userprofile__role='manager').select_related('userprofile__department')
    
    context = {
        'managers': manager_users,
    }
    
    return render(request, 'admin_add_department.html', context)


@login_required
@role_required(['admin'])
def admin_edit_department(request, department_id):
    """Admin edit department"""
    department = get_object_or_404(Department, id=department_id)
    
    if request.method == 'POST':
        name = request.POST.get('name', '').strip()
        code = request.POST.get('code', '').strip()
        description = request.POST.get('description', '').strip()
        selected_managers = request.POST.getlist('managers')
        
        if not name:
            messages.error(request, 'Department name is required.')
        else:
            try:
                # Update department info
                department.name = name
                department.code = code if code else None
                department.description = description if description else None
                department.save()
                
                # First, unassign all current managers from this department
                UserProfile.objects.filter(department=department, role='manager').update(department=None)
                
                # Then assign selected managers
                if selected_managers:
                    for manager_id in selected_managers:
                        try:
                            user = User.objects.get(id=manager_id)
                            profile = user.userprofile
                            if profile.role == 'manager' and (not profile.department or profile.department.id == department.id):
                                profile.department = department
                                profile.save()
                        except (User.DoesNotExist, UserProfile.DoesNotExist):
                            pass
                
                messages.success(request, f'Department "{name}" updated successfully!')
                return redirect('admin_departments')
                
            except Exception as e:
                messages.error(request, f'Error updating department: {str(e)}')
    
    # Get all managers with their department info
    manager_users = User.objects.filter(userprofile__role='manager').select_related('userprofile__department')
    
    context = {
        'department': department,
        'managers': manager_users,
    }
    
    return render(request, 'admin_edit_department.html', context)


@login_required
@role_required(['admin'])
def admin_delete_department(request, department_id):
    """Admin delete department"""
    if request.method != 'POST':
        return redirect('admin_departments')
    
    department = get_object_or_404(Department, id=department_id)
    
    if department.userprofile_set.exists():
        messages.error(request, f'Cannot delete department "{department.name}" because it has assigned users.')
    elif department.components.exists():
        messages.error(request, f'Cannot delete department "{department.name}" because it has components.')
    else:
        department_name = department.name
        department.delete()
        messages.success(request, f'Department "{department_name}" deleted successfully!')
    
    return redirect('admin_departments')


# Admin User Views
@login_required
@role_required(['admin'])
def admin_users(request):
    """Admin view all users"""
    users = User.objects.select_related('userprofile__department').all()
    
    context = {
        'user': request.user,
        'role': request.user.userprofile.role,
        'users': users,
    }
    
    return render(request, 'admin_users.html', context)


@login_required
@role_required(['admin'])
def admin_add_user(request):
    """Admin add new user"""
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        email = request.POST.get('email', '').strip()
        password = request.POST.get('password')
        confirm_password = request.POST.get('confirm_password')
        first_name = request.POST.get('first_name', '').strip()
        last_name = request.POST.get('last_name', '').strip()
        user_type = request.POST.get('user_type')
        department_id = request.POST.get('department')
        
        # Validation - only username, password, and user_type are required
        if not username:
            messages.error(request, 'Username is required.')
        elif not password:
            messages.error(request, 'Password is required.')
        elif not confirm_password:
            messages.error(request, 'Please confirm your password.')
        elif password != confirm_password:
            messages.error(request, 'Passwords do not match.')
        elif len(password) < 6:
            messages.error(request, 'Password must be at least 6 characters long.')
        elif not user_type:
            messages.error(request, 'User type is required.')
        elif User.objects.filter(username=username).exists():
            messages.error(request, f'Username "{username}" already exists.')
        elif email and User.objects.filter(email=email).exists():
            messages.error(request, f'Email "{email}" already registered.')
        else:
            try:
                # Create user with optional email
                user = User.objects.create_user(
                    username=username,
                    email=email if email else '',  # Empty string if no email
                    password=password,
                    first_name=first_name,
                    last_name=last_name
                )
                
                # Get department if provided
                department = None
                if department_id:
                    try:
                        department = Department.objects.get(id=department_id)
                    except Department.DoesNotExist:
                        messages.error(request, 'Invalid department selected.')
                        user.delete()  # Rollback user creation
                        return render(request, 'admin_add_user.html', {
                            'user': request.user,
                            'role': request.user.userprofile.role,
                            'departments': Department.objects.all(),
                        })
                
                # Create user profile
                UserProfile.objects.create(
                    user=user,
                    role=user_type,
                    department=department
                )
                
                messages.success(request, f'User "{username}" created successfully!')
                return redirect('admin_users')
                
            except Exception as e:
                messages.error(request, f'Error creating user: {str(e)}')
    
    departments = Department.objects.all()
    context = {
        'user': request.user,
        'role': request.user.userprofile.role,
        'departments': departments,
    }
    
    return render(request, 'admin_add_user.html', context)


@login_required
@role_required(['admin'])
def admin_edit_user(request, user_id):
    """Admin edit user"""
    edit_user = get_object_or_404(User, id=user_id)
    
    if request.method == 'POST':
        email = request.POST.get('email', '').strip()
        first_name = request.POST.get('first_name', '').strip()
        last_name = request.POST.get('last_name', '').strip()
        role = request.POST.get('role')
        department_id = request.POST.get('department')
        password = request.POST.get('password', '').strip()
        
        if not all([email, role]):
            messages.error(request, 'Email and role are required.')
        elif User.objects.filter(email=email).exclude(id=user_id).exists():
            messages.error(request, f'Email "{email}" already registered.')
        else:
            try:
                edit_user.email = email
                edit_user.first_name = first_name
                edit_user.last_name = last_name
                
                if password:
                    edit_user.set_password(password)
                
                edit_user.save()
                
                profile = edit_user.userprofile
                profile.role = role
                
                if department_id:
                    profile.department = Department.objects.get(id=department_id)
                else:
                    profile.department = None
                
                profile.save()
                
                messages.success(request, f'User "{edit_user.username}" updated successfully!')
                return redirect('admin_users')
            except Department.DoesNotExist:
                messages.error(request, 'Invalid department selected.')
            except Exception as e:
                messages.error(request, f'Error updating user: {str(e)}')
    
    departments = Department.objects.all()
    context = {
        'user': request.user,
        'role': request.user.userprofile.role,
        'edit_user': edit_user,
        'departments': departments,
    }
    
    return render(request, 'admin_edit_user.html', context)


@login_required
@role_required(['admin'])
def admin_delete_user(request, user_id):
    """Admin delete user"""
    if request.method != 'POST':
        return redirect('admin_users')
    
    delete_user = get_object_or_404(User, id=user_id)
    
    if delete_user == request.user:
        messages.error(request, 'You cannot delete your own account.')
    else:
        username = delete_user.username
        delete_user.delete()
        messages.success(request, f'User "{username}" deleted successfully!')
    
    return redirect('admin_users')


# Admin Budget Views
@login_required
@role_required(['admin'])
def admin_budgets(request):
    """Admin view all budgets"""
    budgets = Budget.objects.select_related('department', 'created_by').order_by('-month', '-created_at')
    departments = Department.objects.all()
    
    context = {
        'user': request.user,
        'role': request.user.userprofile.role,
        'budgets': budgets,
        'departments': departments,
    }
    
    return render(request, 'admin_budgets.html', context)


@login_required
@role_required(['admin'])
def admin_add_budget(request):
    """Admin add new budget"""
    if request.method == 'POST':
        department_id = request.POST.get('department')
        amount = request.POST.get('amount')
        budget_type = request.POST.get('budget_type')
        month = request.POST.get('month')
        notes = request.POST.get('notes', '').strip()
        
        if not all([department_id, amount, budget_type, month]):
            messages.error(request, 'All required fields must be filled.')
        else:
            try:
                department = Department.objects.get(id=department_id)
                month_date = date.fromisoformat(month + '-01')
                
                Budget.objects.create(
                    department=department,
                    amount=Decimal(amount),
                    budget_type=budget_type,
                    month=month_date,
                    notes=notes,
                    created_by=request.user
                )
                
                messages.success(request, f'Budget of ₹{amount} created successfully for {department.name}!')
                return redirect('admin_budgets')
            except Department.DoesNotExist:
                messages.error(request, 'Invalid department selected.')
            except Exception as e:
                messages.error(request, f'Error creating budget: {str(e)}')
    
    departments = Department.objects.all()
    context = {
        'user': request.user,
        'role': request.user.userprofile.role,
        'departments': departments,
        'current_month': date.today().strftime('%Y-%m'),
    }
    
    return render(request, 'admin_add_budget.html', context)


@login_required
@role_required(['admin'])
def admin_edit_budget(request, budget_id):
    """Admin edit budget"""
    budget = get_object_or_404(Budget, id=budget_id)
    
    if request.method == 'POST':
        amount = request.POST.get('amount')
        budget_type = request.POST.get('budget_type')
        month = request.POST.get('month')
        notes = request.POST.get('notes', '').strip()
        
        if not all([amount, budget_type, month]):
            messages.error(request, 'All required fields must be filled.')
        else:
            try:
                budget.amount = Decimal(amount)
                budget.budget_type = budget_type
                budget.month = date.fromisoformat(month + '-01')
                budget.notes = notes
                budget.save()
                
                messages.success(request, 'Budget updated successfully!')
                return redirect('admin_budgets')
            except Exception as e:
                messages.error(request, f'Error updating budget: {str(e)}')
    
    context = {
        'user': request.user,
        'role': request.user.userprofile.role,
        'budget': budget,
    }
    
    return render(request, 'admin_edit_budget.html', context)


@login_required
@role_required(['admin'])
def admin_delete_budget(request, budget_id):
    """Admin delete budget"""
    if request.method != 'POST':
        return redirect('admin_budgets')
    
    budget = get_object_or_404(Budget, id=budget_id)
    budget.delete()
    messages.success(request, 'Budget deleted successfully!')
    
    return redirect('admin_budgets')


# Admin Budget Request Views
@login_required
@role_required(['admin'])
def admin_budget_requests(request):
    """Admin view all budget requests"""
    status = request.GET.get('status')
    q = request.GET.get('q', '').strip()

    qs = (BudgetRequest.objects
          .select_related('department', 'requested_by')
          .order_by('-requested_at'))  # FIX: was '-created_at'

    if status in ('pending', 'approved', 'rejected'):
        qs = qs.filter(status=status)
    if q:
        qs = qs.filter(
            Q(department__name__icontains=q) |
            Q(reason__icontains=q) |
            Q(admin_notes__icontains=q) |
            Q(requested_by__username__icontains=q)
        )

    page_obj = Paginator(qs, 12).get_page(request.GET.get('page'))
    return render(request, 'admin_budget_requests.html', {
        'requests': page_obj.object_list,
        'page_obj': page_obj,
        'status_filter': status or '',
        'q': q,
    })


@login_required
@role_required(['admin'])
def admin_approve_budget_request(request, request_id):
    r = get_object_or_404(BudgetRequest, id=request_id)
    if r.status != 'pending':
        messages.error(request, 'Request is not pending.')
        return redirect('admin_budget_requests')
    try:
        month_key = r.month.strftime('%Y-%m')

        # Upsert the single increment row for (dept, month)
        inc_obj, created = Budget.objects.get_or_create(
            department=r.department,
            budget_type='increment',
            month=month_key,
            defaults={'amount': Decimal('0.00')}
        )
        inc_obj.amount = (inc_obj.amount + r.requested_amount).quantize(Decimal('0.01'))
        inc_obj.save()

        r.status = 'approved'
        r.reviewed_by = request.user
        r.reviewed_at = timezone.now()
        r.admin_notes = (r.admin_notes or '') + f"\nApproved +₹{r.requested_amount} on {timezone.now():%Y-%m-%d %H:%M}"
        r.save()
        messages.success(request, 'Request approved and increment applied.')
    except Exception as e:
        messages.error(request, f'Failed to approve: {e}')
    return redirect('admin_budget_requests')


@login_required
@role_required(['admin'])
def admin_reject_budget_request(request, request_id):
    r = get_object_or_404(BudgetRequest, id=request_id)
    if r.status != 'pending':
        messages.error(request, 'Request is not pending.')
        return redirect('admin_budget_requests')

    note = request.POST.get('note', '').strip()
    r.status = 'rejected'
    r.reviewed_by = request.user
    r.reviewed_at = timezone.now()
    if note:
        r.admin_notes = (r.admin_notes or '') + f"\nRejected: {note}"
    r.save()
    messages.success(request, 'Request rejected.')
    return redirect('admin_budget_requests')

@login_required
@role_required(['admin'])
def admin_revise_budget_request(request, request_id):
    r = get_object_or_404(BudgetRequest, id=request_id)
    if r.status != 'pending':
        messages.error(request, 'Request is not pending.')
        return redirect('admin_budget_requests')

    new_amount_raw = request.POST.get('new_amount')
    note = request.POST.get('note', '').strip()
    if not new_amount_raw:
        messages.error(request, 'New amount is required.')
        return redirect('admin_budget_requests')

    try:
        new_amount = Decimal(new_amount_raw).quantize(Decimal('0.01'))
        month_key = r.month.strftime('%Y-%m')

        # Set/overwrite the increment for this dept+month
        inc_obj, _ = Budget.objects.get_or_create(
            department=r.department,
            budget_type='increment',
            month=month_key,
            defaults={'amount': Decimal('0.00')}
        )
        inc_obj.amount = new_amount
        inc_obj.save()

        # Mark the request as revised (not rejected)
        r.status = 'revised'
        r.reviewed_by = request.user
        r.reviewed_at = timezone.now()
        r.admin_notes = (r.admin_notes or '') + f"\nRevised to ₹{new_amount}" + (f". {note}" if note else "")
        r.save()

        messages.success(request, 'Request revised and budget set to revised amount.')
    except InvalidOperation:
        messages.error(request, 'Invalid amount format.')
    except Exception as e:
        messages.error(request, f'Failed to revise: {e}')
    return redirect('admin_budget_requests')

@login_required
@role_required(['manager'])
def manager_history(request):
    qs = BudgetRequest.objects.filter(requested_by=request.user).order_by('-requested_at')
    paginator = Paginator(qs, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    return render(request, 'manager_history.html', {
        'requests': page_obj.object_list,
        'page_obj': page_obj,
    })

def logout_view(request):
    """Logout user"""
    logout(request)
    messages.success(request, 'You have been logged out successfully.')
    return redirect('login')

@login_required
@role_required(['manager'])
def manager_edit_component(request, component_id):
    """Edit component - only accessible by manager role"""
    manager_profile = request.user.userprofile
    department = manager_profile.department
    
    if not department:
        messages.error(request, "You are not assigned to any department.")
        return redirect('manager_dashboard')
    
    # Get the component and ensure it belongs to manager's department
    component = get_object_or_404(Component, id=component_id, department=department)
    
    if request.method == 'POST':
        name = request.POST.get('name', '').strip()
        
        if not name:
            messages.error(request, "Component name is required.")
        else:
            # Check if another component with same name exists (excluding current component)
            if Component.objects.filter(department=department, name=name).exclude(id=component_id).exists():
                messages.error(request, f"A component with name '{name}' already exists in your department.")
            else:
                component.name = name
                component.save()
                messages.success(request, f"Component '{name}' updated successfully!")
                return redirect('manager_components')
    
    context = {
        'user': request.user,
        'role': request.user.userprofile.role,
        'department': department,
        'component': component,
    }
    
    return render(request, 'manager_edit_component.html', context)


@login_required
@role_required(['manager'])
def manager_delete_component(request, component_id):
    """Delete component - only accessible by manager role"""
    if request.method != 'POST':
        return redirect('manager_components')
    
    manager_profile = request.user.userprofile
    department = manager_profile.department
    
    if not department:
        messages.error(request, "You are not assigned to any department.")
        return redirect('manager_dashboard')
    
    # Get the component and ensure it belongs to manager's department
    component = get_object_or_404(Component, id=component_id, department=department)
    
    # Check if component has any expenses
    if component.expenses.exists():
        messages.error(request, f"Cannot delete component '{component.name}' because it has associated expenses.")
    else:
        component_name = component.name
        component.delete()
        messages.success(request, f"Component '{component_name}' deleted successfully!")
    
    return redirect('manager_components')


@login_required
@role_required(['manager'])
def manager_edit_expense(request, expense_id):
    """Edit expense - only accessible by manager role"""
    manager_profile = request.user.userprofile
    department = manager_profile.department
    
    if not department:
        messages.error(request, "You are not assigned to any department.")
        return redirect('manager_dashboard')
    
    # Get the expense and ensure it belongs to manager's department
    expense = get_object_or_404(Expense, id=expense_id, component__department=department)
    
    # Check if expense is already approved
    if expense.status == 'approved':
        messages.error(request, "Cannot edit an approved expense.")
        return redirect('manager_expenses')
    
    if request.method == 'POST':
        component_id = request.POST.get('component')
        amount = request.POST.get('amount')
        description = request.POST.get('description', '').strip()
        expense_date = request.POST.get('expense_date')
        
        if not all([component_id, amount, expense_date]):
            messages.error(request, "All required fields must be filled.")
        else:
            try:
                component = Component.objects.get(id=component_id, department=department)
                amount = Decimal(amount)
                
                if amount <= 0:
                    messages.error(request, "Amount must be greater than 0.")
                else:
                    # Update old component amount
                    old_component = expense.component
                    old_component.amount -= expense.amount
                    old_component.save()
                    
                    # Update expense
                    expense.component = component
                    expense.amount = amount
                    expense.description = description
                    expense.expense_date = expense_date
                    expense.save()
                    
                    # Update new component amount
                    component.amount += amount
                    component.save()
                    
                    messages.success(request, "Expense updated successfully!")
                    return redirect('manager_expenses')
            except Component.DoesNotExist:
                messages.error(request, "Invalid component selected.")
            except (ValueError, InvalidOperation):
                messages.error(request, "Invalid amount format.")
    
    components = Component.objects.filter(department=department)
    
    context = {
        'user': request.user,
        'role': request.user.userprofile.role,
        'department': department,
        'expense': expense,
        'components': components,
    }
    
    return render(request, 'manager_edit_expense.html', context)


@login_required
@role_required(['manager'])
def manager_delete_expense(request, expense_id):
    """Delete expense - only accessible by manager role"""
    if request.method != 'POST':
        return redirect('manager_expenses')
    
    manager_profile = request.user.userprofile
    department = manager_profile.department
    
    if not department:
        messages.error(request, "You are not assigned to any department.")
        return redirect('manager_dashboard')
    
    # Get the expense and ensure it belongs to manager's department
    expense = get_object_or_404(Expense, id=expense_id, component__department=department)
    
    # Check if expense is already approved
    if expense.status == 'approved':
        messages.error(request, "Cannot delete an approved expense.")
    else:
        # Update component amount
        component = expense.component
        component.amount -= expense.amount
        component.save()
        
        expense.delete()
        messages.success(request, "Expense deleted successfully!")
    
    return redirect('manager_expenses')
