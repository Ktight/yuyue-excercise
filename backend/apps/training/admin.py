from django.contrib import admin

from .models import ClassMedia, ClassRecord, ClassTemplate, TrainingPlan


admin.site.register(ClassRecord)
admin.site.register(ClassMedia)
admin.site.register(ClassTemplate)
admin.site.register(TrainingPlan)
