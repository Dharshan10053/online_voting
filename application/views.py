from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.models import User
from django.contrib import messages
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required, user_passes_test
from django.db import IntegrityError, transaction
from django.db.models import Count
from django.utils import timezone
import logging

from .models import Voter, Party, Candidate, Election, Vote
from .forms import UserRegistrationForm, VoterProfileForm, CandidateProfileForm

# Configure a basic logger for demonstration of enterprise logging practices
logger = logging.getLogger(__name__)

# ==========================================
# UTILITY & DECORATORS
# ==========================================
def is_admin(user):
    return user.is_superuser or user.is_staff

# ==========================================
# PUBLIC VIEWS
# ==========================================
def home(request):
    return render(request, 'home.html')

def register(request):
    if request.method == 'POST':
        form = UserRegistrationForm(request.POST)
        if form.is_valid():
            try:
                # Extract securely validated data
                username = form.cleaned_data.get('username')
                password = form.cleaned_data.get('password')
                email = form.cleaned_data.get('email')
                first_name = form.cleaned_data.get('first_name')
                
                # create_user securely hashes the password
                user = User.objects.create_user(
                    username=username,
                    password=password,
                    email=email,
                    first_name=first_name
                )
                logger.info(f"New user registered: {username}")
                messages.success(request, 'Account created successfully! Please login.')
                return redirect('login')
            except Exception as e:
                logger.error(f"Error during registration: {str(e)}", exc_info=True)
                messages.error(request, "An unexpected error occurred. Please try again.")
    else:
        form = UserRegistrationForm()
        
    return render(request, 'register.html', {'form': form})

def login_view(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        
        # authenticate() safely verifies the hashed password
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            logger.info(f"User logged in: {username}")
            messages.success(request, f'Welcome back, {user.username}!')
            return redirect('home')  
        else:
            logger.warning(f"Failed login attempt for username: {username}")
            messages.error(request, 'Invalid username or password.')
            return redirect('login')
    return render(request, 'login.html')

def Admin_login_view(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        
        user = authenticate(request, username=username, password=password)
        
        if user is not None and is_admin(user):
            login(request, user)
            logger.info(f"Admin logged in: {username}")
            messages.success(request, 'Admin login successful.')
            return redirect('home') 
        else:
            logger.warning(f"Failed admin login attempt for username: {username}")
            messages.error(request, 'Invalid admin credentials or unauthorized access.')
            return redirect('admin_login')
    return render(request, 'login.html', {'is_admin_login': True})

def logout_view(request):
    logger.info(f"User logged out: {request.user.username}")
    logout(request)
    messages.info(request, 'You have successfully logged out.')
    return redirect('home')

# ==========================================
# REGISTRATION VIEWS
# ==========================================
def voter_registration(request):
    if request.method == "POST":
        user_form = UserRegistrationForm(request.POST)
        profile_form = VoterProfileForm(request.POST)
        
        if user_form.is_valid() and profile_form.is_valid():
            try:
                # Use atomic transaction to ensure both user and profile are saved together
                with transaction.atomic():
                    user = User.objects.create_user(
                        username=user_form.cleaned_data['username'],
                        password=user_form.cleaned_data['password'],
                        email=user_form.cleaned_data['email'],
                        first_name=user_form.cleaned_data['first_name']
                    )
                    voter_profile = profile_form.save(commit=False)
                    voter_profile.user = user
                    voter_profile.save()
                    
                logger.info(f"Voter profile created for: {user.username}")
                messages.success(request, 'Voter registered successfully!')
                return redirect('voter_registration')
            except IntegrityError as e:
                logger.error(f"Database integrity error during voter registration: {str(e)}")
                messages.error(request, "A database error occurred. The username may already be in use.")
            except Exception as e:
                logger.error(f"Unexpected error during voter registration: {str(e)}", exc_info=True)
                messages.error(request, "An unexpected error occurred.")
    else:
        user_form = UserRegistrationForm()
        profile_form = VoterProfileForm()
        
    return render(request, 'voterregister.html', {
        'user_form': user_form,
        'profile_form': profile_form
    })

@user_passes_test(is_admin)
def candidate_registration(request):
    if request.method == "POST":
        user_form = UserRegistrationForm(request.POST)
        profile_form = CandidateProfileForm(request.POST)
        
        if user_form.is_valid() and profile_form.is_valid():
            try:
                with transaction.atomic():
                    # SECURED: Create user with hashed password and staff status
                    user = User.objects.create_user(
                        username=user_form.cleaned_data['username'],
                        password=user_form.cleaned_data['password'],
                        email=user_form.cleaned_data['email'],
                        first_name=user_form.cleaned_data['first_name'],
                        is_staff=True
                    )
                    candidate_profile = profile_form.save(commit=False)
                    candidate_profile.user = user
                    candidate_profile.save()
                    
                logger.info(f"Candidate profile created for: {user.username}")
                messages.success(request, 'Candidate registered successfully!')
                return redirect('candidate_registration')
            except Exception as e:
                logger.error(f"Error during candidate registration: {str(e)}", exc_info=True)
                messages.error(request, "An unexpected error occurred while registering the candidate.")
    else:
        user_form = UserRegistrationForm()
        profile_form = CandidateProfileForm()
        
    return render(request, "candidateregistration.html", {
        'user_form': user_form,
        'profile_form': profile_form
    })

# ==========================================
# ADMIN MANAGEMENT VIEWS
# ==========================================
@user_passes_test(is_admin)
def voter_list(request):
    voters = Voter.objects.select_related('user').all()
    return render(request, "voter_list.html", {"voters": voters})

@user_passes_test(is_admin)
def add_party(request):
    if request.method == "POST":
        name = request.POST.get("name")
        if name:
            Party.objects.create(name=name)
            logger.info(f"New party added: {name}")
            messages.success(request, 'Party added successfully!')
            return redirect("add_party")  
    return render(request, "addparty.html")

@user_passes_test(is_admin)
def add_election(request):
    if request.method == "POST":
        name = request.POST.get("name")
        start_date = request.POST.get("start_date")
        end_date = request.POST.get("end_date")
        
        if name:
            Election.objects.create(
                name=name, 
                start_date=start_date if start_date else None,
                end_date=end_date if end_date else None,
                is_active=True
            )
            logger.info(f"New election added: {name}")
            messages.success(request, 'Election added successfully!')
            return redirect("add_election") 
    return render(request, "addelection.html")

# ==========================================
# VOTING FLOW
# ==========================================
@login_required
def elections(request):
    active_elections = Election.objects.filter(is_active=True).order_by('-created_at')
    return render(request, 'select_election.html', {'elections': active_elections})

@login_required
def cast_vote_made(request, pk):
    election = get_object_or_404(Election, id=pk, is_active=True)
    # Optimized query to avoid N+1 issues
    candidates = Candidate.objects.filter(election=election).select_related('user', 'party')
    return render(request, "candidatelist.html", {"candidates": candidates, "election": election})

@login_required
def vote_made(request):
    """
    INTERVIEW NOTE (Concurrency & Transactions):
    This is the most critical view in the system. It handles the actual casting of a vote.
    We use `transaction.atomic()` to ensure that the vote insert is treated as an all-or-nothing operation.
    If the database detects a duplicate vote via `unique_together` on the Vote model, it throws an `IntegrityError`.
    The atomic block catches this safely, instantly rolling back any partial data, ensuring zero database corruption.
    We also use `select_for_update()` to place an exclusive lock on the Election row, preventing an admin from 
    closing the election at the exact millisecond a user casts a vote.
    """
    if request.method == "POST":
        candidate_id = request.POST.get("candidatename_id")
        election_id = request.POST.get("election_id")
        
        try:
            voter_instance = request.user.voter_profile
        except Voter.DoesNotExist:
            logger.warning(f"Non-voter user attempted to vote: {request.user.username}")
            messages.error(request, "Only registered voters can cast a vote.")
            return redirect("home")
            
        # SECURED: Atomic transaction prevents race conditions
        try:
            with transaction.atomic():
                # select_for_update() locks the Election row for the duration of this transaction.
                # This guarantees that if an admin is concurrently deactivating the election,
                # this transaction will wait, and if deactivated, it will raise 404 cleanly.
                # It prevents the race condition of voting exactly when an election closes.
                election = get_object_or_404(
                    Election.objects.select_for_update(),
                    id=election_id,
                    is_active=True
                )
                selected_candidate = get_object_or_404(Candidate, id=candidate_id)
                
                Vote.objects.create(
                    election=election,
                    candidate=selected_candidate,
                    voter=voter_instance
                )
            
            logger.info(f"Vote successfully cast by {request.user.username} for election ID: {election_id}")
            messages.success(request, 'Successfully Casted Your Vote!')
            
        except IntegrityError:
            # DB-level unique_together constraint triggers this if user already voted
            logger.warning(f"Double voting attempt blocked for {request.user.username} in election ID: {election_id}")
            messages.error(request, 'You have already cast your vote for this election.')
        except Exception as e:
            logger.error(f"Unexpected error during voting process: {str(e)}", exc_info=True)
            messages.error(request, 'An unexpected error occurred while casting your vote. Please try again.')
            
        return redirect("elections")
    
    return redirect("home")

# ==========================================
# RESULT VIEWS
# ==========================================
def view_result(request):
    elections = Election.objects.all().order_by('-created_at')
    return render(request, 'view_election.html', {'elections': elections})

def result(request, pk):
    """
    INTERVIEW NOTE (ORM Optimization):
    Instead of fetching all votes and counting them in a Python `for` loop (which creates a severe N+1 query problem),
    we use Django's `annotate()` framework. This translates the request into an SQL `GROUP BY` clause, forcing the 
    database engine itself to aggregate the vote counts efficiently in milliseconds before sending the data back to Python.
    """
    election = get_object_or_404(Election, id=pk)
    
    # Optimized aggregation using Django ORM
    results_qs = Vote.objects.filter(election=election).values("candidate").annotate(vote_count=Count("id")).order_by('-vote_count')
    
    # Map candidate IDs back to actual objects securely without N+1 loops
    candidate_ids = [r['candidate'] for r in results_qs]
    candidates_dict = {c.id: c for c in Candidate.objects.filter(id__in=candidate_ids).select_related('user', 'party')}
    
    results = [
        {
            "candidate": candidates_dict[r["candidate"]],
            "vote_count": r["vote_count"]
        } for r in results_qs
    ]
    
    return render(request, "votecount.html", {"results": results, "election": election})

@user_passes_test(is_admin)
def view_candidates(request):
    candidates = Candidate.objects.select_related('user', 'party', 'election').all()
    return render(request, 'view_candidates.html', {'candidates': candidates})