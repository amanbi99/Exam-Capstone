from django.shortcuts import redirect
from django.http import HttpResponse, HttpResponseRedirect


def unauthenticated_user_required(view_function):
    def wrapper(request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect('exam:student_index')
        return view_function(request, *args, **kwargs)

    return wrapper


def allowed_users(user_roles=[]):
    def decorator(view_function):
        def wrapper(request, *args, **kwargs):
            if groups := request.user.groups.all():
                if any(group.name in user_roles for group in groups):
                    return view_function(request, *args, **kwargs)
                return redirect(f"exam:{groups[0].name}_index")
            elif request.user.is_superuser:
                return HttpResponseRedirect('/admin')
            else:
                return HttpResponse("who are you?")

        return wrapper

    return decorator
