from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('admin-login', views.Admin_login_view, name='admin_login'),
    path('register', views.register, name='register'),
    path('login', views.login_view, name='login'),
    path('candidate-login', views.login_view, name='candidatelogin'),
    path('logout', views.logout_view, name='logout'),
    path('voter-registration', views.voter_registration, name='voter_registration'),
    path('candidate-registration', views.candidate_registration, name='candidate_registration'),
    path('add-party/', views.add_party, name='add_party'),
    path('add-election/', views.add_election, name='add_election'),
    path('elections', views.elections, name='elections'),
    path('cast-vote/<int:pk>/', views.cast_vote_made, name='cast_vote'),
    path('vote-made', views.vote_made, name='vote_made'),
    path('results/<int:pk>/', views.result, name='results'),
    path('view-election', views.view_result, name='view_result'),
    path('view-candidates/', views.view_candidates, name='view_candidates'),
]
