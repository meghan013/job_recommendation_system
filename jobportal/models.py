from django.db import models
from django.contrib.auth.models import User
from django.core.validators import FileExtensionValidator
import uuid


class Skill(models.Model):
    name = models.CharField(max_length=100, unique=True)
    category = models.CharField(max_length=100, blank=True, null=True)

    def __str__(self):
        return self.name


class Job(models.Model):
    JOB_TYPES = [
        ('FT', 'Full-time'),
        ('PT', 'Part-time'),
        ('CT', 'Contract'),
        ('IN', 'Internship'),
        ('RM', 'Remote'),
    ]

    jobid = models.CharField(max_length=100, unique=True, default=uuid.uuid4)
    title = models.CharField(max_length=200)
    company = models.CharField(max_length=200)
    location = models.CharField(max_length=200)
    description = models.TextField()
    posted_date = models.DateTimeField(auto_now_add=True)
    job_type = models.CharField(max_length=2, choices=JOB_TYPES)
    salary = models.CharField(max_length=100, blank=True, null=True)
    experience_level = models.CharField(max_length=100, blank=True, null=True)
    employment_type = models.CharField(max_length=100, blank=True, null=True)
    job_status = models.CharField(max_length=100, blank=True, null=True)
    required_skills = models.ManyToManyField(Skill, related_name='jobs', blank=True)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.title} at {self.company}"


class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    full_name = models.CharField(max_length=255, blank=True, null=True)
    email = models.EmailField(blank=True, null=True)
    phone_number = models.CharField(max_length=20, blank=True, null=True)
    linkedin_url = models.URLField(blank=True, null=True)
    other_profile = models.URLField(blank=True, null=True)
    resume = models.FileField(
        upload_to='resumes/',
        validators=[FileExtensionValidator(allowed_extensions=['pdf', 'doc', 'docx'])],
        blank=True,
        null=True
    )
    skills = models.ManyToManyField(Skill, blank=True)
    experience = models.PositiveIntegerField(default=0)
    education = models.TextField(blank=True, null=True)
    preferred_job_types = models.CharField(max_length=200, blank=True, null=True)
    preferred_locations = models.CharField(max_length=200, blank=True, null=True)

    # Education specific fields
    school_name = models.CharField(max_length=255, blank=True, null=True)
    intermediate_name = models.CharField(max_length=255, blank=True, null=True)
    degree_name = models.CharField(max_length=255, blank=True, null=True)
    school_cgpa = models.CharField(max_length=10, blank=True, null=True)
    inter_cgpa = models.CharField(max_length=10, blank=True, null=True)
    degree_cgpa = models.CharField(max_length=10, blank=True, null=True)

    def __str__(self):
        return f"{self.user.username}'s Profile"


class Certification(models.Model):
    name = models.CharField(max_length=255)
    certificate_file = models.FileField(upload_to='certifications/', blank=True, null=True)
    user_profile = models.ForeignKey(UserProfile, on_delete=models.CASCADE, related_name='certifications')

    def __str__(self):
        return self.name


class JobApplication(models.Model):
    STATUS_CHOICES = [
        ('AP', 'Applied'),
        ('UR', 'Under Review'),
        ('IN', 'Interviewing'),
        ('RJ', 'Rejected'),
        ('AC', 'Accepted'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE)
    job = models.ForeignKey(Job, on_delete=models.CASCADE)
    application_date = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=2, choices=STATUS_CHOICES, default='AP')
    match_percentage = models.FloatField(null=True, blank=True)

    class Meta:
        unique_together = ('user', 'job')

    def __str__(self):
        return f"{self.user.username} applied for {self.job.title}"