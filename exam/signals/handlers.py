from django.contrib.auth.models import Group
from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver
from exam.models import Option, Student, Teacher


@receiver(post_save, sender=Option)
def update_eligible_on_save(sender, instance, **kwargs):
    # this will update question eligibility
    instance.question.save()


@receiver(post_delete, sender=Option)
def update_eligible_on_delete(sender, instance, **kwargs):
    # this will update question eligibility
    instance.question.save()


@receiver(post_save, sender=Teacher)
def add_group_teacher(sender, instance, created, **kwargs):
    if created:
        group, created = Group.objects.get_or_create(name='teacher')
        instance.groups.add(group)


@receiver(post_save, sender=Student)
def add_group_student(sender, instance, created, **kwargs):
    if created:
        group, created = Group.objects.get_or_create(name='student')
        instance.groups.add(group)
