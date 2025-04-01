from django import forms
from .models import Student, Batch, Exam, Question, Option
from django.contrib.auth.forms import UserCreationForm, PasswordChangeForm
from django.utils import timezone


class StudentSelfRegistrationForm(UserCreationForm):
    class Meta:
        model = Student
        fields = ['batch', 'first_name', 'last_name', 'email', 'username', 'password1', 'password2', ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['batch'] = forms.ModelChoiceField(
            queryset=Batch.objects.filter(allow_self_registration=True),
            widget=forms.Select(attrs={'class': 'form-control'}),
            empty_label="Select Batch",
            label='Batch',

        )
        self.fields['first_name'] = forms.CharField(
            max_length=30, required=True,
            widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'First Name'}),
            label='First Name',
        )
        self.fields['last_name'] = forms.CharField(
            max_length=30, required=True,
            widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Last Name'}),
            label='Last Name',
        )
        self.fields['email'] = forms.EmailField(
            max_length=50, required=True,
            widget=forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'Email'}),
            label='Email',
        )
        self.fields['username'] = forms.CharField(
            max_length=30, required=True,
            widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Username'}),
            label='Username',
        )
        self.fields['password1'] = forms.CharField(
            max_length=30, required=True,
            widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Password'}),
            label='Password',
        )
        self.fields['password2'] = forms.CharField(
            max_length=30, required=True,
            widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Confirm Password'}),
            label='Confirm Password',
        )


class TeacherStudentRegistrationForm(StudentSelfRegistrationForm):
    def __init__(self, *args, teacher=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['batch'] = forms.ModelChoiceField(
            queryset=Batch.objects.filter(department__in=teacher.departments.all(), allow_teacher_registration=True),
            widget=forms.Select(attrs={'class': 'form-control'}),
            empty_label="Select Batch",
            label='Batch',

        )


class ExamForm(forms.ModelForm):
    class Meta:
        model = Exam
        fields = ["title", "instruction", 'passing_mark', "start_time", "end_time", "session_time",
                  "allow_resume", "allow_review", "show_score_immediately"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        t_now = timezone.now()
        self.fields['title'].widget.attrs.update({'class': 'form-control', 'placeholder': 'Exam Title'})
        self.fields['instruction'].widget.attrs.update({'class': 'form-control', 'placeholder': 'Exam Instruction'})
        self.fields['passing_mark'].widget.attrs.update({'class': 'form-control', 'placeholder': 'Passing Mark',
                                                         'step': 0.25})
        self.fields['start_time'] = forms.DateTimeField(
            widget=forms.DateTimeInput(attrs={'type': 'datetime-local', 'class': 'form-control'},
                                       format='%Y-%m-%d %H:%M'),
            initial=t_now,
            required=True,
        )
        self.fields['end_time'] = forms.DateTimeField(
            widget=forms.DateTimeInput(attrs={'type': 'datetime-local', 'class': 'form-control'},
                                       format='%Y-%m-%d %H:%M'),
            input_formats=['%d/%m/%Y %H:%M'],
            required=True,
        )

        self.fields['session_time'].widget.attrs.update({'class': 'form-control', 'placeholder': 'Allotted Time'})
        self.fields['allow_resume'].widget.attrs.update({'class': 'form-check-input', 'role': 'switch'})
        self.fields['allow_review'].widget.attrs.update({'class': 'form-check-input', 'role': 'switch'})
        self.fields['show_score_immediately'].widget.attrs.update({'class': 'form-check-input', 'role': 'switch'})

    def clean(self):
        session_time = timezone.timedelta(minutes=self.cleaned_data['session_time'])
        if (self.cleaned_data['start_time'] + session_time) > self.cleaned_data['end_time']:
            self.add_error('end_time', 'End time should be greater than start_time + session time')

        return self.cleaned_data


class ExamTakersForm(forms.ModelForm):
    class Meta:
        model = Exam
        fields = ('students',)

    def __init__(self, *args, teacher=None, **kwargs):
        super().__init__(*args, **kwargs)
        batches = Batch.objects.filter(department__in=teacher.departments.all())
        self.fields['students'] = forms.ModelMultipleChoiceField(
            queryset=Student.objects.filter(batch__in=batches).order_by('-id'),
            widget=forms.SelectMultiple(attrs={'class': 'form-control'}),

        )


class ExamTakersBatchForm(forms.Form):
    def __init__(self, *args, teacher=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['batches'] = forms.ModelMultipleChoiceField(
            queryset=Batch.objects.filter(department__in=teacher.departments.all()),
            widget=forms.SelectMultiple(attrs={'class': 'form-control'}),
        )


class EssayQuestionForm(forms.ModelForm):
    class Meta:
        model = Question
        fields = ['content', 'weight', 'ideal_essay_answer', 'essay_answer_length', "include_in_exam"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['content'].widget.attrs.update({'class': 'form-control', 'placeholder': 'Question Content'})
        self.fields['weight'].widget.attrs.update({'class': 'form-control', 'placeholder': 'Weight'})
        self.fields['ideal_essay_answer'].widget.attrs.update({'class': 'form-control', 'placeholder': 'Ideal Answer'})
        self.fields['ideal_essay_answer'].required = True
        self.fields['essay_answer_length'].widget.attrs.update(
            {'class': 'form-control', 'placeholder': 'Answer Length'})
        self.fields["include_in_exam"].widget.attrs.update({'class': 'form-check-input', 'role': 'switch'})

    def clean(self):
        if not (self.cleaned_data['essay_answer_length'] is None):
            if self.cleaned_data['essay_answer_length'] <= 0:
                self.add_error('essay_answer_length', 'Essay Answer Length must be greater than zero')
            elif (len(self.cleaned_data['ideal_essay_answer'])) > self.cleaned_data['essay_answer_length']:
                self.add_error('ideal_essay_answer',
                               'Ideal Answer cannot be longer than the answer length')
        if self.cleaned_data['weight'] < 0:
            self.add_error('weight', 'Weight must be greater than or equal to zero')

        return self.cleaned_data


class MCQuestionForm(forms.ModelForm):
    class Meta:
        model = Question
        fields = ['content', 'weight', "include_in_exam"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['content'].widget.attrs.update({'class': 'form-control', 'placeholder': 'Question Content'})
        self.fields['weight'].widget.attrs.update({'class': 'form-control', 'placeholder': 'Weight'})
        self.fields["include_in_exam"].widget.attrs.update({'class': 'form-check-input', 'role': 'switch'})

    def clean(self):
        if self.cleaned_data['weight'] < 0:
            self.add_error('weight', 'Weight must be greater than or equal to zero')

        return self.cleaned_data


class MCOptionForm(forms.ModelForm):
    class Meta:
        model = Option
        exclude = ()

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['content'].widget.attrs.update({
            'class': 'form-control',
            'placeholder': 'Option Content',
            'rows': 2})
        self.fields['correct'].widget.attrs.update({'class': 'form-check-input', 'role': 'switch',
                                                    'title': "set if option is the correct option"})


class ChangePasswordForm(PasswordChangeForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["old_password"].widget.attrs.update({'class': 'form-control', 'placeholder': 'Current Password'})
        self.fields["new_password1"].widget.attrs.update({'class': 'form-control', 'placeholder': 'New Password'})
        self.fields["new_password2"].widget.attrs.update({'class': 'form-control',
                                                          'placeholder': 'Confirm New Password'})
