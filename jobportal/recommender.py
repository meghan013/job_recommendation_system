# jobportal/recommender.py
from .models import Job, UserProfile, Skill
from django.db.models import Q
from collections import defaultdict
import math
import re


class JobRecommender:
    def __init__(self, user):
        self.user = user
        try:
            self.user_profile = UserProfile.objects.get(user=user)
        except UserProfile.DoesNotExist:
            self.user_profile = None

    def get_recommendations(self, limit=10):
        if not self.user_profile or not self.user_profile.skills.exists():
            # Return recent jobs if no profile or skills
            jobs = Job.objects.filter(is_active=True).order_by('-posted_date')[:limit]
            return [{'job': job, 'score': 0, 'matched_skills': [], 'missing_skills': []} for job in jobs]

        user_skills = set(self.user_profile.skills.all())
        preferred_job_types = self.get_preferred_job_types()
        preferred_locations = self.get_preferred_locations()

        # Get all active jobs
        jobs = Job.objects.filter(is_active=True)

        # Filter by preferences if they exist
        if preferred_job_types:
            jobs = jobs.filter(job_type__in=preferred_job_types)

        if preferred_locations:
            location_query = Q()
            for loc in preferred_locations:
                location_query |= Q(location__icontains=loc.strip())
            jobs = jobs.filter(location_query)

        # Score each job based on skill match and other factors
        scored_jobs = []
        for job in jobs:
            score = self.calculate_job_match_score(job, user_skills)
            matched_skills = self.get_matched_skills(job, user_skills)
            missing_skills = self.get_missing_skills(job, user_skills)

            scored_jobs.append({
                'job': job,
                'score': score,
                'matched_skills': matched_skills,
                'missing_skills': missing_skills
            })

        # Sort by score descending
        scored_jobs.sort(key=lambda x: x['score'], reverse=True)

        return scored_jobs[:limit]

    def calculate_job_match_score(self, job, user_skills):
        job_skills = set(job.required_skills.all())

        if not job_skills:
            return 20  # Base score for jobs without specific skills

        # Skill match component (70% weight)
        matched_skills = user_skills.intersection(job_skills)
        skill_match_ratio = len(matched_skills) / len(job_skills) if job_skills else 0
        skill_score = skill_match_ratio * 70

        # Experience match component (15% weight)
        experience_score = 0
        if hasattr(self.user_profile, 'experience') and self.user_profile.experience:
            required_exp = self.extract_years_from_experience(job.experience_level)
            if required_exp:
                user_exp = self.user_profile.experience
                if user_exp >= required_exp:
                    experience_score = 15
                elif user_exp > 0:
                    experience_score = 10 * (user_exp / required_exp)

        # Job type preference (10% weight)
        type_score = 0
        preferred_types = self.get_preferred_job_types()
        if not preferred_types or job.job_type in preferred_types:
            type_score = 10

        # Location preference (5% weight)
        location_score = 0
        preferred_locations = self.get_preferred_locations()
        if preferred_locations:
            job_location = job.location.lower()
            if any(loc.strip().lower() in job_location for loc in preferred_locations):
                location_score = 5
        else:
            location_score = 5  # If no preference, give full score

        total_score = skill_score + experience_score + type_score + location_score
        return min(100, math.ceil(total_score))  # Cap at 100

    def get_matched_skills(self, job, user_skills):
        job_skills = set(job.required_skills.all())
        return list(user_skills.intersection(job_skills))

    def get_missing_skills(self, job, user_skills):
        job_skills = set(job.required_skills.all())
        return list(job_skills.difference(user_skills))

    def extract_years_from_experience(self, experience_str):
        if not experience_str:
            return 0

        # Common patterns like "5+ years", "3-5 years", "0-2 years", etc.
        patterns = [
            r'(\d+)\+?\s*years?',
            r'(\d+)-\d+\s*years?',
            r'(\d+)\s*to\s*\d+\s*years?'
        ]

        for pattern in patterns:
            match = re.search(pattern, experience_str, re.IGNORECASE)
            if match:
                return int(match.group(1))

        # Check for entry level, fresher, etc.
        if re.search(r'\b(entry|fresher|fresh|graduate|0)\b', experience_str, re.IGNORECASE):
            return 0

        return 0

    def get_preferred_job_types(self):
        if not self.user_profile or not self.user_profile.preferred_job_types:
            return []
        return [t.strip() for t in self.user_profile.preferred_job_types.split(',') if t.strip()]

    def get_preferred_locations(self):
        if not self.user_profile or not self.user_profile.preferred_locations:
            return []
        return [loc.strip() for loc in self.user_profile.preferred_locations.split(',') if loc.strip()]