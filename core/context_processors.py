from .models import Notification, Classroom

def global_context(request):
    """
    Makes notifications and sidebar data available to EVERY template.
    """
    context = {}
    
    if request.user.is_authenticated:
        # 1. Notifications
        context['notifications'] = Notification.objects.filter(
            recipient=request.user, 
            is_read=False
        ).order_by('-created_at')

        # 2. Sidebar Classes (Replaces 'active_classes' in views)
        if request.user.is_teacher:
            context['sidebar_classes'] = request.user.teaching_classes.all()
        else:
            # Get enrolled classes that are NOT archived
            context['sidebar_classes'] = request.user.enrolled_classes.exclude(
                id__in=request.user.archived_classes.all()
            )
            
    return context