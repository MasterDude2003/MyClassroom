import datetime
from django.contrib.auth import authenticate, login
from django.contrib import messages
import re # For password regex checks
from datetime import time, timedelta, date
from django.contrib.auth import logout
from django.contrib.auth.models import User # Ensure User is imported
from django.contrib import messages
from django.contrib.auth.forms import UserCreationForm
from .forms import ProfileUpdateForm
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from datetime import timedelta
from .models import User, Classroom, Assignment, Submission, Attendance, Comment, Announcement, CourseMaterial, TimeTableSlot, Notification

# In MyClassroom/core/views.py

# 1. Custom Login View (Handles specific error messages)
def custom_login(request):
    if request.user.is_authenticated:
        return redirect('home')
        
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        
        # 1. Check Username specifically
        try:
            user_check = User.objects.get(username=username)
        except User.DoesNotExist:
            messages.error(request, "Username does not exist.")
            return render(request, 'registration/login.html')
            
        # 2. Check Password
        user = authenticate(request, username=username, password=password)
        
        if user is not None:
            login(request, user)
            return redirect('home')
        else:
            messages.error(request, "Incorrect password.")
            return render(request, 'registration/login.html')
    
    return render(request, 'registration/login.html')


# 2. Updated Register View (Enforces Password Rules)
def register(request):
    if request.user.is_authenticated:
        return redirect('home')

    if request.method == 'POST':
        username = request.POST.get('username')
        email = request.POST.get('email')
        password = request.POST.get('password')
        role = request.POST.get('role')
        
        # --- PASSWORD VALIDATION LOGIC ---
        errors = []
        if len(password) < 8:
            errors.append("Password must be at least 8 characters long.")
        if not re.search(r"[A-Z]", password):
            errors.append("Password must contain at least one uppercase letter.")
        if not re.search(r"[a-z]", password):
            errors.append("Password must contain at least one lowercase letter.")
        if not re.search(r"[0-9]", password):
            errors.append("Password must contain at least one digit.")
        # ----------------------------------

        if errors:
            for error in errors:
                messages.error(request, error)
            return render(request, 'register.html', {'error': errors[0]}) # Show first error

        try:
            # Check if username already taken
            if User.objects.filter(username=username).exists():
                messages.error(request, "Username already taken.")
                return render(request, 'register.html')

            user = User.objects.create_user(username=username, email=email, password=password)
            
            if role == 'teacher':
                user.is_teacher = True
            else:
                user.is_student = True
            user.save()
            
            login(request, user)
            return redirect('home')
            
        except Exception as e:
            messages.error(request, str(e))
            return render(request, 'register.html')
            
    return render(request, 'register.html')
# Helper to format time ranges (e.g., "8 AM - 9 AM")
def get_time_slots():
    slots = []
    for h in range(8, 18): # 8 AM to 5 PM start times
        start = time(hour=h)
        end = time(hour=h+1)
        # Format: "8 AM - 9 AM"
        label = f"{start.strftime('%I %p').lstrip('0')} - {end.strftime('%I %p').lstrip('0')}"
        slots.append((start, label))
    return slots

# 2. Home Page (The Dashboard)
@login_required
def home(request):
    if request.user.is_teacher:
        # Teachers see all their classes (Active)
        active_classes = request.user.teaching_classes.all()
        archived_classes = [] # Teachers don't archive anymore per your request
    else:
        # Students: Active = Enrolled AND NOT in archived_by list
        all_classes = request.user.enrolled_classes.all()
        active_classes = all_classes.exclude(id__in=request.user.archived_classes.all())
        archived_classes = request.user.archived_classes.all()
    
    return render(request, 'home.html', {
        'active_classes': active_classes,
        'archived_classes': archived_classes,
        'is_teacher': request.user.is_teacher
    })
# 3. Create Classroom (Teachers Only)
@login_required
def create_classroom(request):
    if not request.user.is_teacher:
        return redirect('home')
        
    if request.method == 'POST':
        name = request.POST.get('name')
        subject = request.POST.get('subject')
        section = request.POST.get('section')
        
        Classroom.objects.create(
            teacher=request.user,
            name=name,
            subject=subject,
            section=section
        )
        return redirect('home')
        
    return render(request, 'create_classroom.html')

# 4. Join Classroom (Students Only)
@login_required
def join_classroom(request):
    if request.user.is_teacher:
        return redirect('home')

    if request.method == 'POST':
        code = request.POST.get('code')
        try:
            classroom = Classroom.objects.get(class_code=code)
            # Add student to the class
            classroom.students.add(request.user)
            return redirect('home')
        except Classroom.DoesNotExist:
            return render(request, 'join_classroom.html', {'error': 'Invalid Class Code'})
            
    return render(request, 'join_classroom.html')
# ... (keep all your previous imports and functions above)

# 5. Open a Specific Class (The Stream)
@login_required
def classroom_detail(request, pk):
    classroom = get_object_or_404(Classroom, pk=pk)
    
    # Fetch all 3 types of content
    assignments = classroom.assignments.all().order_by('-created_at')
    materials = classroom.materials.all().order_by('-uploaded_at')
    announcements = classroom.announcements.all().order_by('-created_at')
    
    # Logic for Student Submission status (same as before)
    if not request.user.is_teacher:
        my_submissions = Submission.objects.filter(
            student=request.user, 
            assignment__classroom=classroom
        )
        submission_map = {sub.assignment.id: sub for sub in my_submissions}
        for assignment in assignments:
            assignment.my_submission = submission_map.get(assignment.id)

    context = {
        'classroom': classroom,
        'assignments': assignments,
        'materials': materials,       # Sending materials to HTML
        'announcements': announcements, # Sending announcements to HTML
        'is_teacher': request.user == classroom.teacher,
    }
    return render(request, 'classroom_detail.html', context)

# 6. Create Assignment (Teacher Only)
@login_required
def create_assignment(request, pk):
    classroom = get_object_or_404(Classroom, pk=pk)
    
    # Security check: only the owner teacher can add assignments
    if request.user != classroom.teacher:
        return redirect('classroom_detail', pk=pk)

    # Inside def create_assignment(request, pk):
    
    if request.method == 'POST':
        title = request.POST.get('title')
        description = request.POST.get('description')
        due_date = request.POST.get('due_date')
        file = request.FILES.get('file')

        # ---------------------------------------------------------
        # 1. THIS IS THE MISSING PART: Add "assignment =" at the start
        # ---------------------------------------------------------
        assignment = Assignment.objects.create(
            classroom=classroom,
            title=title,
            description=description,
            due_date=due_date,
            file=file
        )

        # 2. Now this line will work because 'assignment' exists
        for student in classroom.students.all():
            Notification.objects.create(
                recipient=student,
                message=f"New Assignment: {title}",
                link=f"/assignment/{assignment.id}/detail/"
            )
            
        return redirect('classroom_detail', pk=pk)
        
    return render(request, 'create_assignment.html', {'classroom': classroom})

# 7. Submit Assignment (Student)
@login_required
def submit_assignment(request, assignment_id):
    assignment = get_object_or_404(Assignment, id=assignment_id)

    if request.method == 'POST':
        file = request.FILES.get('file')

        Submission.objects.create(
            assignment=assignment,
            student=request.user,
            file=file
        )
        Notification.objects.create(
            recipient=assignment.classroom.teacher,
            message=f"{request.user.username} submitted: {assignment.title}",
            link=f"/assignment/{assignment.id}/submissions/"
        )
        # NEW: Add the success message here
        messages.success(request, 'Great job! Your assignment has been submitted.')

        return redirect('classroom_detail', pk=assignment.classroom.id)

    return render(request, 'submit_assignment.html', {'assignment': assignment})
# 8. View Submissions (Teacher Only)
@login_required
def assignment_submissions(request, assignment_id):
    assignment = get_object_or_404(Assignment, id=assignment_id)
    
    # Security Check: Only the teacher of this class can view submissions
    if request.user != assignment.classroom.teacher:
        return redirect('home')
    
    # Get all submissions for this assignment
    submissions = assignment.submissions.all()
    
    return render(request, 'assignment_submissions.html', {
        'assignment': assignment,
        'submissions': submissions
    })


# 9. Mark Attendance (Teacher Only)
@login_required
def mark_attendance(request, pk):
    classroom = get_object_or_404(Classroom, pk=pk)
    
    if request.user != classroom.teacher:
        return redirect('home')
        
    students = classroom.students.all()
    
    # 1. Check if a date was passed in the URL (e.g., ?date=2025-01-03)
    initial_date = request.GET.get('date')
    if not initial_date:
        initial_date = datetime.date.today().strftime("%Y-%m-%d")
    
    # 2. If viewing page, try to fetch existing attendance for that date to pre-fill checkboxes
    existing_attendance = {}
    if request.method == 'GET' and initial_date:
        records = Attendance.objects.filter(classroom=classroom, date=initial_date)
        # Create a dictionary of {student_id: True/False}
        for record in records:
            existing_attendance[record.student.id] = record.is_present

    if request.method == 'POST':
        date = request.POST.get('date')
        present_student_ids = request.POST.getlist('present')
        
        # If updating, we should wipe old records for this day first to handle un-checking
        # Or just update_or_create carefully. 
        # Simpler approach: Set everyone to absent first, then mark present ones.
        
        for student in students:
            is_present = str(student.id) in present_student_ids
            Attendance.objects.update_or_create(
                classroom=classroom,
                student=student,
                date=date,
                defaults={'is_present': is_present}
            )
        
        messages.success(request, f"Attendance updated for {date}")
        return redirect('timetable') # Redirect back to timetable is usually better flow here

    return render(request, 'mark_attendance.html', {
        'classroom': classroom,
        'students': students,
        'selected_date': initial_date, # Pass this to the template
        'existing_attendance': existing_attendance
    })

# 10. View Attendance (Student Only)
@login_required
def view_attendance(request, pk):
    classroom = get_object_or_404(Classroom, pk=pk)
    
    # Get all records for this student
    records = Attendance.objects.filter(classroom=classroom, student=request.user).order_by('-date')
    
    # Calculate stats
    total_days = records.count()
    present_days = records.filter(is_present=True).count()
    
    if total_days > 0:
        percentage = round((present_days / total_days) * 100, 1)
    else:
        percentage = 0
        
    return render(request, 'view_attendance.html', {
        'classroom': classroom,
        'records': records,
        'percentage': percentage,
        'present_days': present_days,
        'total_days': total_days
    })

# Import Comment at the top first!
# from .models import User, ... , Comment 

# 11. Assignment Detail & Comments (For doubts)
@login_required
def assignment_detail(request, pk):
    assignment = get_object_or_404(Assignment, pk=pk)
    comments = assignment.comments.all().order_by('created_at')
    
    # Check if student has submitted (for the button status)
    is_submitted = False
    if not request.user.is_teacher:
        is_submitted = Submission.objects.filter(
            assignment=assignment, 
            student=request.user
        ).exists()

    # Handle posting a new comment
    if request.method == 'POST':
        text = request.POST.get('text')
        if text:
            Comment.objects.create(
                assignment=assignment,
                author=request.user,
                text=text
            )
            return redirect('assignment_detail', pk=pk)

    return render(request, 'assignment_detail.html', {
        'assignment': assignment,
        'comments': comments,
        'is_teacher': request.user.is_teacher,
        'is_submitted': is_submitted
    })
# 12. Profile Page
@login_required
def profile(request):
    if request.method == 'POST':
        form = ProfileUpdateForm(request.POST, request.FILES, instance=request.user)
        if form.is_valid():
            form.save()
            return redirect('profile')
    else:
        form = ProfileUpdateForm(instance=request.user)

    return render(request, 'profile.html', {'form': form})

# 13. Delete Assignment
@login_required
def delete_assignment(request, pk):
    assignment = get_object_or_404(Assignment, pk=pk)
    classroom_id = assignment.classroom.id
    
    # Security: Only the teacher can delete
    if request.user == assignment.classroom.teacher:
        assignment.delete()
        messages.success(request, 'Assignment deleted successfully.')
    else:
        messages.error(request, 'You do not have permission to do that.')
        
    return redirect('classroom_detail', pk=classroom_id)
# 14. Create Course Material
@login_required
def create_material(request, pk):
    classroom = get_object_or_404(Classroom, pk=pk)
    if request.user != classroom.teacher:
        return redirect('classroom_detail', pk=pk)
        
    if request.method == 'POST':
        title = request.POST.get('title')
        file = request.FILES.get('file')
        CourseMaterial.objects.create(classroom=classroom, title=title, file=file)
        messages.success(request, 'Material uploaded successfully.')
        return redirect('classroom_detail', pk=pk)
        
    return render(request, 'create_material.html', {'classroom': classroom})

# 15. Create Announcement
@login_required
def create_announcement(request, pk):
    classroom = get_object_or_404(Classroom, pk=pk)
    if request.user != classroom.teacher:
        return redirect('classroom_detail', pk=pk)
        
    if request.method == 'POST':
        content = request.POST.get('content')
        Announcement.objects.create(classroom=classroom, author=request.user, content=content)
        messages.success(request, 'Announcement posted.')
        return redirect('classroom_detail', pk=pk)
        
    return render(request, 'create_announcement.html', {'classroom': classroom})
# 16. Archive Class (Student Only now)
@login_required
def archive_classroom(request, pk):
    classroom = get_object_or_404(Classroom, pk=pk)
    
    # Only students can archive
    if not request.user.is_teacher:
        if request.user in classroom.archived_by.all():
            classroom.archived_by.remove(request.user) # Un-archive
            messages.success(request, f"Restored {classroom.subject}.")
        else:
            classroom.archived_by.add(request.user) # Archive
            messages.success(request, f"Archived {classroom.subject}.")
            
    return redirect('home')

# 17. Unenroll Class (Student Only)
@login_required
def unenroll_classroom(request, pk):
    classroom = get_object_or_404(Classroom, pk=pk)
    if not request.user.is_teacher:
        classroom.students.remove(request.user)
        messages.success(request, f"You have left {classroom.name}.")
    return redirect('home')
# 18. Grade Submission (Teacher Only)
@login_required
def grade_submission(request, submission_id):
    submission = get_object_or_404(Submission, id=submission_id)
    
    # Security: Ensure only the teacher can grade
    if request.user != submission.assignment.classroom.teacher:
        return redirect('home')

    if request.method == 'POST':
        grade = request.POST.get('grade')
        submission.grade = grade
        submission.save()
        Notification.objects.create(
            recipient=submission.student,
            message=f"Grade Posted: {submission.grade}/100 for {submission.assignment.title}",
            link=f"/assignment/{submission.assignment.id}/detail/"
        )
        messages.success(request, f"Graded {submission.student.username}: {grade}/100")
    
    return redirect('assignment_submissions', assignment_id=submission.assignment.id)
# 19. Global Announcements (Feed of all classes)
@login_required
def all_announcements(request):
    # Get all announcements from classes the user is enrolled in
    announcements = Announcement.objects.filter(
        classroom__students=request.user
    ).order_by('-created_at')
    
    return render(request, 'all_announcements.html', {'announcements': announcements})

# 20. Overall Attendance Dashboard
@login_required
def overall_attendance(request):
    classes = request.user.enrolled_classes.all()
    attendance_data = []
    
    total_present = 0
    total_sessions = 0
    
    for classroom in classes:
        # Get stats for this specific class
        records = Attendance.objects.filter(classroom=classroom, student=request.user)
        total = records.count()
        present = records.filter(is_present=True).count()
        percentage = round((present / total * 100), 1) if total > 0 else 0
        
        attendance_data.append({
            'classroom': classroom,
            'percentage': percentage,
            'present': present,
            'total': total
        })
        
        total_present += present
        total_sessions += total

    overall_percent = round((total_present / total_sessions * 100), 1) if total_sessions > 0 else 0

    return render(request, 'overall_attendance.html', {
        'attendance_data': attendance_data,
        'overall_percent': overall_percent
    })
# 21. User Self-Delete
@login_required
def delete_account(request):
    if request.method == 'POST':
        user = request.user
        logout(request) # Log them out first
        user.delete()   # Delete from database
        messages.success(request, "Your account has been deleted permanently.")
        return redirect('login')
    return render(request, 'confirm_delete.html')

# 22. HOD Dashboard (Updated)
@login_required
def hod_dashboard(request):
    # SECURITY CHECK: Only allow the specific HOD email
    if request.user.email != 'hod@gmail.com':
        return redirect('home')

    users = User.objects.all().order_by('-date_joined')
    
    # OLD CODE (The Bug):
    # pending_slots = TimeTableSlot.objects.filter(is_approved=False)

    # NEW CORRECT CODE:
    # Only show slots that are NOT approved AND NOT rejected
    pending_slots = TimeTableSlot.objects.filter(is_approved=False, is_rejected=False)

    return render(request, 'hod_dashboard.html', {
        'users': users,
        'pending_slots': pending_slots
    })
# 23. HOD Delete User
@login_required
def hod_delete_user(request, user_id):
    if request.user.email != 'hod@gmail.com':
        return redirect('home')
        
    user_to_delete = get_object_or_404(User, id=user_id)
    if user_to_delete.email == 'hod@gmail.com':
        messages.error(request, "You cannot delete the HOD account!")
    else:
        user_to_delete.delete()
        messages.success(request, f"User {user_to_delete.username} removed.")
        
    return redirect('hod_dashboard')

# 24. Edit Classroom (Teacher Only)
@login_required
def edit_classroom(request, pk):
    classroom = get_object_or_404(Classroom, pk=pk)
    
    # Security: Only the teacher can edit
    if request.user != classroom.teacher:
        messages.error(request, "You do not have permission to edit this class.")
        return redirect('classroom_detail', pk=pk)

    if request.method == 'POST':
        classroom.name = request.POST.get('name')
        classroom.section = request.POST.get('section')
        classroom.subject = request.POST.get('subject')
        classroom.save()
        messages.success(request, "Classroom updated successfully!")
        return redirect('classroom_detail', pk=pk)
    
    return render(request, 'edit_classroom.html', {'classroom': classroom})

# 25. Helper Function: Generates the Grid
def generate_timetable_grid(user):
    # 1. Define the rows (8 AM to 6 PM)
    times = [time(hour=h) for h in range(8, 18)] # 8, 9, ... 17 (5 PM)
    days = [0, 1, 2, 3, 4, 5] # Mon-Sat
    
    # 2. Get relevant slots
    if user.is_teacher:
        # Teachers see slots for classes they TEACH
        slots = TimeTableSlot.objects.filter(classroom__teacher=user)
    else:
        # Students see slots for classes they are ENROLLED in
        # AND only approved slots
        slots = TimeTableSlot.objects.filter(
            classroom__students=user,
            is_approved=True
        )

    # 3. Build the Grid Dictionary
    # Format: grid[(day_index, time_obj)] = [list of classes]
    grid_data = {}
    for slot in slots:
        key = (slot.day, slot.start_time)
        if key not in grid_data:
            grid_data[key] = []
        grid_data[key].append(slot)

    return times, days, grid_data

@login_required
def timetable_view(request):
    times = get_time_slots()
    
    # 1. Calculate dates for the current week (Mon-Sat)
    today = timezone.now().date()
    start_of_week = today - timedelta(days=today.weekday()) 
    
    week_days = []
    day_names = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday']
    
    for i in range(6):
        current_date = start_of_week + timedelta(days=i)
        week_days.append({
            'index': i,
            'name': day_names[i],
            'date': current_date,
            'date_str': current_date.strftime('%Y-%m-%d') # <--- NEW: Pre-formatted string
        })

    # 2. Get the raw slots
    if request.user.is_teacher:
        slots = TimeTableSlot.objects.filter(classroom__teacher=request.user)
    else:
        slots = TimeTableSlot.objects.filter(classroom__students=request.user, is_approved=True)

    # 3. Check for existing attendance (TEACHER ONLY)
    attendance_map = set()
    if request.user.is_teacher:
        week_end = start_of_week + timedelta(days=6)
        existing_records = Attendance.objects.filter(
            classroom__teacher=request.user,
            date__range=[start_of_week, week_end]
        ).values_list('classroom__id', 'date')
        
        # Create keys like "1_2026-01-05"
        for class_id, att_date in existing_records:
            attendance_map.add(f"{class_id}_{str(att_date)}")

    return render(request, 'timetable.html', {
        'times': times,
        'week_days': week_days,
        'all_slots': slots,
        'attendance_map': attendance_map,
        'is_teacher': request.user.is_teacher
    })

# 27. Add Slot (Teacher clicks a cell)
@login_required
def add_timetable_slot(request, classroom_id, day_id, hour):
    classroom = get_object_or_404(Classroom, pk=classroom_id)
    
    if request.user != classroom.teacher:
        messages.error(request, "Permission denied.")
        return redirect('home')

    # Convert hour (int) to Time object
    slot_time = time(hour=hour)

    # Create or Toggle Slot
    # If it exists, delete it (Toggle OFF). If not, create it (Toggle ON).
    existing_slot = TimeTableSlot.objects.filter(
        classroom=classroom, day=day_id, start_time=slot_time
    ).first()

    if existing_slot:
        existing_slot.delete()
        messages.warning(request, f"Slot removed: {classroom.subject} on {existing_slot.get_day_display()} at {hour}:00")
    else:
        # HOD auto-approves their own slots, others need approval
        approved = (request.user.email == 'hod@gmail.com')
        TimeTableSlot.objects.create(
            classroom=classroom,
            day=day_id,
            start_time=slot_time,
            is_approved=approved
        )
        msg = "Slot added!" if approved else "Slot requested! Waiting for HOD approval."
        messages.success(request, msg)

    # Return to where they came from (Classroom specific or Global)
    return redirect('classroom_timetable', pk=classroom.id)

# 28. Classroom Specific Timetable (Updated with Conflict Detection)
@login_required
def classroom_timetable(request, pk):
    classroom = get_object_or_404(Classroom, pk=pk)
    
    times = get_time_slots() # <--- UPDATED
    days = [0, 1, 2, 3, 4, 5]
    
    # ... keep the rest of your existing logic below ...
    
    # 1. Get slots for THIS class (Edit/Delete allowed)
    my_slots = TimeTableSlot.objects.filter(classroom=classroom)
    
    # 2. Get slots for OTHER classes (Read-only/Blocked)
    conflict_slots = []
    if classroom.section:
        conflict_slots = TimeTableSlot.objects.filter(
            classroom__section=classroom.section
        ).exclude(classroom=classroom).exclude(is_rejected=True) 
        # ^ NEW: Rejected slots don't block others!

    # 3. Organize Data for Template
    # We use a dictionary where key = (day, time)
    grid_data = {}
    
    # Fill conflicts first (Gray blocks)
    for slot in conflict_slots:
        key = (slot.day, slot.start_time)
        grid_data[key] = {
            'type': 'conflict',
            'subject': slot.classroom.subject,
            'is_approved': slot.is_approved
        }

    # Overwrite with my slots (Green/Yellow blocks)
    # Overwrite with my slots
    for slot in my_slots:
        key = (slot.day, slot.start_time)
        grid_data[key] = {
            'type': 'self',
            'subject': 'My Class',
            'is_approved': slot.is_approved,
            'is_rejected': slot.is_rejected,      # <--- Ensure this is here
            'reason': slot.rejection_reason       # <--- Ensure this is here
        }

    return render(request, 'classroom_timetable.html', {
        'classroom': classroom,
        'times': times,
        'days': days,
        'grid_data': grid_data
    })
# 29. HOD Approve Slot
@login_required
def approve_slot(request, slot_id):
    if request.user.email != 'hod@gmail.com':
        return redirect('home')
        
    slot = get_object_or_404(TimeTableSlot, id=slot_id)
    slot.is_approved = True
    slot.save()
    messages.success(request, "Timetable slot approved.")
    return redirect('hod_dashboard')

# 30. HOD Reject Slot
@login_required
def reject_slot(request, slot_id):
    if request.user.email != 'hod@gmail.com':
        return redirect('home')
        
    if request.method == 'POST':
        slot = get_object_or_404(TimeTableSlot, id=slot_id)
        reason = request.POST.get('reason')
        
        # Update the slot
        slot.is_rejected = True
        slot.is_approved = False
        slot.rejection_reason = reason
        slot.save()
        
        messages.warning(request, "Slot rejected. Teacher has been notified.")
        
    return redirect('hod_dashboard')

@login_required
def view_id_card(request):
    return render(request, 'id_card.html')
# 31. Edit Profile View
@login_required
def edit_profile(request):
    user = request.user
    
    if request.method == 'POST':
        # --- DEBUGGING: PRINT DATA TO TERMINAL ---
        print("------------------------------------------")
        print("DEBUG: Form Submitted!")
        print(f"DEBUG: First Name received: '{request.POST.get('first_name')}'")
        print(f"DEBUG: Last Name received:  '{request.POST.get('last_name')}'")
        print("------------------------------------------")
        # ----------------------------------------

        # 1. Get data
        f_name = request.POST.get('first_name')
        l_name = request.POST.get('last_name')
        email = request.POST.get('email')

        # 2. Save only if data exists (Prevents overwriting with blanks)
        if f_name is not None:
            user.first_name = f_name
        
        if l_name is not None:
            user.last_name = l_name
            
        if email:
            user.email = email
            
        # 3. Handle Photo
        if request.FILES.get('profile_pic'):
            user.profile_pic = request.FILES['profile_pic']
            
        if request.POST.get('delete_photo') == 'yes':
            user.profile_pic = None
            
        user.save()
        messages.success(request, "Profile updated successfully!")
        return redirect('profile')
        
    return render(request, 'edit_profile.html', {'user': user})

@login_required
def mark_notification_read(request, pk):
    notification = get_object_or_404(Notification, pk=pk)
    
    # Security: Ensure user owns this notification
    if request.user == notification.recipient:
        notification.is_read = True
        notification.save()
        
        # FIX: If link is '#' or empty, go to the new Notifications Page (or Home)
        if notification.link and notification.link != '#':
            return redirect(notification.link)
        
        # If it was a broadcast message (link="#"), send them to view all notifications
        return redirect('all_notifications')
    
    return redirect('home')


@login_required
def todo_list(request):
    # Only for students
    if request.user.is_teacher:
        return redirect('home')
        
    now = timezone.now()
    today = now.date()
    
    # 1. Fetch all assignments from enrolled classes
    # 2. Exclude ones the student has already submitted
    pending_assignments = Assignment.objects.filter(
        classroom__students=request.user
    ).exclude(
        submissions__student=request.user
    ).order_by('due_date')

    # 3. Bucket them
    overdue = []
    due_today = []
    due_week = []
    due_month = []
    upcoming = []

    for a in pending_assignments:
        a_date = a.due_date.date()
        
        if a.due_date < now:
            overdue.append(a)
        elif a_date == today:
            due_today.append(a)
        elif today < a_date <= today + timedelta(days=7):
            due_week.append(a)
        elif a_date.month == today.month and a_date.year == today.year:
            due_month.append(a)
        else:
            upcoming.append(a)

    return render(request, 'todo.html', {
        'overdue': overdue,
        'due_today': due_today,
        'due_week': due_week,
        'due_month': due_month,
        'upcoming': upcoming,
        'total_pending': pending_assignments.count()
    })

# ... (keep existing imports) ...

# 32. HOD Send Notification (Bulk or Single)
@login_required
def hod_send_notification(request, user_id=None):
    # Security: HOD Only
    if request.user.email != 'hod@gmail.com':
        return redirect('home')

    target_user = None
    if user_id:
        target_user = get_object_or_404(User, id=user_id)

    if request.method == 'POST':
        message = request.POST.get('message')
        
        if target_user:
            # 1. Direct Message to Specific User
            Notification.objects.create(
                recipient=target_user,
                message=f"HOD Message: {message}",
                link="/notifications" 
            )
            messages.success(request, f"Message sent to {target_user.username}")
        else:
            # 2. Bulk Broadcast
            audience = request.POST.get('audience')
            recipients = []
            
            if audience == 'students':
                recipients = User.objects.filter(is_student=True)
                group_name = "All Students"
            elif audience == 'teachers':
                recipients = User.objects.filter(is_teacher=True)
                group_name = "All Teachers"
            elif audience == 'all':
                recipients = User.objects.all().exclude(email='hod@gmail.com')
                group_name = "Everyone"

            # Create notification for each user in the group
            # (In production, use bulk_create for efficiency, but loop is fine here)
            for user in recipients:
                Notification.objects.create(
                    recipient=user,
                    message=f"HOD Announcement: {message}",
                    link="#"
                )
            messages.success(request, f"Broadcast sent to {len(recipients)} users ({group_name}).")
        
        return redirect('hod_dashboard')

    return render(request, 'hod_send_notification.html', {'target_user': target_user})


# 33. HOD View User Statistics
@login_required
def hod_user_stats(request, user_id):
    if request.user.email != 'hod@gmail.com':
        return redirect('home')
    
    target_user = get_object_or_404(User, id=user_id)
    stats = {}

    if target_user.is_teacher:
        # --- TEACHER RECORDS ---
        classes = target_user.teaching_classes.all()
        stats['active_classes'] = classes.count()
        
        # 1. Calculate Total Sessions Conducted 
        # (Counts unique dates where attendance was marked for their classes)
        sessions_conducted = Attendance.objects.filter(
            classroom__teacher=target_user
        ).values('classroom', 'date').distinct().count()
        stats['sessions_conducted'] = sessions_conducted
        
        # 2. Total Students Enrolled in their classes
        total_students = 0
        for c in classes:
            total_students += c.students.count()
        stats['total_students_taught'] = total_students
        
        # 3. Weekly Workload (TimeTable Slots)
        stats['weekly_slots'] = TimeTableSlot.objects.filter(
            classroom__teacher=target_user, 
            is_approved=True
        ).count()
        
    else:
        # --- STUDENT RECORDS ---
        enrolled = target_user.enrolled_classes.all()
        stats['enrolled_count'] = enrolled.count()
        
        # 1. Detailed Attendance Breakdown
        attendance_list = []
        overall_present = 0
        overall_total = 0
        
        for c in enrolled:
            recs = Attendance.objects.filter(classroom=c, student=target_user)
            total = recs.count()
            present = recs.filter(is_present=True).count()
            perc = round((present/total)*100, 1) if total > 0 else 0
            
            attendance_list.append({
                'classroom': c.name,
                'subject': c.subject,
                'present': present,
                'total': total,
                'percentage': perc
            })
            overall_present += present
            overall_total += total
            
        stats['attendance_list'] = attendance_list
        
        # 2. Overall Aggregate
        stats['overall_percentage'] = round((overall_present/overall_total)*100, 1) if overall_total > 0 else 0
        stats['total_sessions_attended'] = overall_present

    return render(request, 'hod_user_stats.html', {
        'target_user': target_user, 
        'stats': stats
    })

# ... existing imports ...

@login_required
def all_notifications(request):
    # Fetch ALL notifications (Read and Unread) for this user
    all_notes = Notification.objects.filter(recipient=request.user).order_by('-created_at')
    
    # Mark them all as read when visiting this page? (Optional, but usually good UX)
    # Notification.objects.filter(recipient=request.user, is_read=False).update(is_read=True)
    
    return render(request, 'all_notifications.html', {'all_notes': all_notes})