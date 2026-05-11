from .views import get_user_role


def user_role(request):
    role = get_user_role(request.user)
    return {
        'user_role': role,
        'is_manager': role == 'manager',
        'is_service': role == 'service',
        'is_client': role == 'client',
    }
