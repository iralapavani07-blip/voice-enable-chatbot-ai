from django.db import models
from django.contrib.auth.models import User

# Create your models here.

class custome_student(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    department = models.CharField(max_length=50, null=True)
    semester = models.CharField(max_length=50, null=True)
    academic_years = models.CharField(max_length=50, null=True)

    class Meta:
        db_table = 'custome_student'

class department_model(models.Model):
    department_name = models.CharField(max_length=50, null=True)
    department_code = models.CharField(max_length=50, null=True)
    head_of_the_department = models.CharField(max_length=50, null=True)
    faculty_count = models.IntegerField(null=True)

    class Meta:
        db_table = 'department_model'


class academic_years_model(models.Model):
    start_year = models.CharField(max_length=20, null=True)
    end_year = models.CharField(max_length=20, null=True)
    semester = models.CharField(max_length=50, null=True)

    class Meta:
        db_table = 'academic_years_model'


class faculty_model(models.Model):
    faculty_name = models.CharField(max_length=50, null=True)
    subject = models.CharField(max_length=50, null=True)
    department = models.CharField(max_length=50, null=True)
    email = models.EmailField(null=True)
    phone_number = models.CharField(max_length=10, null=True)
    ac_year = models.CharField(max_length=10, null=True)
    semester = models.CharField(max_length=10, null=True)

    class Meta:
        db_table = 'faculty_model'


class timetable_model(models.Model):
    academic_year = models.CharField(max_length=20, null=True)
    semester = models.CharField(max_length=10, null=True)
    department = models.CharField(max_length=50, null=True)
    day = models.CharField(max_length=15, null=True)
    period_1 = models.ForeignKey(faculty_model, on_delete=models.SET_NULL, null=True, related_name='period_1')
    period_2 = models.ForeignKey(faculty_model, on_delete=models.SET_NULL, null=True, related_name='period_2')
    period_3 = models.ForeignKey(faculty_model, on_delete=models.SET_NULL, null=True, related_name='period_3')
    period_4 = models.ForeignKey(faculty_model, on_delete=models.SET_NULL, null=True, related_name='period_4')
    period_5 = models.ForeignKey(faculty_model, on_delete=models.SET_NULL, null=True, related_name='period_5')
    period_6 = models.ForeignKey(faculty_model, on_delete=models.SET_NULL, null=True, related_name='period_6')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'timetable_model'
        unique_together = ['academic_year', 'semester', 'department', 'day']

class exam_model(models.Model):
    academic_year = models.CharField(max_length=20, null=True)
    exam_start_date = models.DateField(null=True)
    exam_end_date = models.DateField(null=True)
    exam_type = models.CharField(max_length=50, null=True)
    department = models.CharField(max_length=50, null=True)
    semester = models.CharField(max_length=10, null=True)
    time_stamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'exam_model'

class chat_history(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, blank=True, null=True)
    prompt = models.TextField(null=True, blank=True)
    response = models.TextField(null=True, blank=True)
    time_stamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'chat_history'

    


