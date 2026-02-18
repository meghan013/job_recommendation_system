from django.urls import path
from . import views
from django.contrib.auth import views as auth_views
from django.contrib.auth.views import LogoutView
urlpatterns = [
    path('', views.home, name='home'),
    path('register/', views.register, name='register'),
    path('login/', auth_views.LoginView.as_view(template_name='registration/login.html'), name='login'),
path('logout/', auth_views.LogoutView.as_view(), name='logout'),


    path('profile/', views.profile, name='profile'),
    path('jobs/', views.job_list, name='job_list'),
    path('jobs/<str:jobid>/', views.job_detail, name='job_detail'),
    path('recommended-jobs/', views.recommended_jobs, name='recommended_jobs'),
]