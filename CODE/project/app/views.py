from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import HttpResponse
from .models import *
import random
from django.db.models import Q
from collections import defaultdict
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
import json
from django.utils import timezone
from datetime import datetime
from django.core.paginator import Paginator
import google.generativeai as genai



# Create your views here.

def user_register(request):
    get_departments = department_model.objects.all()
    if request.method == 'POST':
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        username = request.POST.get('username')
        email = request.POST.get('email')
        password = request.POST.get('password')
        department = request.POST.get('department')

        user = User.objects.create_user(
            first_name=first_name,
            last_name=last_name,
            username=username,
            email=email,
            password=password,
        )

        custome_student.objects.create(
            user=user,
            department=department,
        )
        messages.success(request, 'user register successfully')
    return render(request, 'register.html', {'get_departments':get_departments})

def user_login(request):
    if request.method == "POST":
        email = request.POST.get('username')
        password = request.POST.get('password')

        user = authenticate(request, email=email, password=password)
        if user is not None:
            request.session['login'] = 'user'
            login(request, user)
            return redirect('user_dashboard')
        else:
            messages.error(request, "Invalid credentials.")
    return render(request, 'login.html')

def user_dashboard(request):
    return render(request, 'dashboard.html')

def admin_login(request):

    if request.method == "POST":
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)

        if user is not None and user.is_superuser:
            login(request, user)
            return redirect('admin_dashboard')
        else:
            messages.error(request, 'Invalid Credentials')
    return render(request, 'admin_login.html')

def logout_user(request):
    logout(request)
    request.session.flush()
    return redirect('/')

def add_department(request):

    if request.method == 'POST':
        department_name = request.POST['department_name']
        department_code = request.POST['department_code']
        head_of_department = request.POST['head_of_department']
        department_model.objects.create(
            department_name=department_name,
            department_code=department_code,
            head_of_the_department=head_of_department
        )
        
        messages.success(request, f'Department {department_name} added successfully!')
        return redirect('admin_dashboard')
    return render(request, 'add_departments.html')


def add_academic_year(request):
    if request.method == 'POST':
        year_start = request.POST['year_start']
        year_end = request.POST['year_end']
        semester = request.POST['semester']
        academic_years_model.objects.create(
            start_year=year_start,
            end_year=year_end,
            semester=semester
        )
        messages.success(request, f'Academic Year {year_start}-{year_end}, Semester {semester} added successfully!')
        return redirect('admin_dashboard')
    return render(request, 'add_academic_year.html')


def add_faculty(request):
    departments = department_model.objects.all()
    academic_years = academic_years_model.objects.values('start_year', 'end_year').distinct()
    if request.method == 'POST':
        faculty_name = request.POST['faculty_name']
        subject = request.POST['subject']
        department = request.POST['department']
        email = request.POST['email']
        phone = request.POST['phone']
        year = request.POST['year']
        sem = request.POST['sem']
        faculty_model.objects.create(
            faculty_name=faculty_name,
            subject=subject,
            department=department,
            email=email,
            phone_number=phone,
            ac_year=year,
            semester=sem
        )
        messages.success(request, f'Faculty {faculty_name} added successfully for {subject}!')
        return redirect('admin_dashboard')
    return render(request, 'add_faculty.html', {'departments':departments, 'academic_years':academic_years})

def admin_dashboard(request):
    students = User.objects.count()
    view_students = User.objects.all().order_by('-date_joined')[:5]
    print('no of students', students)
    return render(request, 'admin_dashboard.html', {'students':students, 'view_students':view_students})

def view_deparments(request):
    departments = department_model.objects.all()
    return render(request, 'view_departments.html', {'departments':departments})

def view_faculty(request):
    faculty = faculty_model.objects.all()
    return render(request, 'view_all_faculty.html', {'faculty_members':faculty})

def generate_timetable(request):
    if request.method == 'POST':
        academic_year = request.POST.get('academic_year')
        semester = request.POST.get('semester')
        department = request.POST.get('department')
        
        # Get available faculties for the selected criteria
        faculties = faculty_model.objects.filter(
            department=department,
            ac_year=academic_year,
            semester=semester
        )
        
        if not faculties.exists():
            messages.error(request, 'No faculties found for the selected criteria!')
            return redirect('generate_timetable')
        
        check_timetable = timetable_model.objects.filter(
            academic_year=academic_year,
            semester=semester,
            department=department
        )

        if check_timetable:
            messages.error(request, 'unable to generate timetable or timetable already generated')
            return redirect('generate_timetable')
        
        # Generate timetable automatically
        timetable_data = generate_automatic_timetable(faculties, academic_year, semester, department)
        
        context = {
            'academic_years': academic_years_model.objects.values('start_year', 'end_year').distinct(),
            'departments': department_model.objects.all(),
            'selected_year': academic_year,
            'selected_semester': semester,
            'selected_department': department,
            'timetable_data': timetable_data,
            'days': ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'],
            'periods': range(1, 7)
        }
        return render(request, 'generate_timetable.html', context)
    
    context = {
        'academic_years': academic_years_model.objects.values('start_year', 'end_year').distinct(),
        'departments': department_model.objects.all(),
    }
    return render(request, 'generate_timetable.html', context)

def generate_automatic_timetable(faculties, academic_year, semester, department):
    days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday']
    periods = 6
    
    # Delete existing timetable for this combination
    timetable_model.objects.filter(
        academic_year=academic_year,
        semester=semester,
        department=department
    ).delete()
    
    # Create subject distribution
    subject_faculties = defaultdict(list)
    for faculty in faculties:
        subject_faculties[faculty.subject].append(faculty)
    
    timetable_data = {}
    
    for day in days:
        day_timetable = {}
        used_faculties = set()
        used_subjects = set()
        
        for period in range(1, periods + 1):
            # Try to assign a subject that hasn't been used today
            available_subjects = [subj for subj in subject_faculties.keys() if subj not in used_subjects]
            
            if not available_subjects:
                # If all subjects used today, allow repetition but with different faculty
                available_subjects = list(subject_faculties.keys())
            
            # Select a random subject
            selected_subject = random.choice(available_subjects)
            
            # Get available faculties for this subject that haven't been used today
            available_faculties = [f for f in subject_faculties[selected_subject] if f.id not in used_faculties]
            
            if not available_faculties:
                # If no new faculties, use any faculty for this subject
                available_faculties = subject_faculties[selected_subject]
            
            # Select a random faculty
            selected_faculty = random.choice(available_faculties)
            
            # Store the assignment
            day_timetable[period] = {
                'name': selected_subject,
                'faculty': selected_faculty.faculty_name,
                'faculty_id': selected_faculty.id,
                'room': f"Room-{random.randint(1, 20)}"  # Auto-generate room
            }
            
            # Mark as used
            used_subjects.add(selected_subject)
            used_faculties.add(selected_faculty.id)
        
        # Save to database
        save_daily_timetable(day, day_timetable, academic_year, semester, department)
        
        # Add to response data
        timetable_data[day] = day_timetable
    
    return timetable_data

def save_daily_timetable(day, day_timetable, academic_year, semester, department):
    """Save daily timetable to database"""
    timetable_entry = timetable_model(
        academic_year=academic_year,
        semester=semester,
        department=department,
        day=day,
        period_1_id=day_timetable[1]['faculty_id'],
        period_2_id=day_timetable[2]['faculty_id'],
        period_3_id=day_timetable[3]['faculty_id'],
        period_4_id=day_timetable[4]['faculty_id'],
        period_5_id=day_timetable[5]['faculty_id'],
        period_6_id=day_timetable[6]['faculty_id'],
    )
    timetable_entry.save()

def view_generated_timetable(request):
    """View previously generated timetables"""
    if request.method == 'POST':
        academic_year = request.POST.get('academic_year')
        semester = request.POST.get('semester')
        department = request.POST.get('department')
        
        timetables = timetable_model.objects.filter(
            academic_year=academic_year,
            semester=semester,
            department=department
        ).order_by('day')
        
        if not timetables.exists():
            messages.error(request, 'No timetable found for the selected criteria!')
            return redirect('view_timetable')
        
        # Convert to display format
        timetable_data = {}
        days_order = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday']
        
        for timetable in timetables:
            day_data = {}
            periods = [
                (1, timetable.period_1),
                (2, timetable.period_2),
                (3, timetable.period_3),
                (4, timetable.period_4),
                (5, timetable.period_5),
                (6, timetable.period_6),
            ]
            
            for period_num, faculty in periods:
                if faculty:
                    day_data[period_num] = {
                        'name': faculty.subject,
                        'faculty': faculty.faculty_name,
                        'room': f"Room-{random.randint(1, 20)}"  # You might want to store room in model
                    }
                else:
                    day_data[period_num] = None
            
            timetable_data[timetable.day] = day_data
        
        # Reorder by days
        ordered_timetable_data = {day: timetable_data.get(day, {}) for day in days_order}
        
        context = {
            'academic_years': academic_years_model.objects.all(),
            'departments': department_model.objects.all(),
            'selected_year': academic_year,
            'selected_semester': semester,
            'selected_department': department,
            'timetable_data': ordered_timetable_data,
            'days': days_order,
            'periods': range(1, 7)
        }
        return render(request, 'view_timetable.html', context)
    
    context = {
        'academic_years': academic_years_model.objects.all(),
        'departments': department_model.objects.all(),
    }
    return render(request, 'view_timetable.html', context)

def delete_department(request, id):
    get_department = department_model.objects.get(id=id)
    get_department.delete()
    messages.success(request, 'Department removed successfully')
    return redirect('view_deparments')

def delete_faculty(request, id):
    get_faculty = faculty_model.objects.get(id=id)
    get_faculty.delete()
    messages.success(request, 'Faculty removed successfully')
    return redirect('view_faculty')

def view_timetable(request):
    if request.method == 'POST':
        academic_year = request.POST.get('academic_year')
        semester = request.POST.get('semester')
        department = request.POST.get('department')
        
        # Get timetable for the selected criteria
        timetables = timetable_model.objects.filter(
            academic_year=academic_year,
            semester=semester,
            department=department
        ).order_by('day')
        
        if not timetables.exists():
            messages.error(request, 'No timetable found for the selected criteria!')
            return redirect('view_timetable')
        
        # Convert to display format
        timetable_data = {}
        days_order = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday']
        
        for timetable in timetables:
            day_data = {}
            periods = [
                (1, timetable.period_1),
                (2, timetable.period_2),
                (3, timetable.period_3),
                (4, timetable.period_4),
                (5, timetable.period_5),
                (6, timetable.period_6),
            ]
            
            for period_num, faculty in periods:
                if faculty:
                    day_data[period_num] = {
                        'name': faculty.subject,
                        'faculty': faculty.faculty_name,
                        'room': f"Room-{random.randint(1, 20)}"  # You might want to store room in model
                    }
                else:
                    day_data[period_num] = None
            
            timetable_data[timetable.day] = day_data
        
        # Reorder by days
        ordered_timetable_data = {day: timetable_data.get(day, {}) for day in days_order}
        
        context = {
            'academic_years': academic_years_model.objects.values('start_year', 'end_year').distinct(),
            'departments': department_model.objects.all(),
            'selected_year': academic_year,
            'selected_semester': semester,
            'selected_department': department,
            'timetable_data': ordered_timetable_data,
            'days': days_order,
            'periods': range(1, 7)
        }
        return render(request, 'view_timetable.html', context)
    
    context = {
        'academic_years': academic_years_model.objects.values('start_year', 'end_year').distinct(),
        'departments': department_model.objects.all(),
    }
    return render(request, 'view_timetable.html', context)

import traceback

# @csrf_exempt
# @require_POST
# def chat_api(request):
#     """
#     API endpoint for chat
#     """
#     # 1. Generate fresh data
#     try:
#         print("PDF & CSV generated")
#     except Exception as e:
#         print(f"File gen error: {e}")
#         return JsonResponse({"error": "Failed to generate data."}, status=500)

#     # 2. Parse question
#     try:
#         data = json.loads(request.body)
#         question = data.get("question", "").strip()
#         if not question:
#             return JsonResponse({"error": "Empty question."}, status=400)
#     except json.JSONDecodeError:
#         return JsonResponse({"error": "Invalid JSON."}, status=400)

#     # 3. Get answer
#     answer = CHATBOT.ask(question)

#     return JsonResponse({
#         "question": question,
#         "answer": answer
#     })


def add_exam(request):
    # Get necessary data for dropdowns
    departments = department_model.objects.all()
    academic_years = academic_years_model.objects.values('start_year', 'end_year').distinct()
    
    if request.method == 'POST':
        try:
            # Get form data
            academic_year = request.POST.get('academic_year')
            exam_start_date = request.POST.get('exam_start_date')
            exam_end_date = request.POST.get('exam_end_date')
            exam_type = request.POST.get('exam_type')
            department = request.POST.get('department')
            semester = request.POST.get('semester')
            
            # Basic validation
            if not all([academic_year, exam_start_date, exam_end_date, exam_type, department, semester]):
                messages.error(request, 'All fields are required!')
                return render(request, 'add_exam.html', {
                    'departments': departments,
                    'academic_years': academic_years
                })
            
            # Convert string dates to date objects
            start_date = datetime.strptime(exam_start_date, '%Y-%m-%d').date()
            end_date = datetime.strptime(exam_end_date, '%Y-%m-%d').date()
            
            # Validate dates
            if end_date < start_date:
                messages.error(request, 'Exam end date cannot be before start date!')
                return render(request, 'add_exam.html', {
                    'departments': departments,
                    'academic_years': academic_years
                })
            
            if start_date < timezone.now().date():
                messages.error(request, 'Exam start date cannot be in the past!')
                return render(request, 'add_exam.html', {
                    'departments': departments,
                    'academic_years': academic_years
                })
            
            # Check for existing exams in the same period and department
            existing_exams = exam_model.objects.filter(
                department=department,
                semester=semester,
                academic_year=academic_year,
                exam_type=exam_type
            )
            
            if existing_exams.exists():
                messages.warning(request, f'{exam_type} exam for {department} - Semester {semester} already exists!')
                return render(request, 'add_exam.html', {
                    'departments': departments,
                    'academic_years': academic_years
                })
            
            # Check for date conflicts
            date_conflict = exam_model.objects.filter(
                department=department,
                semester=semester,
                academic_year=academic_year
            ).filter(
                exam_start_date__lte=end_date,
                exam_end_date__gte=start_date
            ).exclude(exam_type=exam_type)
            
            if date_conflict.exists():
                messages.error(request, 'Exam date conflicts with existing exams!')
                return render(request, 'add_exam.html', {
                    'departments': departments,
                    'academic_years': academic_years
                })
            
            # Create new exam
            new_exam = exam_model(
                academic_year=academic_year,
                exam_start_date=start_date,
                exam_end_date=end_date,
                exam_type=exam_type,
                department=department,
                semester=semester
            )
            
            new_exam.save()
            
            messages.success(request, f'{exam_type} exam scheduled successfully for {department} - Semester {semester}!')
            return redirect('add_exam')
            
        except ValueError as e:
            messages.error(request, 'Invalid date format!')
        except Exception as e:
            messages.error(request, f'An error occurred: {str(e)}')
    
    # GET request - show empty form
    context = {
        'departments': departments,
        'academic_years': academic_years
    }
    
    return render(request, 'add_exam.html', context)

def view_exams(request):
    # Get filter parameters
    department_filter = request.GET.get('department', '')
    semester_filter = request.GET.get('semester', '')
    exam_type_filter = request.GET.get('exam_type', '')
    academic_year_filter = request.GET.get('academic_year', '')
    
    # Start with all exams
    exams = exam_model.objects.all().order_by('-exam_start_date')
    
    # Apply filters
    if department_filter:
        exams = exams.filter(department=department_filter)
    
    if semester_filter:
        exams = exams.filter(semester=semester_filter)
    
    if exam_type_filter:
        exams = exams.filter(exam_type=exam_type_filter)
    
    if academic_year_filter:
        exams = exams.filter(academic_year=academic_year_filter)
    
    # Pagination
    paginator = Paginator(exams, 10)  # Show 10 exams per page
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    # Get filter options
    departments = department_model.objects.all()
    academic_years = academic_years_model.objects.values('start_year', 'end_year').distinct()
    
    context = {
        'exams': page_obj,
        'departments': departments,
        'academic_years': academic_years,
        'today': timezone.now().date(),
        'selected_department': department_filter,
        'selected_semester': semester_filter,
        'selected_exam_type': exam_type_filter,
        'selected_academic_year': academic_year_filter,
    }
    
    return render(request, 'view_exams.html', context)

def delete_exam(request, exam_id):
    exam = get_object_or_404(exam_model, id=exam_id)
    
    if request.method == 'POST':
        exam_type = exam.exam_type
        department = exam.department
        semester = exam.semester
        
        exam.delete()
        messages.success(request, f'{exam_type} exam for {department} - Semester {semester} deleted successfully!')
        return redirect('view_exams')
    
    # If not POST, show confirmation (handled by template onclick)
    return redirect('view_exams')

GEMINI_API_KEY = "AIzaSyCrdpeWmcy5VS4bBp69Ss3X-dFsbu1PXkY"  # Replace with your actual API key

@login_required
def chatdashboard(request):
    recent_chats = chat_history.objects.filter(user=request.user).order_by('-time_stamp')
    if request.method == 'POST':
        try:
            # Get the message from the request
            message = request.POST.get('message', '')
            chat_id = request.POST.get('chat_id', '')
            
            # Get user info
            user = request.user
            student_info = None
            try:
                student_info = custome_student.objects.get(user=user)
            except custome_student.DoesNotExist:
                pass
            
            # Process the message with Gemini AI
            response_text = process_with_gemini(message, user, student_info)
            
            # Save chat history
            chat_history.objects.create(
                user=user,
                prompt=message,
                response=response_text
            )
            
            # Return JSON response
            return JsonResponse({
                'response': response_text,
                'chat_id': chat_id,
                'status': 'success'
            })
            
        except Exception as e:
            print(f"Error in chatdashboard: {e}")
            return JsonResponse({
                'response': "I'm sorry, I encountered an error processing your request. Please try again.",
                'status': 'error'
            })
    
    # For GET requests, render the template as before
    return render(request, 'chatdashboard.html', {'recent_chats':recent_chats})

def process_with_gemini(message, user, student_info):
    """Process user message with Gemini AI using college database context"""
    try:
        # Configure Gemini
        genai.configure(api_key=GEMINI_API_KEY)
        
        # Get college data for context
        college_context = get_college_context(user, student_info)
        
        # Create prompt with context
        prompt = f"""
        You are an AI assistant for a college. Use the following college database information to answer student questions accurately and helpfully.

        COLLEGE CONTEXT:
        {college_context}

        USER QUESTION: {message}

        INSTRUCTIONS:
        1. Answer based on the college database information provided
        2. If information is not available in the database, say so politely
        3. Be helpful, friendly, and professional
        4. If the user asks about subjects, faculty, timetable, or exams, provide specific details from the database
        5. Format your response clearly with proper sections if needed
        6. If the user is asking about their personal schedule or information, use their student profile data

        Please provide a helpful response:
        """
        
        # Generate response using Gemini
        model = genai.GenerativeModel('gemini-2.5-flash')
        response = model.generate_content(prompt)
        
        return response.text
        
    except Exception as e:
        print(f"Gemini API error: {e}")
        return get_fallback_response(message, user, student_info)

def get_college_context(user, student_info):
    """Get relevant college data for AI context"""
    context_parts = []
    
    # Add user info if available
    if student_info:
        context_parts.append(f"STUDENT PROFILE:")
        context_parts.append(f"- Department: {student_info.department or 'Not specified'}")
        context_parts.append(f"- Semester: {student_info.semester or 'Not specified'}")
        context_parts.append(f"- Academic Year: {student_info.academic_years or 'Not specified'}")
        context_parts.append("")
    
    # Get all departments
    departments = department_model.objects.all()
    if departments:
        context_parts.append("AVAILABLE DEPARTMENTS:")
        for dept in departments:
            context_parts.append(f"- {dept.department_name} (Code: {dept.department_code}) - HOD: {dept.head_of_the_department}")
        context_parts.append("")
    
    # Get faculty information
    faculties = faculty_model.objects.all()
    if faculties:
        context_parts.append("FACULTY INFORMATION:")
        for faculty in faculties:
            context_parts.append(f"- {faculty.faculty_name}: {faculty.subject} ({faculty.department}), Email: {faculty.email}, Phone: {faculty.phone_number}")
        context_parts.append("")
    
    # Get timetable information
    timetables = timetable_model.objects.all()
    if timetables:
        context_parts.append("TIMETABLE INFORMATION:")
        for tt in timetables:
            context_parts.append(f"- {tt.department}, Sem {tt.semester}, {tt.day}: P1-{tt.period_1.faculty_name if tt.period_1 else 'N/A'}, P2-{tt.period_2.faculty_name if tt.period_2 else 'N/A'}, P3-{tt.period_3.faculty_name if tt.period_3 else 'N/A'}, P4-{tt.period_4.faculty_name if tt.period_4 else 'N/A'}, P5-{tt.period_5.faculty_name if tt.period_5 else 'N/A'}, P6-{tt.period_6.faculty_name if tt.period_6 else 'N/A'}")
        context_parts.append("")
    
    # Get exam information
    exams = exam_model.objects.all()
    if exams:
        context_parts.append("EXAM SCHEDULE:")
        for exam in exams:
            context_parts.append(f"- {exam.department}, Sem {exam.semester}: {exam.exam_type} from {exam.exam_start_date} to {exam.exam_end_date}")
        context_parts.append("")
    
    # Get academic years
    academic_years = academic_years_model.objects.all()
    if academic_years:
        context_parts.append("ACADEMIC YEARS:")
        for ay in academic_years:
            context_parts.append(f"- {ay.start_year}-{ay.end_year}, Semester: {ay.semester}")
    
    return "\n".join(context_parts)

def get_fallback_response(message, user, student_info):
    """Fallback response when Gemini API fails"""
    message_lower = message.lower()
    
    # Check for common college-related queries
    if any(word in message_lower for word in ['subject', 'course', 'curriculum']):
        return get_subjects_info(message_lower)
    elif any(word in message_lower for word in ['faculty', 'teacher', 'professor', 'staff']):
        return get_faculty_info(message_lower)
    elif any(word in message_lower for word in ['timetable', 'schedule', 'period', 'class']):
        return get_timetable_info(message_lower, student_info)
    elif any(word in message_lower for word in ['exam', 'test', 'assessment']):
        return get_exam_info(message_lower, student_info)
    elif any(word in message_lower for word in ['department', 'branch']):
        return get_department_info()
    else:
        return "I understand you're asking about college information. Currently, I'm having trouble accessing the detailed database. Please try again later or contact the college administration for specific queries."

def get_subjects_info(message):
    """Get subjects information from database"""
    try:
        faculties = faculty_model.objects.all()
        if not faculties:
            return "I don't have information about subjects in the database at the moment."
        
        subjects_by_dept = {}
        for faculty in faculties:
            if faculty.department not in subjects_by_dept:
                subjects_by_dept[faculty.department] = set()
            subjects_by_dept[faculty.department].add(faculty.subject)
        
        response = "Here are the subjects offered in different departments:\n\n"
        for dept, subjects in subjects_by_dept.items():
            response += f"**{dept} Department:**\n"
            for subject in sorted(subjects):
                response += f"• {subject}\n"
            response += "\n"
        
        return response
    except Exception as e:
        return "I'm unable to retrieve subject information at the moment."

def get_faculty_info(message):
    """Get faculty information from database"""
    try:
        faculties = faculty_model.objects.all()
        if not faculties:
            return "I don't have faculty information in the database at the moment."
        
        response = "**Faculty Information:**\n\n"
        for faculty in faculties:
            response += f"**{faculty.faculty_name}**\n"
            response += f"• Subject: {faculty.subject}\n"
            response += f"• Department: {faculty.department}\n"
            if faculty.email:
                response += f"• Email: {faculty.email}\n"
            if faculty.phone_number:
                response += f"• Phone: {faculty.phone_number}\n"
            response += "\n"
        
        return response
    except Exception as e:
        return "I'm unable to retrieve faculty information at the moment."

def get_timetable_info(message, student_info):
    """Get timetable information from database"""
    try:
        timetables = timetable_model.objects.all()
        if not timetables:
            return "I don't have timetable information in the database at the moment."
        
        response = "**Timetable Information:**\n\n"
        for tt in timetables:
            response += f"**{tt.department} - Semester {tt.semester} - {tt.day}**\n"
            periods = [
                (1, tt.period_1),
                (2, tt.period_2),
                (3, tt.period_3),
                (4, tt.period_4),
                (5, tt.period_5),
                (6, tt.period_6)
            ]
            for period_num, faculty in periods:
                if faculty:
                    response += f"• Period {period_num}: {faculty.faculty_name} - {faculty.subject}\n"
                else:
                    response += f"• Period {period_num}: Not scheduled\n"
            response += "\n"
        
        return response
    except Exception as e:
        return "I'm unable to retrieve timetable information at the moment."

def get_exam_info(message, student_info):
    """Get exam information from database"""
    try:
        exams = exam_model.objects.all()
        if not exams:
            return "I don't have exam schedule information in the database at the moment."
        
        response = "**Exam Schedule:**\n\n"
        for exam in exams:
            response += f"**{exam.department} - Semester {exam.semester}**\n"
            response += f"• Exam Type: {exam.exam_type}\n"
            response += f"• Dates: {exam.exam_start_date} to {exam.exam_end_date}\n"
            response += f"• Academic Year: {exam.academic_year}\n\n"
        
        return response
    except Exception as e:
        return "I'm unable to retrieve exam information at the moment."

def get_department_info():
    """Get department information from database"""
    try:
        departments = department_model.objects.all()
        if not departments:
            return "I don't have department information in the database at the moment."
        
        response = "**Available Departments:**\n\n"
        for dept in departments:
            response += f"**{dept.department_name}**\n"
            response += f"• Department Code: {dept.department_code}\n"
            response += f"• Head of Department: {dept.head_of_the_department}\n"
            response += f"• Faculty Count: {dept.faculty_count}\n\n"
        
        return response
    except Exception as e:
        return "I'm unable to retrieve department information at the moment."

def clear_search(request):
    get_data = chat_history.objects.filter(user=request.user)
    get_data.delete()
    return redirect('chatdashboard')





