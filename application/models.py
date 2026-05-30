from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone

# ==========================================
# ABSTRACT BASE MODELS
# ==========================================
class TimeStampedModel(models.Model):
    """
    An abstract base class model that provides self-updating
    'created_at' and 'updated_at' fields.
    Crucial for auditing and tracking data modifications in enterprise systems.
    """
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


# ==========================================
# VOTER MODEL
# ==========================================
class Voter(TimeStampedModel):
    """
    INTERVIEW NOTE (Architecture Choice):
    We use a `OneToOneField` linking to Django's built-in `User` model rather than 
    putting voter data directly into a custom user model. This strictly separates 
    Authentication (passwords, sessions) from Business Domain Data (age, address).
    """
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='voter_profile')
    age = models.PositiveIntegerField()
    address = models.TextField()
    mobile = models.CharField(max_length=15)

    def __str__(self):
        return self.user.username


# ==========================================
# ELECTION MODEL
# ==========================================
class Election(TimeStampedModel):
    name = models.CharField(max_length=255)
    
    # State Management for real-world elections
    start_date = models.DateTimeField(null=True, blank=True)
    end_date = models.DateTimeField(null=True, blank=True)
    is_active = models.BooleanField(default=False)
    
    # Legacy field kept temporarily for backward compatibility
    date = models.DateField(null=True, blank=True)

    def __str__(self):
        status = "Active" if self.is_active else "Inactive"
        return f"{self.name} ({status})"


# ==========================================
# PARTY MODEL
# ==========================================
class Party(TimeStampedModel):
    name = models.CharField(max_length=255)

    class Meta:
        verbose_name_plural = "Parties"

    def __str__(self):
        return self.name


# ==========================================
# CANDIDATE MODEL
# ==========================================
class Candidate(TimeStampedModel):
    election = models.ForeignKey(Election, on_delete=models.CASCADE, related_name='candidates')
    party = models.ForeignKey(Party, on_delete=models.CASCADE, related_name='candidates')
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='candidate_profile')
    
    age = models.PositiveIntegerField()
    address = models.TextField()
    mobile = models.CharField(max_length=15)

    def __str__(self):
        return f"{self.user.first_name} ({self.party.name})"


# ==========================================
# VOTE MODEL
# ==========================================
class Vote(TimeStampedModel):
    """
    INTERVIEW NOTE (Security & Integrity):
    This model mathematically prevents double-voting at the database level.
    By enforcing a `unique_together` constraint on `(election, voter)`, we guarantee 
    that even if two POST requests hit the server at the exact same millisecond, 
    the database engine (SQLite/PostgreSQL) will throw an IntegrityError on the second insert, 
    preventing race conditions.
    """
    election = models.ForeignKey(Election, on_delete=models.CASCADE, related_name='votes')
    candidate = models.ForeignKey(Candidate, on_delete=models.CASCADE, related_name='votes')
    voter = models.ForeignKey(Voter, on_delete=models.CASCADE, related_name='votes')

    class Meta:
        # CRITICAL SECURITY: Database-level race condition prevention.
        unique_together = ('election', 'voter')
        indexes = [
            models.Index(fields=['election', 'candidate']),
        ]

    def __str__(self):
        return f"{self.voter.user.username} voted for {self.candidate.user.first_name}"

