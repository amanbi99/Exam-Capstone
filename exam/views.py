from django.db.models import Window
from django.db.models.functions import RowNumber
# from django.utils import timezone
import json
from django.contrib.auth import logout, authenticate, login
from django.contrib.auth.decorators import login_required
from django.forms import inlineformset_factory
# from django.db import IntegrityError
# from django.db.models import Count, Q
from django.http import HttpResponseRedirect, HttpResponse, JsonResponse
from django.shortcuts import render
from django.urls import reverse
from .forms import *
from .models import User, Exam, Student, Teacher
from .decorators import unauthenticated_user_required, allowed_users
import logging
from .utils import pagination_util, shuffle_util, student_active_exam_util, answer_review_color_util, \
    essay_question_util

logger = logging.getLogger('exam')
message = None


# Create your views here.
@unauthenticated_user_required
def login_view(request):
    if request.method == "POST":

        # Attempt to sign user in
        username = request.POST["username"]
        password = request.POST["password"]
        user = authenticate(request, username=username, password=password)

        # Check if authentication successful
        if user is not None:
            login(request, user)
            return HttpResponseRedirect(request.GET.get('next', reverse('exam:student_index')))
        else:
            return render(request, "login.html", {
                "message": "Invalid username and/or password.",
                'next': request.GET.get('next')
            })
    else:
        return render(request, "login.html", {
            'next': request.GET.get('next', '')
        })


def logout_view(request):
    logout(request)
    return HttpResponseRedirect(reverse("exam:student_index"))


@unauthenticated_user_required
def register(request):
    if request.method == "POST":
        form = StudentSelfRegistrationForm(request.POST)
        if form.is_valid():
            username = form.cleaned_data.get('username')
            form.save()
            user = User.objects.get(username=username)
            login(request, user)
            return HttpResponseRedirect(reverse("exam:student_index"))

        return render(request, "register.html", {
            'student_form': form,
            'message': form.errors
        })

    return render(request, "register.html", {
        'student_form': StudentSelfRegistrationForm()
    })


@login_required(login_url="exam:login")
@allowed_users(user_roles=['student'])
def student_index(request):
    active_exams = Student.objects.get(id=request.user.id).s_exams.order_by('-id').all()
    active_exams = [(exam, exam.exam_days.filter(student_id=request.user.id).first())
                    for exam in active_exams if student_active_exam_util(exam, request)]
    # active_exams = active_exams.filter(id__in=active_exams_id).annotate(
    #     questions_count=Count("questions", filter=Q(questions__eligible=True))).order_by('-id')
    page, page_range, num_pages = pagination_util(active_exams, page_number=request.GET.get('page', 1))
    return render(request, "student/index.html", {
        'page': page,
        'page_range': page_range,
        'num_page': num_pages,
    })


@login_required(login_url="exam:login")
@allowed_users(user_roles=['student'])
def student_my_exams(request):
    active_exams = Student.objects.get(id=request.user.id).s_exams.order_by('-id').all()
    active_exams = [(exam, exam.exam_days.filter(student_id=request.user.id).first())
                    for exam in active_exams
                    if (not student_active_exam_util(exam, request)) and exam.start_time <= timezone.now()]

    page, page_range, num_pages = pagination_util(active_exams, page_number=request.GET.get('page', 1))
    return render(request, "student/my_exams.html", {
        'page': page,
        'page_range': page_range,
        'num_page': num_pages,
    })


@login_required(login_url="exam:login")
@allowed_users(user_roles=['student'])
def student_take_exam(request, exam_id):
    student = Student.objects.get(id=request.user.id)
    if exam := Exam.objects.filter(id=exam_id, students=student).first():
        if student_active_exam_util(exam, request):
            if not (exam_day := exam.exam_days.filter(student_id=student.id).first()):
                if request.method == 'POST':
                    exam_day = exam.exam_days.create(student=student, session_id=request.session.session_key)
                else:
                    return HttpResponse('Invalid request', status=401)

            if request.method == 'POST':
                return render(request, "student/take_exam.html", {
                    'exam': exam,
                    'exam_day': exam_day,
                })
            # exam_init api
            random_question_list = shuffle_util([(q.id, exam_day.flagged_questions.contains(q))
                                                 for q in exam.questions.filter(eligible=True).order_by('id')],
                                                student.id)
            return JsonResponse({"q_list": random_question_list})

        return HttpResponseRedirect(reverse('exam:student_my_exams'))
    return HttpResponse('Exam not found', status=404)


@login_required(login_url="exam:login")
@allowed_users(user_roles=['student'])
def student_submit_exam(request, exam_id):
    student = Student.objects.get(id=request.user.id)
    if exam := Exam.objects.filter(id=exam_id, students=student).first():
        if student_active_exam_util(exam, request):
            if not (exam_day := exam.exam_days.filter(student_id=student.id).first()):
                return HttpResponse('Invalid request', status=401)
            if request.method == 'POST':
                exam_day.submitted = True
                exam_day.save()
                return HttpResponseRedirect(reverse('exam:student_my_exams'))
            return JsonResponse({
                'skipped_question': exam.number_of_questions - exam_day.number_of_answers
            })
        return HttpResponseRedirect(reverse('exam:student_my_exams'))
    return HttpResponse('Exam not found', status=404)


@login_required(login_url="exam:login")
@allowed_users(user_roles=['student'])
def student_take_exam_q(request, exam_id, question_id):
    student = Student.objects.get(id=request.user.id)
    if exam := Exam.objects.filter(id=exam_id, students=student).first():
        if student_active_exam_util(exam, request):
            if question_id == 0:
                return JsonResponse({
                    "exam_instruction": exam.instruction,

                })
            question = None
            if not ((exam_day := exam.exam_days.filter(student_id=student.id).first())
                    and (question := exam.questions.filter(id=question_id, eligible=True).first())):
                return HttpResponse('Invalid request', status=401)

            answer = exam_day.answers.filter(question=question).first()
            if request.method == 'POST':
                answer_data = json.loads(request.body).get('answer')
                if not answer_data:
                    return JsonResponse({"error": "Answer Required!"}, status=401)
                if question.type == 'multiple choice':
                    try:
                        answer_data = int(answer_data)
                    except ValueError:
                        return JsonResponse({"error": "Invalid option!"}, status=401)
                    if option := question.options.filter(id=answer_data).first():
                        if answer:
                            answer.option = option
                            answer.save()
                        else:
                            exam_day.answers.create(question=question, option=option)
                        return JsonResponse({"Success": "Answer Saved!"})
                    return JsonResponse({"error": "Invalid option!"}, status=401)

                else:
                    if not answer_data.strip():
                        return JsonResponse({"error": "Answer Required!"}, status=401)
                    if question.essay_answer_length:
                        if len(answer_data) > question.essay_answer_length:
                            return JsonResponse({"error": f"Answer exceeds {question.essay_answer_length} chars"},
                                                status=401)
                    if answer:
                        answer.essay_answer = answer_data
                        answer.save()
                    else:
                        exam_day.answers.create(question=question, essay_answer=answer_data)
                    return JsonResponse({"Success": "Answer Saved!"})

            if request.method == 'PATCH':
                if exam_day.flagged_questions.contains(question):
                    exam_day.flagged_questions.remove(question)
                else:
                    exam_day.flagged_questions.add(question)
                return JsonResponse({"flag": exam_day.flagged_questions.contains(question)})

            # get request
            if question.type == 'multiple choice':
                choice = answer.option.id if answer else None
                random_option_list = shuffle_util([(o.id, o.content, o.id == choice)
                                                   for o in question.options.order_by('id')], student.id)
                return JsonResponse({
                    "type": 'multiple choice',
                    "weight": question.weight,
                    "question_content": question.content,
                    "options": random_option_list,
                })
            else:
                essay_ans = answer.essay_answer if answer else ''
                essay_length = question.essay_answer_length if question.essay_answer_length else 0

                return JsonResponse({
                    "type": 'essay',
                    "weight": question.weight,
                    "question_content": question.content,
                    "essay_answer": essay_ans,
                    "essay_length": essay_length,
                })

        return JsonResponse({"redirect": reverse('exam:student_my_exams')})

    return HttpResponse('Active Exam not found', status=404)


@login_required(login_url="exam:login")
@allowed_users(user_roles=['student'])
def student_review_exam(request, exam_id):
    student = Student.objects.get(id=request.user.id)
    if exam := Exam.objects.filter(id=exam_id, students=student).first():
        if exam.can_review:
            exam_day = exam.exam_days.filter(student_id=student.id).first()

            if request.method == 'POST':
                return render(request, "student/review_exam.html", {
                    'exam': exam,
                    'exam_day': exam_day,
                })

            # exam_review_init api
            random_question_list = shuffle_util([(q.id, answer_review_color_util(exam_day, q))
                                                 for q in exam.questions.filter(eligible=True).order_by('id')],
                                                student.id)
            return JsonResponse({"q_list": random_question_list})

    return HttpResponse('Exam not found', status=404)


@login_required(login_url="exam:login")
@allowed_users(user_roles=['student'])
def student_review_exam_q(request, exam_id, question_id):
    student = Student.objects.get(id=request.user.id)
    if exam := Exam.objects.filter(id=exam_id, students=student).first():
        if exam.can_review:
            if question_id == 0:
                return JsonResponse({
                    "exam_instruction": exam.instruction,

                })

            if not (question := exam.questions.filter(id=question_id, eligible=True).first()):
                return HttpResponse('Invalid request', status=401)

            answer = None
            if exam_day := exam.exam_days.filter(student=student).first():
                answer = exam_day.answers.filter(question=question).first()

            # get request
            if question.type == 'multiple choice':
                choice = answer.option.id if answer else None
                random_option_list = shuffle_util([(o.id, o.content, o.id == choice, o.correct)
                                                   for o in question.options.order_by('id')], student.id)
                return JsonResponse({
                    "type": 'multiple choice',
                    "weight": question.weight,
                    "question_content": question.content,
                    "score": answer.score if answer else 'N/A',
                    "options": random_option_list,
                })
            else:

                return JsonResponse({
                    "type": 'essay',
                    "weight": question.weight,
                    "question_content": question.content,
                    "essay_answer": answer.essay_answer if answer else '',
                    "ideal_answer": question.ideal_essay_answer,
                    "score": (answer.score if answer.essay_score is not None else 'N/A') if answer else 'N/A',
                    'essay_remarks': answer.essay_remarks if answer else '',
                })

    return HttpResponse('Active Exam not found', status=404)


@login_required(login_url="exam:login")
@allowed_users(user_roles=['teacher'])
def teacher_index(request):
    exams = Teacher.objects.get(id=request.user.id).t_exams.order_by('-id').all()
    page, page_range, num_pages = pagination_util(exams, page_number=request.GET.get('page', 1))
    return render(request, "teacher/index.html", {
        'page': page,
        'page_range': page_range,
        'num_page': num_pages,
    })


@login_required(login_url="exam:login")
@allowed_users(user_roles=['teacher'])
def teacher_students(request):
    departments = Teacher.objects.get(id=request.user.id).departments.all()
    students = Student.objects.filter(batch__department__in=departments).order_by('-id').all()
    page, page_range, num_pages = pagination_util(students, page_number=request.GET.get('page', 1))
    return render(request, "teacher/students.html", {
        'page': page,
        'page_range': page_range,
        'num_page': num_pages,
    })


@login_required(login_url="exam:login")
@allowed_users(user_roles=['teacher'])
def teacher_students_register(request):
    teacher = Teacher.objects.get(id=request.user.id)
    if request.method == "POST":
        form = TeacherStudentRegistrationForm(request.POST, teacher=teacher)
        if form.is_valid():
            form.save()
            if request.POST.get('register_again'):
                return render(request, "teacher/students_register.html", {
                    'student_form': TeacherStudentRegistrationForm(teacher=teacher)
                })
            return HttpResponseRedirect(reverse("exam:teacher_students"))

        return render(request, "teacher/students_register.html", {
            'student_form': form,
            'message': form.errors
        })

    return render(request, "teacher/students_register.html", {
        'student_form': TeacherStudentRegistrationForm(teacher=teacher)
    })


@login_required(login_url="exam:login")
@allowed_users(user_roles=['teacher'])
def teacher_add_exam(request):
    if request.method == "POST":
        teacher = Teacher.objects.get(id=request.user.id)
        form = ExamForm(request.POST)
        if form.is_valid():
            exam = form.save(commit=False)
            exam.teacher = teacher
            exam.save()

            return HttpResponseRedirect(reverse("exam:teacher_index"))

        return render(request, "teacher/add_edit_exam.html", {
            'exam_form': form,
            'message': form.errors,
            'title': "New Exam",
        })

    return render(request, "teacher/add_edit_exam.html", {
        'exam_form': ExamForm(),
        'title': "New Exam",
    })


@login_required(login_url="exam:login")
@allowed_users(user_roles=['teacher'])
def teacher_edit_exam(request, exam_id):
    if exam := Exam.objects.filter(id=exam_id, teacher_id=request.user.id).first():
        if request.method == "POST":
            # patch == activate/ deactivate exam
            if request.POST.get('_method', '') == "PATCH":
                try:
                    exam.active = not exam.active
                    exam.save()
                except ValueError:
                    global message
                    message = "at least one eligible question should exist before activating"
                return HttpResponseRedirect(reverse("exam:teacher_exam", args=[exam_id]))

            # the real post == edit exam
            form = ExamForm(request.POST, instance=exam)
            if form.is_valid():
                form.save()
                return HttpResponseRedirect(reverse("exam:teacher_exam", args=[exam_id]))

            return render(request, "teacher/add_edit_exam.html", {
                'exam_form': form,
                'message': form.errors,
                'title': "Edit Exam",
                'exam': exam,
            })
        # get request = render edit form
        return render(request, "teacher/add_edit_exam.html", {
            'exam_form': ExamForm(instance=exam),
            'title': "Edit Exam",
            'exam': exam,
        })

    return HttpResponse('Exam not found', status=404)


@login_required(login_url="exam:login")
@allowed_users(user_roles=['teacher'])
def teacher_exam(request, exam_id):
    if exam := Exam.objects.filter(id=exam_id, teacher_id=request.user.id).first():
        global message
        local_message = message
        message = None
        return render(request, "teacher/exam.html", {
            'exam': exam,
            'message': local_message,
        })

    return HttpResponse('Exam not found', status=404)


@login_required(login_url="exam:login")
@allowed_users(user_roles=['teacher'])
def teacher_delete_exam(request, exam_id):
    if exam := Exam.objects.filter(id=exam_id, teacher_id=request.user.id).first():
        # delete == delete exam
        if request.method == "POST":
            exam.delete()
            return HttpResponseRedirect(reverse("exam:teacher_index"))

        return render(request, "teacher/delete_exam.html", {
            'exam': exam,
        })

    return HttpResponse('Exam not found', status=404)



@login_required(login_url="exam:login")
@allowed_users(user_roles=['teacher'])
def teacher_exam_takers(request, exam_id):
    if exam := Exam.objects.filter(id=exam_id, teacher_id=request.user.id).first():
        exam_takers = exam.students.order_by('-id').all()
        page, page_range, num_pages = pagination_util(exam_takers, page_number=request.GET.get('page', 1))
        return render(request, "teacher/exam_takers.html", {
            'exam': exam,
            'page': page,
            'page_range': page_range,
            'num_page': num_pages,
        })

    return HttpResponse('Exam not found', status=404)


@login_required(login_url="exam:login")
@allowed_users(user_roles=['teacher'])
def teacher_change_exam_takers(request, exam_id):
    if exam := Exam.objects.filter(id=exam_id, teacher_id=request.user.id).first():
        teacher = exam.teacher
        if request.method == "POST":
            # the real post == edit exam
            form = ExamTakersForm(request.POST, teacher=teacher, instance=exam)
            if form.is_valid():
                form.save()
                return HttpResponseRedirect(reverse("exam:teacher_exam_takers", args=[exam_id]))

            return render(request, "teacher/change_exam_takers.html", {
                'exam_takers_form': form,
                'message': form.errors,
                'title': "Add/Remove Exam Takers",
                'exam': exam,
            })
        # get request = render edit form
        return render(request, "teacher/change_exam_takers.html", {
            'exam_takers_form': ExamTakersForm(teacher=teacher, instance=exam),
            'title': "Add/Remove Exam Takers",
            'exam': exam,
        })

    return HttpResponse('Exam not found', status=404)


@login_required(login_url="exam:login")
@allowed_users(user_roles=['teacher'])
def teacher_change_exam_takers_batch(request, exam_id):
    if exam := Exam.objects.filter(id=exam_id, teacher_id=request.user.id).first():
        teacher = exam.teacher
        if request.method == "POST":
            form = ExamTakersBatchForm(request.POST, teacher=teacher)

            if form.is_valid():
                logger.info(form.cleaned_data['batches'])
                if request.POST.get('add'):
                    for batch in form.cleaned_data['batches']:
                        students = [Student.objects.get(id=user.id) for user in batch.students.all()]
                        exam.students.add(*students)

                elif request.POST.get('remove'):
                    for batch in form.cleaned_data['batches']:
                        students = [Student.objects.get(id=user.id) for user in batch.students.all()]
                        exam.students.remove(*students)

                return HttpResponseRedirect(reverse("exam:teacher_exam_takers", args=[exam_id]))

            return render(request, "teacher/change_exam_takers_batch.html", {
                'exam_takers_batch_form': form,
                'message': form.errors,
                'title': "Add/Remove Batch",
                'exam': exam,
            })
        return render(request, "teacher/change_exam_takers_batch.html", {
            'exam_takers_batch_form': ExamTakersBatchForm(teacher=teacher),
            'title': "Add/Remove Batch",
            'exam': exam,
        })

    return HttpResponse('Exam not found', status=404)


@login_required(login_url="exam:login")
@allowed_users(user_roles=['teacher'])
def teacher_exam_questions(request, exam_id):
    if exam := Exam.objects.filter(id=exam_id, teacher_id=request.user.id).first():
        questions = exam.questions.order_by('id').annotate(row_number=Window(expression=RowNumber())).all()
        page, page_range, num_pages = pagination_util(questions, page_number=request.GET.get('page', 1))
        return render(request, "teacher/questions.html", {
            'exam': exam,
            'page': page,
            'page_range': page_range,
            'num_page': num_pages,
        })

    return HttpResponse('Exam not found', status=404)


@login_required(login_url="exam:login")
@allowed_users(user_roles=['teacher'])
def teacher_exam_add_essay_q(request, exam_id):
    if exam := Exam.objects.filter(id=exam_id, teacher_id=request.user.id).first():
        if request.method == "POST":
            form = EssayQuestionForm(request.POST)
            if form.is_valid():
                question = form.save(commit=False)
                question.exam = exam
                question.type = 'essay'
                question.save()

                return HttpResponseRedirect(reverse("exam:teacher_exam_questions", args=[exam_id]))

            return render(request, "teacher/add_edit_question_essay.html", {
                'essay_question_form': form,
                'message': form.errors,
                'title': "New Essay Question",
                'exam': exam,
            })

        return render(request, "teacher/add_edit_question_essay.html", {
            'essay_question_form': EssayQuestionForm(),
            'title': "New Essay Question",
            'exam': exam,
        })
    return HttpResponse('Exam not found', status=404)


@login_required(login_url="exam:login")
@allowed_users(user_roles=['teacher'])
def teacher_exam_edit_essay_q(request, exam_id, question_id):
    if exam := Exam.objects.filter(id=exam_id, teacher_id=request.user.id).first():
        if question := exam.questions.filter(id=question_id, type='essay').first():
            if request.method == "POST":
                form = EssayQuestionForm(request.POST, instance=question)
                if form.is_valid():
                    form.save()
                    return HttpResponseRedirect(reverse("exam:teacher_exam_questions", args=[exam_id]))

                return render(request, "teacher/add_edit_question_essay.html", {
                    'essay_question_form': form,
                    'message': form.errors,
                    'title': "Edit Essay Question",
                    'exam': exam,
                    'question_id': question_id
                })

            return render(request, "teacher/add_edit_question_essay.html", {
                'essay_question_form': EssayQuestionForm(instance=question),
                'title': "Edit Essay Question",
                'exam': exam,
                'question_id': question_id
            })
        return HttpResponse('Question not found', status=404)
    return HttpResponse('Exam not found', status=404)


@login_required(login_url="exam:login")
@allowed_users(user_roles=['teacher'])
def teacher_exam_add_mc_q(request, exam_id):
    if exam := Exam.objects.filter(id=exam_id, teacher_id=request.user.id).first():
        option_inlineformset = inlineformset_factory(Question, Option, form=MCOptionForm, extra=0, min_num=2)
        if request.method == "POST":
            question_form = MCQuestionForm(request.POST)
            option_formset = option_inlineformset(request.POST, request.FILES)
            errors = ""
            if question_form.is_valid():
                question = question_form.save(commit=False)
                question.exam = exam
                question.type = 'multiple choice'
                option_formset.instance = question
                if option_formset.is_valid():
                    check_correct = False
                    check_num = 0
                    for form in option_formset.forms:
                        if form.cleaned_data.get("correct"):
                            check_correct = True
                        if form.cleaned_data.get("content") and not form.cleaned_data.get("DELETE"):
                            check_num += 1
                    if check_correct and check_num >= 2:
                        question.save()
                        option_formset.save()
                        return HttpResponseRedirect(reverse("exam:teacher_exam_questions", args=[exam_id]))
                    else:
                        li = ''
                        if check_num < 2:
                            li += '<li>There should be at least two options</li>'
                        if not check_correct:
                            li += '<li>At least one option should be marked as correct</li>'
                        ul = f'<ul>{li}</ul>'
                        errors += f'<ul >Options: {ul}</ul>'
                else:
                    for i, error in enumerate(option_formset.errors):
                        if error:
                            for key, values in error.items():
                                li = ['<li>' + value + '</li>' for value in values]
                                ul = '<ul >' + ''.join(li) + '</ul>'
                                errors += f'<ul >Option{i + 1}: {key}{ul}</ul>'

            return render(request, "teacher/add_edit_question_mc.html", {
                'mc_question_form': question_form,
                'option_formset': option_formset,
                'message': question_form.errors if question_form.errors else errors,
                'title': "New M.C Question",
                'exam': exam
            })

        return render(request, "teacher/add_edit_question_mc.html", {
            'mc_question_form': MCQuestionForm(),
            'option_formset': option_inlineformset(),
            'title': "New M.C Question",
            'exam': exam
        })
    return HttpResponse('Exam not found', status=404)


@login_required(login_url="exam:login")
@allowed_users(user_roles=['teacher'])
def teacher_exam_edit_mc_q(request, exam_id, question_id):
    if exam := Exam.objects.filter(id=exam_id, teacher_id=request.user.id).first():
        if question := exam.questions.filter(id=question_id, type='multiple choice').first():
            option_inlineformset = inlineformset_factory(Question, Option, form=MCOptionForm, extra=0, min_num=2)
            if request.method == "POST":
                question_form = MCQuestionForm(request.POST, instance=question)
                option_formset = option_inlineformset(request.POST, request.FILES, instance=question)
                errors = ""
                if question_form.is_valid():
                    question = question_form.save(commit=False)
                    if option_formset.is_valid():
                        check_correct = False
                        check_num = 0
                        for form in option_formset.forms:
                            if form.cleaned_data.get("correct"):
                                check_correct = True
                            if not form.cleaned_data.get("DELETE") and form.cleaned_data.get("content"):
                                check_num += 1
                        if check_num >= 2 and check_correct:
                            question.save()
                            option_formset.save()
                            return HttpResponseRedirect(reverse("exam:teacher_exam_questions", args=[exam_id]))
                        else:
                            li = ''
                            if check_num < 2:
                                li += '<li>There should be at least two options</li>'
                            if not check_correct:
                                li += '<li>At least one option should be marked as correct</li>'
                            ul = f'<ul>{li}</ul>'
                            errors += f'<ul>Options: {ul}</ul>'
                    else:
                        for i, error in enumerate(option_formset.errors):
                            if error:
                                for key, values in error.items():
                                    li = ['<li>' + value + '</li>' for value in values]
                                    ul = '<ul>' + ''.join(li) + '</ul>'
                                    errors += f'<ul>Option{i + 1}: {key}{ul}</ul>'

                return render(request, "teacher/add_edit_question_mc.html", {
                    'mc_question_form': question_form,
                    'option_formset': option_formset,
                    'message': question_form.errors if question_form.errors else errors,
                    'title': "Edit M.C Question",
                    'exam': exam
                })

            return render(request, "teacher/add_edit_question_mc.html", {
                'mc_question_form': MCQuestionForm(instance=question),
                'option_formset': option_inlineformset(instance=question),
                'title': "Edit M.C Question",
                'exam': exam
            })
        return HttpResponse('Question not found', status=404)
    return HttpResponse('Exam not found', status=404)


@login_required(login_url="exam:login")
@allowed_users(user_roles=['teacher'])
def teacher_exam_answer_sheets(request, exam_id):
    if exam := Exam.objects.filter(id=exam_id, teacher_id=request.user.id).first():
        exam_days = [exam_day for exam_day in exam.exam_days.order_by('student_id').all()
                     if not exam_day.is_active_teacher]
        page, page_range, num_pages = pagination_util(exam_days, page_number=request.GET.get('page', 1))
        return render(request, "teacher/answer_sheets.html", {
            'exam': exam,
            'page': page,
            'page_range': page_range,
            'num_page': num_pages,
        })

    return HttpResponse('Exam not found', status=404)


@login_required(login_url="exam:login")
@allowed_users(user_roles=['teacher'])
def teacher_exam_answers(request, exam_id, exam_day_id):
    if exam := Exam.objects.filter(id=exam_id, teacher_id=request.user.id).first():
        if exam_day := exam.exam_days.filter(id=exam_day_id).first():
            if not exam_day.is_active_teacher:
                if request.GET.get('source'):
                    question_list = [(q.id, answer_review_color_util(exam_day, q))
                                     for q in exam.questions.filter(eligible=True).order_by('id')]
                    return JsonResponse({"q_list": question_list})

                return render(request, "teacher/answers.html", {
                    'exam': exam,
                    'exam_day': exam_day,
                })

    return HttpResponse('Exam not found', status=404)


@login_required(login_url="exam:login")
@allowed_users(user_roles=['teacher'])
def teacher_exam_answers_q(request, exam_id, exam_day_id, question_id):
    if exam := Exam.objects.filter(id=exam_id, teacher_id=request.user.id).first():
        if exam_day := exam.exam_days.filter(id=exam_day_id).first():
            if question_id == 0:
                return JsonResponse({
                    "exam_instruction": exam.instruction,

                })

            if not (question := exam.questions.filter(id=question_id, eligible=True).first()):
                return HttpResponse('Invalid request', status=401)

            answer = exam_day.answers.filter(question=question).first()

            # get request
            if question.type == 'multiple choice':
                choice = answer.option.id if answer else None
                option_list = [(o.id, o.content, o.id == choice, o.correct) for o in question.options.order_by('id')]
                return JsonResponse({
                    "type": 'multiple choice',
                    "weight": question.weight,
                    "question_content": question.content,
                    "score": answer.score if answer else 'N/A',
                    "options": option_list,
                })
            else:

                return JsonResponse({
                    "type": 'essay',
                    "essay_answer": answer.essay_answer if answer else '',
                    "weight": question.weight,
                    "question_content": question.content,
                    "ideal_answer": question.ideal_essay_answer,
                    "score": (answer.score if answer.essay_score is not None else 'N/A') if answer else 'N/A',
                    'essay_remarks': answer.essay_remarks if answer else '',
                })

    return HttpResponse('Exam not found', status=404)


@login_required(login_url="exam:login")
@allowed_users(user_roles=['teacher'])
def teacher_exam_essay_sheets(request, exam_id):
    if exam := Exam.objects.filter(id=exam_id, teacher_id=request.user.id).first():
        questions = exam.questions.order_by('id').annotate(row_number=Window(expression=RowNumber())).all()
        essay_questions = [essay_question_util(q) for q in questions if q.type == 'essay' and q.eligible]
        page, page_range, num_pages = pagination_util(essay_questions, page_number=request.GET.get('page', 1))
        return render(request, "teacher/essay_sheets.html", {
            'exam': exam,
            'page': page,
            'page_range': page_range,
            'num_page': num_pages,
        })

    return HttpResponse('Exam not found', status=404)


@login_required(login_url="exam:login")
@allowed_users(user_roles=['teacher'])
def teacher_exam_assess_essay(request, exam_id, question_id):
    if exam := Exam.objects.filter(id=exam_id, teacher_id=request.user.id).first():
        if question := exam.questions.filter(id=question_id, eligible=True, type='essay').first():
            if request.GET.get('source'):
                # exam_init api
                answer_list = [(a.exam_day.student_id, (a.essay_score is not None)) for a in
                               question.answers.order_by('exam_day__student_id').all() if
                               not a.exam_day.is_active_teacher]
                return JsonResponse({"q_list": answer_list})

            return render(request, "teacher/assess_essay.html", {
                'exam': exam,
                'question': question,
            })

    return HttpResponse('Exam not found', status=404)


@login_required(login_url="exam:login")
@allowed_users(user_roles=['teacher'])
def teacher_exam_assess_essay_q(request, exam_id, question_id, student_id):
    if exam := Exam.objects.filter(id=exam_id, teacher_id=request.user.id).first():
        if question := exam.questions.filter(id=question_id, eligible=True, type='essay').first():
            if student_id == 0:
                return JsonResponse({
                    "q_content": question.content,
                    "q_weight": question.weight,

                })
            answer = question.answers.filter(exam_day__student_id=student_id).first()
            if answer and not answer.exam_day.is_active_teacher:
                if request.method == 'POST':
                    assessment_data = json.loads(request.body)
                    if not assessment_data.get('essay_score'):
                        return JsonResponse({"error": "Essay Score Required!"}, status=401)
                    try:
                        score = float(assessment_data.get('essay_score'))
                    except ValueError:
                        return JsonResponse({"error": "Invalid Essay Score!"}, status=401)
                    if not (0.0 <= score <= question.weight):
                        return JsonResponse({"error": f"Score must be 0-{question.weight} marks"}, status=401)

                    answer.essay_score = score
                    answer.essay_remarks = assessment_data.get('essay_remarks')
                    answer.save()
                    return JsonResponse({"Success": "Assessment Saved!"})

                # get request
                return JsonResponse({
                    "weight": question.weight,
                    "question_content": question.content,
                    "essay_answer": answer.essay_answer,
                    "essay_remarks": answer.essay_remarks,
                    "essay_score": answer.essay_score,
                    "student_info": answer.exam_day.student.__str__(),
                })

    return HttpResponse('Active Exam not found', status=404)


@login_required(login_url="exam:login")
@allowed_users(user_roles=['teacher', 'student'])
def change_password(request):
    if request.method == 'POST':
        form = ChangePasswordForm(request.user, request.POST)
        if form.is_valid():
            form.save()
            return HttpResponseRedirect('/')

        return render(request, 'change_password.html', {
            'change_password_form': form,
            'message': form.errors
        })

    return render(request, 'change_password.html', {
        'change_password_form': ChangePasswordForm(request.user),
    })
