from django.urls import path, include
from django.views.generic import TemplateView
from . views import *

urlpatterns = [
    path('', TemplateView.as_view(template_name='index.html')),
    path('user_register/', user_register, name='user_register'),
    path('user_login/', user_login, name='user_login'),
    path('admin_login/', admin_login, name='admin_login'),
    path('logout_user/', logout_user, name='logout_user'),
    path('add_department/', add_department, name='add_department'),
    path('add_academic_year/', add_academic_year, name='add_academic_year'),
    path('add_faculty/', add_faculty, name='add_faculty'),
    path('admin_dashboard/', admin_dashboard, name='admin_dashboard'),
    path('view_deparments/', view_deparments, name='view_deparments'),
    path('view_faculty/', view_faculty, name='view_faculty'),
    path('generate_timetable/', generate_timetable, name='generate_timetable'),
    path('delete_department/<int:id>/', delete_department, name='delete_department'),
    path('delete_faculty/<int:id>/', delete_faculty, name='delete_faculty'),
    path('user_dashboard/', user_dashboard, name='user_dashboard'),
    path('view_timetable/', view_timetable, name='view_timetable'),
    # path('chat/', chat_api, name='chat_api'),
    path('add_exam/', add_exam, name='add_exam'),
    path('view_exams/', view_exams, name='view_exams'),
    path('exams/delete/<int:exam_id>/', delete_exam, name='delete_exam'),
    path('chatdashboard/', chatdashboard, name='chatdashboard'),
    path('crear_search/', clear_search, name='crear_search')
]
