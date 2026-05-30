from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth.models import User
from application.models import Voter, Party, Candidate, Election, Vote
from django.db import IntegrityError

class AuthenticationAndRBACIntegrationTests(TestCase):
    def setUp(self):
        self.client = Client()
        # Create a standard voter user
        self.standard_user = User.objects.create_user(
            username='voter1', password='securepassword123', email='voter1@test.com'
        )
        self.voter_profile = Voter.objects.create(
            user=self.standard_user, age=25, address='123 Test St', mobile='1234567890'
        )
        
        # Create an admin user
        self.admin_user = User.objects.create_superuser(
            username='admin1', password='adminpassword123', email='admin@test.com'
        )

    def test_standard_user_cannot_access_admin_routes(self):
        """Test that RBAC strictly prevents non-admins from hitting restricted views."""
        # Log in as a standard voter
        self.client.login(username='voter1', password='securepassword123')
        
        # Attempt to access the add_election view (admin only)
        response = self.client.get(reverse('add_election'))
        
        # Should be redirected to login because @user_passes_test(is_admin) intercepted it
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.url.startswith(reverse('login')))

    def test_admin_user_can_access_admin_routes(self):
        """Test that authorized admins can access restricted views."""
        self.client.login(username='admin1', password='adminpassword123')
        response = self.client.get(reverse('add_election'))
        self.assertEqual(response.status_code, 200)

class VotingTransactionIntegrationTests(TestCase):
    def setUp(self):
        self.client = Client()
        
        # 1. Setup Admin & Data
        self.admin = User.objects.create_superuser(username='admin', password='password')
        self.election = Election.objects.create(name='2026 Presidential', is_active=True)
        self.party = Party.objects.create(name='Test Party')
        
        # 2. Setup Candidate
        self.candidate_user = User.objects.create_user(username='candidate1', password='pwd')
        self.candidate = Candidate.objects.create(
            user=self.candidate_user, party=self.party, election=self.election,
            age=40, address='HQ', mobile='999999999'
        )
        
        # 3. Setup Voter
        self.voter_user = User.objects.create_user(username='voter2', password='pwd')
        self.voter = Voter.objects.create(
            user=self.voter_user, age=30, address='Voter Lane', mobile='888888888'
        )

    def test_successful_vote_transaction(self):
        """Test that a valid user can successfully cast exactly one vote."""
        self.client.login(username='voter2', password='pwd')
        
        # Post vote payload
        response = self.client.post(reverse('vote_made'), {
            'election_id': self.election.id,
            'candidatename_id': self.candidate.id
        })
        
        # Check redirect to elections list
        self.assertRedirects(response, reverse('elections'))
        
        # Verify the database explicitly recorded the vote
        self.assertEqual(Vote.objects.count(), 1)
        vote = Vote.objects.first()
        self.assertEqual(vote.voter, self.voter)
        self.assertEqual(vote.candidate, self.candidate)

    def test_duplicate_vote_prevention_integrity_error(self):
        """Test that the system gracefully handles and prevents a duplicate vote via DB constraints."""
        self.client.login(username='voter2', password='pwd')
        
        # Cast the first legitimate vote
        Vote.objects.create(election=self.election, candidate=self.candidate, voter=self.voter)
        self.assertEqual(Vote.objects.count(), 1)
        
        # Attempt to cast a second vote through the view
        # The view uses transaction.atomic() and catches IntegrityError silently
        response = self.client.post(reverse('vote_made'), {
            'election_id': self.election.id,
            'candidatename_id': self.candidate.id
        })
        
        # Verify the database STILL only has 1 vote (constraint blocked it)
        self.assertEqual(Vote.objects.count(), 1)
        
        # Verify redirect
        self.assertRedirects(response, reverse('elections'))
        
        # In a real system, we would also verify the error message in the session/context
