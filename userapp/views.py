from django.shortcuts import redirect, render
from django.contrib.auth.decorators import login_required
from django.contrib.auth import logout
from django.contrib import messages
from .decorators import role_required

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
@role_required(['manager'])
def manager_dashboard(request):
    """Manager dashboard - only accessible by manager role"""
    return render(request, 'manager_dashboard.html', {
        'user': request.user,
        'role': request.user.userprofile.role
    })

def logout_view(request):
    """Logout user"""
    logout(request)
    messages.success(request, 'You have been logged out successfully.')
    return redirect('login')
