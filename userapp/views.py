from django.shortcuts import redirect, render
from django.contrib.auth.decorators import login_required
from django.contrib.auth import logout
from django.contrib.auth.models import User
from django.contrib import messages
from django.db.models import Sum, Count
from .decorators import role_required
from .models import Department, UserProfile
from finance.models import Component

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
        total_expenses = components.aggregate(total=Sum('amount'))['total'] or 0
        
        # Get team members in the same department
        team_members = UserProfile.objects.filter(department=department, role='manager').count()
        
        context = {
            'user': request.user,
            'role': request.user.userprofile.role,
            'department': department,
            'components_count': components_count,
            'total_expenses': total_expenses,
            'team_members': team_members,
            'recent_components': components[:5],  # Last 5 components
        }
    else:
        context = {
            'user': request.user,
            'role': request.user.userprofile.role,
            'department': None,
            'components_count': 0,
            'total_expenses': 0,
            'team_members': 0,
            'recent_components': [],
        }
    
    return render(request, 'manager_dashboard.html', context)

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

def logout_view(request):
    """Logout user"""
    logout(request)
    messages.success(request, 'You have been logged out successfully.')
    return redirect('login')
