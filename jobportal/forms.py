from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from .models import UserProfile, Job, Certification, Skill


class UserRegisterForm(UserCreationForm):
    email = forms.EmailField(required=True)

    class Meta:
        model = User
        fields = ['username', 'email', 'password1', 'password2']



class CertificationForm(forms.ModelForm):
    class Meta:
        model = Certification
        fields = ['name', 'certificate_file']


class UserProfileForm(forms.ModelForm):
    class Meta:
        model = UserProfile
        fields = [
            'full_name', 'email', 'phone_number', 'linkedin_url', 'other_profile',
            'resume', 'education', 'experience', 'preferred_job_types',
            'preferred_locations', 'school_name', 'intermediate_name',
            'degree_name', 'school_cgpa', 'inter_cgpa', 'degree_cgpa'
        ]
        widgets = {
            'full_name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter your full name'
            }),
            'email': forms.EmailInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter your email'
            }),
            'phone_number': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter your phone number'
            }),
            'linkedin_url': forms.URLInput(attrs={
                'class': 'form-control',
                'placeholder': 'https://linkedin.com/in/username'
            }),
            'other_profile': forms.URLInput(attrs={
                'class': 'form-control',
                'placeholder': 'e.g., GitHub, Portfolio'
            }),
            'preferred_job_types': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Comma separated (e.g., FT, RM, CT)'
            }),
            'preferred_locations': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Comma separated list (e.g., New York, Remote)'
            }),
            'education': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
                'placeholder': 'Enter your education details'
            }),
            'experience': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': 'Years of experience',
                'min': 0
            }),
            'resume': forms.FileInput(attrs={
                'class': 'form-control',
                'accept': '.pdf,.doc,.docx'
            }),
            'school_name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'School name'
            }),
            'intermediate_name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Intermediate college name'
            }),
            'degree_name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Degree college name'
            }),
            'school_cgpa': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': '0.0'
            }),
            'inter_cgpa': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': '0.0'
            }),
            'degree_cgpa': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': '0.0'
            }),
        }

class JobSearchForm(forms.Form):
    search = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Job title or company'
        })
    )
    location = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Location'
        })
    )
    job_type = forms.ChoiceField(
        required=False,
        choices=[('', 'All Types')] + Job.JOB_TYPES,
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    experience_level = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Experience level'
        })
    )