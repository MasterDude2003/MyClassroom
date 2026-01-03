from django.urls import path, include
from . import views


urlpatterns = [
    path('', views.home, name='home'),
    path('register/', views.register, name='register'),
    path('create-class/', views.create_classroom, name='create_classroom'),
    path('join-class/', views.join_classroom, name='join_classroom'),
    
    # NEW URLs for Assignments
    path('class/<int:pk>/', views.classroom_detail, name='classroom_detail'),
    path('class/<int:pk>/assignment/add/', views.create_assignment, name='create_assignment'),
    path('assignment/<int:assignment_id>/submit/', views.submit_assignment, name='submit_assignment'),
    path('assignment/<int:assignment_id>/submissions/', views.assignment_submissions, name='assignment_submissions'),
    # ... inside urlpatterns ...
    path('class/<int:pk>/attendance/mark/', views.mark_attendance, name='mark_attendance'),
    path('class/<int:pk>/attendance/my-stats/', views.view_attendance, name='view_attendance'),
    path('assignment/<int:pk>/detail/', views.assignment_detail, name='assignment_detail'),
    path('profile/', views.profile, name='profile'),
    path('assignment/<int:pk>/delete/', views.delete_assignment, name='delete_assignment'),
    path('class/<int:pk>/material/add/', views.create_material, name='create_material'),
    path('class/<int:pk>/announcement/add/', views.create_announcement, name='create_announcement'),
    path('class/<int:pk>/archive/', views.archive_classroom, name='archive_classroom'),
    path('class/<int:pk>/unenroll/', views.unenroll_classroom, name='unenroll_classroom'),
    path('submission/<int:submission_id>/grade/', views.grade_submission, name='grade_submission'),
    path('announcements/', views.all_announcements, name='all_announcements'),
    path('attendance/', views.overall_attendance, name='overall_attendance'),
    path('account/delete/', views.delete_account, name='delete_account'),
    path('hod/dashboard/', views.hod_dashboard, name='hod_dashboard'),
    path('hod/delete/<int:user_id>/', views.hod_delete_user, name='hod_delete_user'),
    path('classroom/<int:pk>/edit/', views.edit_classroom, name='edit_classroom'),
    path('timetable/', views.timetable_view, name='timetable'),
    path('classroom/<int:pk>/timetable/', views.classroom_timetable, name='classroom_timetable'),
    path('timetable/add/<int:classroom_id>/<int:day_id>/<int:hour>/', views.add_timetable_slot, name='add_timetable_slot'),
    path('hod/approve_slot/<int:slot_id>/', views.approve_slot, name='approve_slot'),
    path('hod/reject_slot/<int:slot_id>/', views.reject_slot, name='reject_slot'),
    path('profile/id-card/', views.view_id_card, name='view_id_card'),
    path('profile/edit/', views.edit_profile, name='edit_profile'),
    path('notification/<int:pk>/read/', views.mark_notification_read, name='mark_notification_read'),
    path('todo/', views.todo_list, name='todo_list'),
    path('login/', views.custom_login, name='login'),
    path('', views.home, name='home'),
    path('register/', views.register, name='register'),
    
    # --- FIX START ---
    # 1. Override the default 'accounts/login/' path so redirects go to YOUR view
    path('accounts/login/', views.custom_login), 
    
    # 2. Define the main 'login' URL pointing to your view
    path('login/', views.custom_login, name='login'),
    # --- FIX END ---

    path('create-class/', views.create_classroom, name='create_classroom'),
    path('join-class/', views.join_classroom, name='join_classroom'),
    
    # ... (keep all your other existing paths here) ...
    
    # Keep this at the END (it handles logout, password reset, etc.)

    path('hod/notify/', views.hod_send_notification, name='hod_broadcast'), # Bulk
    path('hod/notify/<int:user_id>/', views.hod_send_notification, name='hod_message_user'), # Specific
    path('hod/stats/<int:user_id>/', views.hod_user_stats, name='hod_user_stats'), # Stats
    path('notifications/', views.all_notifications, name='all_notifications'),
    path('accounts/', include('django.contrib.auth.urls')),
]