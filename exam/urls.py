from django.urls import path
from exam import views

app_name = 'exam'
urlpatterns = [
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('register/', views.register, name='register'),
    path('change-password/', views.change_password, name='change_password'),
    path('', views.student_index, name='student_index'),
    path('my_exams/', views.student_my_exams, name='student_my_exams'),
    path('take_exam/<int:exam_id>', views.student_take_exam, name='student_take_exam'),
    path('take_exam/<int:exam_id>/submit', views.student_submit_exam, name='student_submit_exam'),
    path('take_exam/<int:exam_id>/<int:question_id>', views.student_take_exam_q, name='student_take_exam_q'),  # api
    path('review_exam/<int:exam_id>', views.student_review_exam, name='student_review_exam'),
    path('review_exam/<int:exam_id>/<int:question_id>', views.student_review_exam_q, name='student_review_exam_q'),
    path('teacher/', views.teacher_index, name='teacher_index'),
    path('teacher/students', views.teacher_students, name='teacher_students'),
    path('teacher/students/register', views.teacher_students_register, name='teacher_students_register'),
    path('teacher/exam/add', views.teacher_add_exam, name='teacher_add_exam'),
    path('teacher/exam/<int:exam_id>', views.teacher_exam, name='teacher_exam'),
    path('teacher/exam/edit/<int:exam_id>', views.teacher_edit_exam, name='teacher_edit_exam'),
    path('teacher/exam/delete/<int:exam_id>', views.teacher_delete_exam, name='teacher_delete_exam'),
    path('teacher/exam/takers/<int:exam_id>', views.teacher_exam_takers, name='teacher_exam_takers'),
    path('teacher/exam/takers/change/<int:exam_id>', views.teacher_change_exam_takers, name='teacher_change_exam_takers'),
    path('teacher/exam/takers/change-batch/<int:exam_id>', views.teacher_change_exam_takers_batch, name='teacher_change_exam_takers_batch'),
    path('teacher/exam/questions/<int:exam_id>', views.teacher_exam_questions, name='teacher_exam_questions'),
    path('teacher/exam/questions/add-essay/<int:exam_id>', views.teacher_exam_add_essay_q, name='teacher_exam_add_essay_q'),
    path('teacher/exam/questions/edit-essay/<int:exam_id>/<int:question_id>', views.teacher_exam_edit_essay_q, name='teacher_exam_edit_essay_q'),
    path('teacher/exam/questions/add-mc/<int:exam_id>', views.teacher_exam_add_mc_q, name='teacher_exam_add_mc_q'),
    path('teacher/exam/questions/edit-mc/<int:exam_id>/<int:question_id>', views.teacher_exam_edit_mc_q, name='teacher_exam_edit_mc_q'),
    path('teacher/exam/answer-sheets/<int:exam_id>', views.teacher_exam_answer_sheets, name='teacher_exam_answer_sheets'),
    path('teacher/exam/answers/<int:exam_id>/<int:exam_day_id>', views.teacher_exam_answers, name='teacher_exam_answers'),
    path('teacher/exam/answers/<int:exam_id>/<int:exam_day_id>/<int:question_id>', views.teacher_exam_answers_q, name='teacher_exam_answers_q'),
    path('teacher/exam/essay-sheets/<int:exam_id>', views.teacher_exam_essay_sheets, name='teacher_exam_essay_sheets'),
    path('teacher/exam/assess-essay/<int:exam_id>/<int:question_id>', views.teacher_exam_assess_essay, name='teacher_exam_assess_essay'),
    path('teacher/exam/assess-essay/<int:exam_id>/<int:question_id>/<int:student_id>', views.teacher_exam_assess_essay_q, name='teacher_exam_assess_essay_q'),
]
