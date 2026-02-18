from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib.auth import login
from django.contrib import messages
from .forms import UserRegisterForm, UserProfileForm, JobSearchForm
from .models import Job, UserProfile, Certification, Skill
from .recommender import JobRecommender
import os
from django.conf import settings


def home(request):
    if request.user.is_authenticated:
        recommender = JobRecommender(request.user)
        recommended_jobs = recommender.get_recommendations(limit=6)
        return render(request, 'home.html', {'recommended_jobs': recommended_jobs})
    else:
        top_jobs = Job.objects.filter(is_active=True).order_by('-posted_date')[:6]
        return render(request, 'home.html', {'top_jobs': top_jobs})


def register(request):
    if request.method == 'POST':
        form = UserRegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            profile = UserProfile.objects.create(user=user)
            login(request, user)
            messages.success(request, 'Registration successful! Please complete your profile.')
            return redirect('profile')
    else:
        form = UserRegisterForm()
    return render(request, 'registration/register.html', {'form': form})


from .utils import parse_resume  # Import the parsing function


@login_required
def profile(request):
    profile, created = UserProfile.objects.get_or_create(user=request.user)

    if request.method == 'POST':
        form = UserProfileForm(request.POST, request.FILES, instance=profile)

        if form.is_valid():
            try:
                # Save basic form data first
                profile = form.save(commit=False)

                # Handle resume parsing if uploaded
                if 'resume' in request.FILES:
                    resume_file = request.FILES['resume']
                    try:
                        parsed_data = parse_resume(resume_file)

                        # Auto-populate fields with parsed data
                        # Personal Information
                        if not profile.full_name and parsed_data['contact_info'].get('name'):
                            profile.full_name = parsed_data['contact_info']['name']

                        if not profile.email and parsed_data['contact_info'].get('email'):
                            profile.email = parsed_data['contact_info']['email']

                        if not profile.phone_number and parsed_data['contact_info'].get('phone'):
                            profile.phone_number = parsed_data['contact_info']['phone']

                        # Skills
                        if parsed_data.get('skills'):
                            for skill_name in parsed_data['skills']:
                                skill, _ = Skill.objects.get_or_create(name=skill_name)
                                if skill not in profile.skills.all():
                                    profile.skills.add(skill)

                        # Education - try to extract from parsed education data
                        if parsed_data.get('education') and not profile.education:
                            profile.education = ", ".join(parsed_data['education'])

                        # Update User model with extracted data
                        if profile.full_name:
                            names = profile.full_name.split(' ', 1)
                            request.user.first_name = names[0]
                            request.user.last_name = names[1] if len(names) > 1 else ''

                        if profile.email:
                            request.user.email = profile.email

                        request.user.save()

                        messages.success(request, 'Resume uploaded and data extracted successfully!')

                    except Exception as e:
                        messages.warning(request, f'Resume uploaded but parsing failed: {str(e)}')

                # Handle manual skills input (comma separated)
                if 'skills' in request.POST and request.POST['skills']:
                    skill_names = [name.strip() for name in request.POST['skills'].split(',') if name.strip()]
                    if skill_names:
                        # Clear existing skills and add new ones
                        profile.skills.clear()
                        for skill_name in skill_names:
                            skill, _ = Skill.objects.get_or_create(name=skill_name)
                            profile.skills.add(skill)

                # Handle certifications input
                if 'certifications' in request.POST and request.POST['certifications']:
                    cert_names = [name.strip() for name in request.POST['certifications'].split(',') if name.strip()]
                    if cert_names:
                        # Clear existing certifications and add new ones
                        profile.certifications.all().delete()
                        for cert_name in cert_names:
                            Certification.objects.create(
                                name=cert_name,
                                user_profile=profile
                            )

                # Handle certification file uploads
                if 'cert_files' in request.FILES:
                    for cert_file in request.FILES.getlist('cert_files'):
                        Certification.objects.create(
                            name=f"Certification Document",
                            certificate_file=cert_file,
                            user_profile=profile
                        )

                # Build education string from individual fields
                education_parts = []
                if profile.school_name:
                    part = f"School: {profile.school_name}"
                    if profile.school_cgpa:
                        part += f" (CGPA: {profile.school_cgpa})"
                    education_parts.append(part)

                if profile.intermediate_name:
                    part = f"Intermediate: {profile.intermediate_name}"
                    if profile.inter_cgpa:
                        part += f" (CGPA: {profile.inter_cgpa})"
                    education_parts.append(part)

                if profile.degree_name:
                    part = f"Degree: {profile.degree_name}"
                    if profile.degree_cgpa:
                        part += f" (CGPA: {profile.degree_cgpa})"
                    education_parts.append(part)

                if education_parts:
                    profile.education = "\n".join(education_parts)

                profile.save()
                messages.success(request, 'Profile updated successfully!')
                return redirect('profile')

            except Exception as e:
                messages.error(request, f'Error saving profile: {str(e)}')
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        # Initialize form with existing data
        initial_data = {
            'full_name': profile.full_name or request.user.get_full_name(),
            'email': profile.email or request.user.email,
        }
        form = UserProfileForm(instance=profile, initial=initial_data)

    context = {
        'form': form,
        'profile': profile,
        'user': request.user,
    }
    return render(request, 'registration/profile.html', context)

def job_list(request):
    form = JobSearchForm(request.GET or None)
    jobs = Job.objects.filter(is_active=True).order_by('-posted_date')

    if form.is_valid():
        search = form.cleaned_data.get('search')
        location = form.cleaned_data.get('location')
        job_type = form.cleaned_data.get('job_type')
        experience_level = form.cleaned_data.get('experience_level')

        if search:
            jobs = jobs.filter(title__icontains=search)
        if location:
            jobs = jobs.filter(location__icontains=location)
        if job_type:
            jobs = jobs.filter(job_type=job_type)
        if experience_level:
            jobs = jobs.filter(experience_level__icontains=experience_level)

    return render(request, 'jobs/job_list.html', {'jobs': jobs, 'form': form})


def job_detail(request, jobid):
    job = get_object_or_404(Job, jobid=jobid)
    similar_jobs = Job.objects.filter(
        required_skills__in=job.required_skills.all()
    ).exclude(jobid=job.jobid).distinct()[:3]

    match_score = None
    if request.user.is_authenticated:
        try:
            user_profile = UserProfile.objects.get(user=request.user)
            if user_profile.skills.exists():
                recommender = JobRecommender(request.user)
                match_score = recommender.calculate_job_match_score(
                    job,
                    set(user_profile.skills.all())
                )
        except UserProfile.DoesNotExist:
            pass

    return render(request, 'jobs/job_detail.html', {
        'job': job,
        'similar_jobs': similar_jobs,
        'match_score': match_score
    })


@login_required
def recommended_jobs(request):
    recommender = JobRecommender(request.user)
    recommended_jobs = recommender.get_recommendations(limit=20)
    return render(request, 'jobs/recommended_jobs.html', {'recommended_jobs': recommended_jobs})