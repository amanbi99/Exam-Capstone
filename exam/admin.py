from django.contrib import admin
from django.contrib.auth.models import Group

from .models import *
from django.contrib.auth.admin import UserAdmin as DefaultUserAdmin
from django.db.models import Count
import nested_admin

# from django.contrib.admin import SimpleListFilter


class DepartmentAdmin(nested_admin.NestedModelAdmin):
    fields = ["name"]
    list_display = ('id', 'name')


class BatchAdmin(nested_admin.NestedModelAdmin):
    fields = ["department", "name", "allow_self_registration", "allow_teacher_registration"]
    list_display = ('id', 'department', 'name', 'allow_self_registration', 'allow_teacher_registration')
    list_filter = ["department", 'allow_self_registration', 'allow_teacher_registration']


class TeacherAdmin(DefaultUserAdmin):
    list_display = ('id', 'username', 'first_name', 'last_name')
    list_filter = ["departments"]
    add_fieldsets = (
        (None, {"classes": ("wide",),
                "fields": ("username", "password1", "password2", "first_name", "last_name", "email",)}
         ),
        ('Departments', {"classes": ("wide",), "fields": ("departments",)})
    )

    fieldsets = (
        (None, {'fields': ('username', 'password')}),
        ('Personal info', {'fields': ('first_name', 'last_name', 'email')}),
        ('Departments', {'fields': ('departments',)}),
        ('Permissions', {'fields': ('is_active',)}),

    )

    def get_queryset(self, request):
        query = super(TeacherAdmin, self).get_queryset(request)
        filtered_query = query.filter(groups__name__in=['teacher'])
        return filtered_query


class StudentAdmin(DefaultUserAdmin):
    list_display = ('id', 'batch__name', 'batch__department', 'username', 'first_name', 'last_name', 'self_registered')
    list_filter = ["self_registered", "batch__department"]
    add_fieldsets = (
        (None, {"classes": ("wide",),
                "fields": ("username", "password1", "password2", "first_name", "last_name", "email")}
         ),
        ('Batch', {"classes": ("wide",), "fields": ("batch",)})
    )

    fieldsets = (
        (None, {'fields': ('username', 'password')}),
        ('Personal info', {'fields': ('first_name', 'last_name', 'email')}),
        ('Batch', {'fields': ('batch',)}),
        ('Permissions', {'fields': ('is_active',)}),

    )

    def get_queryset(self, request):
        query = super(StudentAdmin, self).get_queryset(request)
        filtered_query = query.filter(groups__name__in=['student'])
        return filtered_query


class OptionInline(nested_admin.NestedTabularInline):
    model = Option
    extra = 0
    classes = ['collapse']


class QuestionAdmin(nested_admin.NestedModelAdmin):
    list_display = ('id', 'exam__title', 'type', 'weight', 'content', 'opt_count', 'eligible')
    search_fields = ['content', ]
    list_filter = ['type', "eligible"]
    fieldsets = [
        ("General", {"fields": ["exam", "content", "weight", "type", "include_in_exam"], "classes": ("wide",)}),
        ("For essay type question", {"fields": ["essay_answer_length", "ideal_essay_answer"], "classes": ("collapse",)})

    ]
    inlines = [OptionInline]

    def opt_count(self, obj):
        return obj.options_count

    def get_queryset(self, request):
        queryset = super().get_queryset(request)
        queryset = queryset.annotate(options_count=Count("options"))
        return queryset


class QuestionInline(nested_admin.NestedStackedInline):
    model = Question
    extra = 0
    classes = ['collapse']

    fieldsets = [
        ("General", {"fields": ["exam", "content", "weight", "type", "include_in_exam"], "classes": ("wide",)}),
        ("For essay type question", {"fields": ["essay_answer_length", "ideal_essay_answer"], "classes": ("collapse",)})

    ]
    inlines = [OptionInline]


class AnswerInline(nested_admin.NestedStackedInline):
    model = Answer
    extra = 0
    classes = ['collapse']

    fieldsets = [
        ('Question', {'fields': ['question', ]}),
        ('Essay', {'fields': ['essay_answer', ], "classes": ("collapse",)}),
        ('Essay Assessment', {'fields': ['essay_remarks', 'essay_score', ], "classes": ("collapse",)}),
        ('Multiple Choice', {'fields': ['option', ], "classes": ("collapse",)}),

    ]

    def has_add_permission(self, request, obj):
        return True

    def has_delete_permission(self, request, obj=None):
        return False

    def has_change_permission(self, request, obj=None):
        return True


class ExamDayAdmin(nested_admin.NestedModelAdmin):
    list_display = (
        'id', 'exam__title', 'student__username', 'q_count', 'ans_count', 'total_marks', 'total_score', 'has_passed',
        'submitted')
    # search_fields = ['', ]
    list_filter = ['submitted', ]

    fieldsets = [
        ('Exam And Student', {'fields': ['exam', 'student', ]}),
        ('Details', {'fields': ['submitted', 'session_id', 'flagged_questions', ], "classes": ("collapse",)}),

    ]

    inlines = [AnswerInline]

    def ans_count(self, obj):
        return obj.number_of_answers

    def q_count(self, obj):
        return obj.exam.number_of_questions

    def total_marks(self, obj):  # could lead to n+1 issues?
        return obj.exam.total_mark


class ExamDayInline(nested_admin.NestedStackedInline):
    model = ExamDay
    extra = 0
    classes = ['collapse']
    fieldsets = [
        ('Exam And Student', {'fields': ['exam', 'student', ]}),
        ('Details', {'fields': ['submitted', 'session_id', 'flagged_questions', ], "classes": ("collapse",)}),

    ]

    inlines = [AnswerInline]


class ExamAdmin(nested_admin.NestedModelAdmin):
    list_display = ('id', 'teacher__username', 'title', 'start_time', 'number_of_questions',
                    'total_mark', 'active', 'allow_review', 'show_score_immediately')
    search_fields = ['title', 'teacher']
    list_filter = ['active', 'teacher__departments']
    add_fieldsets = (
        (None, {"classes": ("wide",),
                "fields": ("title", "teacher", "instruction",
                           "start_time", "end_time", "session_time",
                           "allow_resume", "allow_review", "show_score_immediately",
                           ),
                }
         ),
        ('Add Students', {"classes": ("wide", "collapse",), "fields": ("students",)}),
    )

    fieldsets = add_fieldsets + (
        ('Activate Exam', {"classes": ("wide",), "fields": ("active",)}),
    )

    inlines = [QuestionInline, ExamDayInline]

    def get_fieldsets(self, request, obj=None):
        if not obj:
            return self.add_fieldsets
        return super().get_fieldsets(request, obj)


admin.site.register(Department, DepartmentAdmin)
admin.site.register(Batch, BatchAdmin)
admin.site.register(Teacher, TeacherAdmin)
admin.site.register(Student, StudentAdmin)
admin.site.register(Exam, ExamAdmin)
admin.site.register(Question, QuestionAdmin)
admin.site.register(ExamDay, ExamDayAdmin)
admin.site.unregister(Group)
