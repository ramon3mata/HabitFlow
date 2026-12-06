from datetime import timedelta

# Import Django's built-in model classes
from django.db import models

# Import Django's built-in User model
from django.contrib.auth.models import User


# Model representing a habit that belongs to a specific user
class Habit(models.Model):

    # User who owns this habit
    # If the user is deleted, all of their habits are deleted as well.
    user = models.ForeignKey(User, on_delete=models.CASCADE)

    # Name of the habit
    title = models.CharField(max_length=100)

    # Optional description providing additional details
    description = models.TextField(blank=True)

    # Stored completion flag; use completion_state() for today's status.
    completed = models.BooleanField(default=False)

    # Stores the last date the habit was completed
    # Used for daily rollover and streak calculations
    last_completed_date = models.DateField(
        null=True,
        blank=True
    )

    # Tracks the user's current consecutive completion streak
    streak = models.PositiveIntegerField(default=0)

    # Soft delete flag
    # False means the habit is hidden instead of permanently deleted
    active = models.BooleanField(default=True)

    # Automatically stores when the habit was created
    created_at = models.DateTimeField(auto_now_add=True)

    def completion_state(self, today):
        """Return today's completion, most recent completion date, and active streak."""
        last_date = self.last_completed_date
        if not last_date or not self.streak:
            return False, None, 0

        # Older versions kept today's date after undoing today's completion.
        if last_date == today and not self.completed:
            last_date -= timedelta(days=1)

        if last_date < today - timedelta(days=1):
            return False, last_date, 0

        return self.completed and last_date == today, last_date, self.streak

    # Display the habit title when the object is printed
    def __str__(self):
        return self.title
