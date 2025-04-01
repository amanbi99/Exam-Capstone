from django.db.models import Q
from django.utils import timezone
from django.db import models
from django.contrib.auth.models import AbstractUser


# from django.core.validators import MaxValueValidator


# Create your models here.
class TimeStampedModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class Department(TimeStampedModel):
    name = models.CharField(max_length=100, unique=True, null=False, blank=False)

    class Meta:
        indexes = [
            models.Index(fields=['name'])
        ]

    def __str__(self):
        return self.name


class Batch(TimeStampedModel):
    name = models.CharField(max_length=100, null=False, blank=False)
    department = models.ForeignKey(Department, on_delete=models.CASCADE)
    allow_self_registration = models.BooleanField(default=False, null=False, blank=True,
                                                  help_text="allows students from this batch to sign up by themselves")
    allow_teacher_registration = models.BooleanField(default=False, null=False, blank=True,
                                                     help_text="allows teachers to register students from this batch")

    class Meta:
        indexes = [
            models.Index(fields=['name'])
        ]
        unique_together = ('department', 'name',)

    def __str__(self):
        return f'{self.department}-{self.name}'


class User(AbstractUser):
    # ROLES = (('student', 'Student'), ('teacher', 'Teacher'))
    # role = models.CharField(
    #     max_length=20,
    #     choices=ROLES,
    #     blank=True,
    #     null=True
    # )
    batch = models.ForeignKey(Batch, on_delete=models.CASCADE, blank=True, null=True, related_name='students',
                              verbose_name='Batch')
    departments = models.ManyToManyField(Department, blank=True, related_name='teachers')
    self_registered = models.BooleanField(default=False, blank=True)

    # def save(self, *args, **kwargs):
    #     if not self.is_superuser:
    #         if self.role == 'student' and not self.batch:
    #             raise ValueError('a student should have a batch')
    #
    #     super().save(*args, **kwargs)


class Student(User):
    def __init__(self, *args, **kwargs):
        # self._meta.get_field('role').default = 'student'
        self._meta.get_field('batch').null = False
        self._meta.get_field('batch').blank = False
        super(Student, self).__init__(*args, **kwargs)

    def save(self, *args, **kwargs):
        # self.role = 'student'
        # if not self.batch:
        #     raise ValueError('a student should have a batch')
        super(Student, self).save(*args, **kwargs)

    class Meta:
        proxy = True

    def __str__(self):
        return f"{self.id} {self.first_name} {self.last_name}"


class Teacher(User):
    # def __init__(self, *args, **kwargs):
    #     self._meta.get_field('role').default = 'teacher'
    #     super(Teacher, self).__init__(*args, **kwargs)
    #
    # def save(self, *args, **kwargs):
    #     self.role = 'teacher'
    #     super(Teacher, self).save(*args, **kwargs)

    class Meta:
        proxy = True

    def __str__(self):
        return f"{self.first_name} {self.last_name}"


class Exam(TimeStampedModel):
    title = models.CharField(max_length=100, null=False, blank=False)
    students = models.ManyToManyField(Student, limit_choices_to=Q(groups__name='student'), blank=True,
                                      related_name='s_exams')
    teacher = models.ForeignKey(Teacher, limit_choices_to=Q(groups__name='teacher'), on_delete=models.CASCADE,
                                blank=False, null=False, related_name='t_exams')
    start_time = models.DateTimeField(default=timezone.now, blank=True)
    end_time = models.DateTimeField(blank=False, null=False)
    session_time = models.IntegerField(default=60, blank=False,
                                       help_text="max allowed time to finish exam in minutes")  # minutes
    active = models.BooleanField(default=False, blank=True,
                                 help_text="set to activate. make sure everything else is set before activating exam.")
    allow_review = models.BooleanField(default=False, blank=True,
                                       help_text="allows students to review the exam after the exam end time."
                                                 "exam review works only if 'show score' is also set")
    allow_resume = models.BooleanField(default=False, blank=True,
                                       help_text="if set, students wont be able to resume exam once they logged out"
                                       )
    show_score_immediately = models.BooleanField(default=True, blank=True,
                                                 help_text="set to show score once students finish their exams.")
    instruction = models.TextField(blank=True, null=True,
                                   help_text="exam instruction to display before the first question of the exam")
    passing_mark = models.IntegerField(blank=True, null=True,
                                       help_text="if left blank, it will be set to half of the total mark.")

    class Meta:
        indexes = [
            models.Index(fields=['title'])
        ]

    def save(self, *args, **kwargs):
        session_time = timezone.timedelta(minutes=self.session_time)
        if (self.start_time + session_time) > self.end_time:
            raise ValueError(f"end_time should be greater than start_time + session time ")
        if self.id:
            if self.active and self.questions.filter(eligible=True).count() == 0:
                raise ValueError('at least one eligible question should exist before activating')
        elif self.active:
            raise ValueError('at least one eligible question should exist before activating')
        super().save(*args, **kwargs)

    def __str__(self):
        return self.title

    @property
    def is_active(self):
        return self.active and (self.start_time <= timezone.now() <= self.end_time)

    @property
    def can_review(self):
        return self.allow_review and (timezone.now() > self.end_time) and self.show_score_immediately

    @property
    def number_of_questions(self):  # counts eligible questions only
        return self.questions.filter(eligible=True).count()

    @property
    def total_mark(self):
        if total := self.questions.filter(eligible=True).aggregate(models.Sum('weight'))['weight__sum']:
            return total
        else:
            return 0.0

    @property
    def get_passing_mark(self):
        if self.passing_mark is not None:
            return self.passing_mark
        return self.total_mark / 2


class Question(TimeStampedModel):
    content = models.TextField(null=False, blank=False)
    weight = models.FloatField(default=1.0, blank=True)
    TYPES = (('multiple choice', 'Multiple Choice'), ('essay', 'Essay'))
    type = models.CharField(
        max_length=20,
        choices=TYPES,
        default='multiple choice'
    )
    essay_answer_length = models.IntegerField(null=True, blank=True)
    ideal_essay_answer = models.TextField(null=True, blank=True,
                                          help_text="model answer. <em>Required</em> field for essay type question")
    exam = models.ForeignKey(Exam, on_delete=models.CASCADE, null=False, blank=False, related_name='questions')
    include_in_exam = models.BooleanField(default=True, blank=False)
    eligible = models.BooleanField(default=False, blank=True)

    class Meta:
        indexes = [
            models.Index(fields=['eligible'])
        ]

    def save(self, *args, **kwargs):
        # if self.exam.active:
        #     raise ValueError("can't add/modify question to an active exam")
        self.eligible = self.is_eligible()
        super().save(*args, **kwargs)

    def is_eligible(self):
        if not self.include_in_exam:
            return False
        if self.type == 'multiple choice':
            if self.id:
                return (self.options.all().count() > 1) and (self.options.filter(correct=True).count() > 0)
            return False
        elif self.type == 'essay':
            return True if self.ideal_essay_answer else False

    def __str__(self):
        return self.content


class Option(TimeStampedModel):
    content = models.TextField(null=False, blank=False)
    correct = models.BooleanField(default=False, blank=False, help_text="set if option is the correct option")
    question = models.ForeignKey(Question, on_delete=models.CASCADE, null=False, blank=False, related_name='options')

    # def save(self, *args, **kwargs):
    #     if self.question.exam.is_active:
    #         raise ValueError("can't add/modify option to an active exam")
    #     super().save(*args, **kwargs)

    def __str__(self):
        return self.content


class ExamDay(TimeStampedModel):
    student = models.ForeignKey(Student, limit_choices_to=Q(groups__name='student'), blank=False, null=False,
                                related_name='exam_days', on_delete=models.CASCADE)
    exam = models.ForeignKey(Exam, on_delete=models.CASCADE, null=False, blank=False, related_name='exam_days')
    submitted = models.BooleanField(default=False, blank=True)
    session_id = models.CharField(max_length=50, null=True, blank=True)
    flagged_questions = models.ManyToManyField(Question, blank=True,
                                               related_name='flagged')

    class Meta:
        indexes = [
            models.Index(fields=['student_id'])
        ]

    def save(self, *args, **kwargs):
        # if not self.exam.is_active():
        #     raise ValueError("exam is not active")
        if not self.exam.allow_resume and not self.session_id:
            raise ValueError("session id can not be null while exam resume is not allowed")
        super().save(*args, **kwargs)

    def check_session(self, request_session_id):
        if not self.exam.allow_resume:
            return self.session_id == request_session_id
        return True

    @property
    def total_score(self):
        return sum([answer.score for answer in self.answers.filter(question__eligible=True)])

    @property
    def number_of_answers(self):
        return self.answers.filter(question__eligible=True).count()

    @property
    def has_passed(self):
        return self.total_score >= self.exam.get_passing_mark

    @property
    def dead_line(self):
        return min(self.exam.end_time, (self.created_at + timezone.timedelta(minutes=self.exam.session_time)))

    @property
    def is_active(self):
        return (timezone.now() < self.dead_line) and (not self.submitted) and self.exam.is_active

    @property
    def is_active_teacher(self):
        return (timezone.now() < self.dead_line) and (not self.submitted)

    def __str__(self):
        return f"{self.student.username} - {self.exam.title}"


class Answer(TimeStampedModel):
    exam_day = models.ForeignKey(ExamDay, on_delete=models.CASCADE, null=False, blank=False, related_name='answers')
    question = models.ForeignKey(Question, on_delete=models.CASCADE, null=False, blank=False, related_name='answers')
    option = models.ForeignKey(Option, on_delete=models.CASCADE, null=True, blank=True, related_name='answers')
    essay_answer = models.TextField(null=True, blank=True)
    essay_remarks = models.TextField(null=True, blank=True)
    essay_score = models.FloatField(null=True, blank=True, help_text="make sure max value is question weight")

    class Meta:
        unique_together = ('exam_day', 'question')

    def save(self, *args, **kwargs):
        if self.question.exam_id != self.exam_day.exam_id:
            raise ValueError("question not from the same exam")
        if self.option:
            if self.option.question_id != self.question_id:
                raise ValueError("option not from the same question")
        super().save(*args, **kwargs)

    @property
    def score(self):
        if self.question.eligible:
            if self.question.type == 'multiple choice' and self.option.correct:
                return self.question.weight
            elif self.question.type == 'essay':
                return self.essay_score if self.essay_score else 0.0
        return 0.0

    def __str__(self):
        return f'(M.C): {self.option}' if self.question.type == 'multiple choice' else f'(Essay): {self.essay_answer}'
