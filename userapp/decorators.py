from django.shortcuts import redirect
from django.contrib import messages
from functools import wraps

def role_required(allowed_roles):
    """Decorator to check if user has required role"""
    def decorator(view_func):
        @wraps(view_func)
        def wrapped_view(request, *args, **kwargs):
            if not hasattr(request.user, 'userprofile'):
                messages.error(request, 'No profile found for your account.')
                return redirect('login')
            
            if request.user.userprofile.role not in allowed_roles:
                messages.error(request, 'Access denied. You do not have permission to access this page.')
                return redirect('login_redirect')
            
            return view_func(request, *args, **kwargs)
        return wrapped_view
    return decorator