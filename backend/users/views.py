from collections.abc import Mapping
from datetime import timedelta

# Django authentication and date utilities
from django.contrib.auth import authenticate
from django.utils import timezone

# Django REST Framework imports
from rest_framework import status
from rest_framework.authentication import TokenAuthentication
from rest_framework.authtoken.models import Token
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

# Import project models and serializers
from .models import Habit
from .serializers import RegisterSerializer, ProfileSerializer, HabitSerializer


# Handles user registration
class RegisterView(APIView):

    # Create a new user account
    def post(self, request):
        serializer = RegisterSerializer(data=request.data)

        if serializer.is_valid():
            serializer.save()
            return Response(
                {'message': 'User registered successfully'},
                status=status.HTTP_201_CREATED
            )

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


# Handles user login and token generation
class LoginView(APIView):

    # Authenticate the user and return an authentication token
    def post(self, request):
        if not isinstance(request.data, Mapping):
            return Response({'error': 'Invalid credentials'}, status=status.HTTP_401_UNAUTHORIZED)

        username = request.data.get('username')
        password = request.data.get('password')

        if not isinstance(username, str) or not isinstance(password, str):
            return Response({'error': 'Invalid credentials'}, status=status.HTTP_401_UNAUTHORIZED)

        user = authenticate(request=request, username=username, password=password)

        if user:
            # Create a token if one does not already exist
            token, _ = Token.objects.get_or_create(user=user)

            return Response(
                {'token': token.key},
                status=status.HTTP_200_OK
            )

        return Response(
            {'error': 'Invalid credentials'},
            status=status.HTTP_401_UNAUTHORIZED
        )


# Handles retrieving and updating the logged-in user's profile
class ProfileView(APIView):

    # Require authentication
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]

    # Return the logged-in user's profile information
    def get(self, request):
        serializer = ProfileSerializer(request.user)

        return Response(
            serializer.data,
            status=status.HTTP_200_OK
        )

    # Update the logged-in user's profile information
    def put(self, request):
        serializer = ProfileSerializer(
            request.user,
            data=request.data,
            partial=True
        )

        if serializer.is_valid():
            serializer.save()

            return Response(
                {
                    'message': 'Profile updated successfully',
                    'user': serializer.data
                },
                status=status.HTTP_200_OK
            )

        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )


# Handles retrieving and creating habits
class HabitListCreateView(APIView):

    # Require the user to be authenticated
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]

    # Return all active habits for the logged-in user
    def get(self, request):
        habits = Habit.objects.filter(user=request.user, active=True)
        serializer = HabitSerializer(habits, many=True, context={'today': timezone.localdate()})
        return Response(serializer.data)

    def post(self, request):
        serializer = HabitSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        if Habit.objects.filter(
            user=request.user, title__iexact=serializer.validated_data['title'], active=True
        ).exists():
            return Response(
                {'error': 'You already have this habit'},
                status=status.HTTP_400_BAD_REQUEST
            )

        serializer.save(user=request.user)
        return Response(serializer.data, status=status.HTTP_201_CREATED)


# Handles completing and undoing habits
class HabitCompleteView(APIView):

    # Require authentication
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]

    # Update the completion status of a habit
    def post(self, request, habit_id):

        completed = request.data.get('completed') if isinstance(request.data, Mapping) else None
        if not isinstance(completed, bool):
            return Response(
                {'error': 'Completed must be true or false'},
                status=status.HTTP_400_BAD_REQUEST
            )

        requested_day = timezone.localdate()
        owned_habit = Habit.objects.filter(pk=habit_id, user=request.user, active=True)
        while True:
            habit = owned_habit.first()
            if habit is None:
                return Response({'error': 'Habit not found'}, status=status.HTTP_404_NOT_FOUND)

            # A read or retry can cross midnight. Never apply an older date to a newer snapshot.
            today = timezone.localdate()
            done_today, last_date, streak = habit.completion_state(today)
            if done_today == completed:
                break
            if today != requested_day:
                return Response(
                    {'error': 'The day changed. Reload your habits and try again.'},
                    status=status.HTTP_409_CONFLICT
                )

            yesterday = today - timedelta(days=1)
            if completed:
                changes = {
                    'completed': True,
                    'last_completed_date': today,
                    'streak': streak + 1 if last_date == yesterday else 1,
                }
            else:
                previous_streak = max(0, streak - 1)
                changes = {
                    'completed': False,
                    'last_completed_date': yesterday if previous_streak else None,
                    'streak': previous_streak,
                }

            # Apply the transition only if the completion fields we read are still current.
            # A simultaneous request then retries with the latest values rather than incrementing twice.
            if owned_habit.filter(
                completed=habit.completed, last_completed_date=habit.last_completed_date, streak=habit.streak
            ).update(**changes):
                for field, value in changes.items():
                    setattr(habit, field, value)
                break

        return Response(HabitSerializer(habit, context={'today': today}).data)


# Handles updating a habit's title and description
class HabitUpdateView(APIView):

    # Require authentication
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]

    # Update the title and/or description of a habit
    def put(self, request, habit_id):

        try:
            habit = Habit.objects.get(
                id=habit_id,
                user=request.user,
                active=True
            )

        except Habit.DoesNotExist:
            return Response(
                {'error': 'Habit not found'},
                status=status.HTTP_404_NOT_FOUND
            )

        serializer = HabitSerializer(habit, data=request.data)
        serializer.is_valid(raise_exception=True)

        if Habit.objects.filter(
            user=request.user, title__iexact=serializer.validated_data['title'], active=True
        ).exclude(id=habit_id).exists():
            return Response(
                {'error': 'You already have this habit'},
                status=status.HTTP_400_BAD_REQUEST
            )

        serializer.save()
        return Response(serializer.data)


# Handles soft deletion of habits
class HabitDeleteView(APIView):

    # Require authentication
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]

    # Mark a habit as inactive instead of permanently deleting it
    def delete(self, request, habit_id):

        try:
            habit = Habit.objects.get(
                id=habit_id,
                user=request.user,
                active=True
            )

        except Habit.DoesNotExist:
            return Response(
                {'error': 'Habit not found'},
                status=status.HTTP_404_NOT_FOUND
            )

        # Soft delete the habit
        habit.active = False
        habit.save(update_fields=['active'])

        return Response(
            {'message': 'Habit removed successfully'},
            status=status.HTTP_200_OK
        )
