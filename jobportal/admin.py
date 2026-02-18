from django.contrib import admin
from .models import Skill, Job, UserProfile, JobApplication, Certification


@admin.register(Skill)
class SkillAdmin(admin.ModelAdmin):
    list_display = ('name', 'category')
    search_fields = ('name',)

@admin.register(Job)
class JobAdmin(admin.ModelAdmin):
    list_display = ('title', 'company', 'location', 'job_type', 'is_active')
    list_filter = ('job_type', 'is_active')
    search_fields = ('title', 'company', 'location')


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'full_name', 'email', 'phone_number', 'experience')
    search_fields = ('user__username', 'full_name', 'email', 'phone_number')
    list_filter = ('experience', 'preferred_job_types')
    readonly_fields = ('user',)

    fieldsets = (
        ('User Info', {
            'fields': ('user', 'full_name', 'email', 'phone_number')
        }),
        ('Profile Links', {
            'fields': ('linkedin_url', 'other_profile')
        }),
        ('Education', {
            'fields': ('school_name', 'school_cgpa', 'intermediate_name', 'inter_cgpa',
                       'degree_name', 'degree_cgpa', 'education')
        }),
        ('Professional Info', {
            'fields': ('resume', 'experience', 'skills')
        }),
        ('Preferences', {
            'fields': ('preferred_job_types', 'preferred_locations')
        }),
    )

@admin.register(Certification)
class CertificationAdmin(admin.ModelAdmin):
    list_display = ('name', 'user_profile', 'certificate_file')
    search_fields = ('name', 'user_profile__user__username')
    list_filter = ('user_profile',)



@admin.register(JobApplication)
class JobApplicationAdmin(admin.ModelAdmin):
    list_display = ('user', 'job', 'application_date', 'status', 'match_percentage')
    list_filter = ('status',)
    search_fields = ('user__username', 'job__title')