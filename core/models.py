from django.db import models
from django.contrib.auth.models import AbstractUser
import random
import string

# 1. Custom User Model (Student vs Faculty)
class User(AbstractUser):
    is_student = models.BooleanField(default=False)
    is_teacher = models.BooleanField(default=False)
    profile_pic = models.ImageField(upload_to='profile_pics/', blank=True, null=True)

    def __str__(self):
        return self.username

# 2. Classroom Model
class Classroom(models.Model):
    name = models.CharField(max_length=100)
    section = models.CharField(max_length=10, blank=True)
    subject = models.CharField(max_length=50)
    teacher = models.ForeignKey(User, on_delete=models.CASCADE, related_name='teaching_classes')
    class_code = models.CharField(max_length=10, unique=True, blank=True) 
    students = models.ManyToManyField(User, related_name='enrolled_classes', blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    # NEW: Tracks which students have archived this class
    archived_by = models.ManyToManyField(User, related_name='archived_classes', blank=True)

    def save(self, *args, **kwargs):
        if not self.class_code:
            self.class_code = ''.join(random.choices(string.ascii_lowercase + string.digits, k=6))
        super().save(*args, **kwargs)
        
    def get_gradient(self):
        # We have 5 gradients (grad-1 to grad-5)
        # We use modulo math to pick one based on the ID
        index = (self.id % 5) + 1
        return f"grad-{index}"

    def __str__(self):
        return f"{self.name} ({self.subject})"

# 3. Assignment Model
class Assignment(models.Model):
    classroom = models.ForeignKey(Classroom, on_delete=models.CASCADE, related_name='assignments')
    title = models.CharField(max_length=200)
    description = models.TextField()
    due_date = models.DateTimeField()
    file = models.FileField(upload_to='assignments/', blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title

# 4. Submission Model (Student submitting assignment)
class Submission(models.Model):
    assignment = models.ForeignKey(Assignment, on_delete=models.CASCADE, related_name='submissions')
    student = models.ForeignKey(User, on_delete=models.CASCADE)
    file = models.FileField(upload_to='submissions/')
    submitted_at = models.DateTimeField(auto_now_add=True)
    grade = models.IntegerField(null=True, blank=True)

# 5. Attendance Model
class Attendance(models.Model):
    classroom = models.ForeignKey(Classroom, on_delete=models.CASCADE)
    student = models.ForeignKey(User, on_delete=models.CASCADE)
    date = models.DateField()
    is_present = models.BooleanField(default=False)

    class Meta:
        unique_together = ['classroom', 'student', 'date'] # Prevent duplicate attendance for same day

# 6. Comment Model (For doubts/discussions)
class Comment(models.Model):
    assignment = models.ForeignKey(Assignment, on_delete=models.CASCADE, related_name='comments')
    author = models.ForeignKey(User, on_delete=models.CASCADE)
    text = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.author.username} - {self.assignment.title}"
# 7. Course Material (Notes, PDFs, etc.)
class CourseMaterial(models.Model):
    classroom = models.ForeignKey(Classroom, on_delete=models.CASCADE, related_name='materials')
    title = models.CharField(max_length=200)
    file = models.FileField(upload_to='materials/')
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title

# 8. Announcement (Text updates)
class Announcement(models.Model):
    classroom = models.ForeignKey(Classroom, on_delete=models.CASCADE, related_name='announcements')
    author = models.ForeignKey(User, on_delete=models.CASCADE)
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Announcement by {self.author.username}"
class TimeTableSlot(models.Model):
    DAYS_OF_WEEK = (
        (0, 'Monday'),
        (1, 'Tuesday'),
        (2, 'Wednesday'),
        (3, 'Thursday'),
        (4, 'Friday'),
        (5, 'Saturday'),
    )
    
    classroom = models.ForeignKey(Classroom, on_delete=models.CASCADE, related_name='slots')
    day = models.IntegerField(choices=DAYS_OF_WEEK)
    start_time = models.TimeField()
    is_approved = models.BooleanField(default=False)
    
    # NEW FIELDS
    is_rejected = models.BooleanField(default=False)
    rejection_reason = models.TextField(blank=True, null=True)

    class Meta:
        unique_together = ('classroom', 'day', 'start_time')

    def __str__(self):
        return f"{self.classroom.name} - {self.get_day_display()} @ {self.start_time}"
    
# ... existing models ...

# 9. Notification Model
class Notification(models.Model):
    recipient = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications')
    message = models.CharField(max_length=255)
    link = models.CharField(max_length=255, help_text="URL to redirect to")
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Notification for {self.recipient.username}: {self.message}"