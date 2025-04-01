from django.core.paginator import Paginator, PageNotAnInteger, EmptyPage
import random

from exam.models import ExamDay


def pagination_util(items, page_number=1, page_size=10, **kwargs):
    p = Paginator(items, page_size)

    try:
        page_obj = p.get_page(page_number)  # returns the desired page object
    except PageNotAnInteger:
        # if page_number is not an integer then assign the first page
        page_obj = p.page(1)
    except EmptyPage:
        # if page is empty then return last page
        page_obj = p.page(p.num_pages)
    return page_obj, tuple(p.page_range), p.num_pages  # tuple(p.page_range) b/c dj template wont iterate p.page_range


def shuffle_util(items, key):
    random.seed(key)
    random.shuffle(items)
    return items


def student_active_exam_util(exam, request):
    if exam_day := exam.exam_days.filter(student_id=request.user.id).first():
        return exam_day.is_active and exam_day.check_session(request.session.session_key)

    return exam.is_active


def answer_review_color_util(exam_day, question):
    answer = None
    if not exam_day:
        return 'secondary'

    elif not (answer := exam_day.answers.filter(question=question).first()):
        return 'secondary'
    elif answer.score == question.weight:
        return 'success'
    elif answer.score == 0.0:
        return 'danger'
    else:
        return 'warning'


def essay_question_util(question):
    answers = [a for a in question.answers.all() if not a.exam_day.is_active_teacher]
    marked_answers = [a for a in answers if a.essay_score is not None]

    return question, len(answers), len(marked_answers)
