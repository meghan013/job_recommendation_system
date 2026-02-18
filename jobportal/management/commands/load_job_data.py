# jobportal/management/commands/load_jobs.py
import csv
from django.core.management.base import BaseCommand
from jobportal.models import Job, Skill
import uuid


class Command(BaseCommand):
    help = "Delete all jobs and reload from CSV with skills linked"

    def add_arguments(self, parser):
        parser.add_argument('csv_file', type=str, help='Path to the CSV file')

    def handle(self, *args, **kwargs):
        csv_file = kwargs['csv_file']

        self.stdout.write("Deleting all jobs...")
        Job.objects.all().delete()

        self.stdout.write(f"Loading jobs from {csv_file}...")
        jobs_created = 0

        try:
            with open(csv_file, newline='', encoding='utf-8') as file:
                reader = csv.DictReader(file)
                for row in reader:
                    try:
                        # Create unique jobid if not provided or invalid
                        jobid = row.get('jobid', str(uuid.uuid4()))
                        if not jobid or jobid == '':
                            jobid = str(uuid.uuid4())

                        # Create job with proper field mapping
                        job = Job.objects.create(
                            jobid=jobid,
                            title=row.get('title', 'Untitled Job'),
                            company=row.get('company', 'Unknown Company'),
                            location=row.get('location', 'Not Specified'),
                            job_type=row.get('job_type', 'FT'),
                            description=row.get('description', 'No description provided.'),
                            experience_level=row.get('experience_level', ''),
                            salary=row.get('salary', ''),
                            is_active=row.get('is_active', 'true').lower() in ['true', '1', 'yes']
                        )

                        # Link skills
                        skills_str = row.get('required_skills', '')
                        if skills_str:
                            skills = [s.strip() for s in skills_str.split(',') if s.strip()]
                            for skill_name in skills:
                                skill, created = Skill.objects.get_or_create(name=skill_name)
                                job.required_skills.add(skill)

                        jobs_created += 1

                        if jobs_created % 10 == 0:
                            self.stdout.write(f"Created {jobs_created} jobs...")

                    except Exception as e:
                        self.stdout.write(
                            self.style.ERROR(f"Error creating job from row: {e}")
                        )

        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f"Error reading CSV file: {e}")
            )
            return

        self.stdout.write(
            self.style.SUCCESS(f"Successfully loaded {jobs_created} jobs!")
        )