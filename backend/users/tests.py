from datetime import date, timedelta
from unittest.mock import patch

from django.contrib.auth.models import User
from django.db.models import QuerySet
from django.test import TestCase
from django.urls import reverse
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase

from .models import Habit


class UserModelTest(TestCase):

    def test_create_user(self):

        User.objects.create_user(
            username='Test User',
            email='testuser@email.com',
            password='password123'
        )

        saved_user = User.objects.get(username='Test User')
        self.assertEqual(saved_user.email, 'testuser@email.com')
        self.assertTrue(saved_user.check_password("password123"))


class AccountsAPITest(APITestCase):
    password = 'TestingPassword47'

    def register(self, **overrides):
        data = {'username': 'new-user', 'email': 'user@example.test', 'password': self.password}
        return self.client.post(reverse('register'), {**data, **overrides}, format='json')

    def login(self, password):
        return self.client.post(reverse('login'), {'username': 'new-user', 'password': password}, format='json')

    def test_register_login_and_read_own_profile(self):
        response = self.register()
        self.assertEqual(response.status_code, 201)
        self.assertNotIn('password', response.data)
        self.assertTrue(User.objects.get(username='new-user').check_password(self.password))
        self.assertEqual(self.register().status_code, 400)
        self.assertEqual(self.login('incorrect').status_code, 401)

        response = self.login(self.password)
        self.assertEqual(response.status_code, 200)
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {response.data['token']}")
        response = self.client.get(reverse('profile'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['email'], 'user@example.test')
        self.assertNotIn('password', response.data)

    def test_registration_requires_valid_email_and_password(self):
        response = self.client.post(reverse('register'), {'username': 'new-user', 'password': self.password})
        self.assertEqual(response.status_code, 400)
        self.assertIn('email', response.data)
        self.assertEqual(self.register(email='invalid').status_code, 400)
        self.assertEqual(self.register(password='weak').status_code, 400)
        self.assertFalse(User.objects.exists())

    def test_login_rejects_malformed_credentials(self):
        for data in (['not an object'], {'username': {}, 'password': self.password},
                     {'username': 'new-user', 'password': []}):
            with self.subTest(data=data):
                self.assertEqual(self.client.post(reverse('login'), data, format='json').status_code, 401)

    def test_unauthenticated_and_invalid_tokens_cannot_access_private_api(self):
        for header in (None, 'Token not-a-valid-token'):
            if header:
                self.client.credentials(HTTP_AUTHORIZATION=header)
            with self.subTest(header=header):
                self.assertEqual(self.client.get(reverse('profile')).status_code, 401)
                self.assertEqual(self.client.get(reverse('habits')).status_code, 401)
                for name, method in (('complete-habit', 'post'), ('update-habit', 'put'), ('delete-habit', 'delete')):
                    response = getattr(self.client, method)(reverse(name, args=[1]))
                    self.assertEqual(response.status_code, 401)

    def test_profile_password_update_requires_current_password(self):
        self.assertEqual(self.register().status_code, 201)
        other = User.objects.create_user('other-user', email='other@example.test')
        token = self.login(self.password).data['token']
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {token}')
        url = reverse('profile')
        new_password = 'AnotherTestingPassword93'

        self.assertEqual(self.client.put(url, {'new_password': new_password}).status_code, 400)
        self.assertEqual(self.client.put(url, {'new_password': new_password, 'current_password': 'wrong'}).status_code, 400)
        self.assertEqual(self.client.put(url, {'email': other.email}).status_code, 400)
        response = self.client.put(url, {
            'id': other.id, 'email': 'updated@example.test',
            'new_password': new_password, 'current_password': self.password,
        })
        self.assertEqual(response.status_code, 200)
        self.assertNotEqual(response.data['user']['id'], other.id)
        self.assertNotIn('new_password', response.data['user'])
        other.refresh_from_db()
        self.assertEqual(other.email, 'other@example.test')
        self.client.credentials()
        self.assertEqual(self.login(self.password).status_code, 401)
        self.assertEqual(self.login(new_password).status_code, 200)


class HabitsAPITest(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user('habit-owner')
        cls.other_user = User.objects.create_user('other-owner')
        cls.token = Token.objects.create(user=cls.user)
        cls.other_token = Token.objects.create(user=cls.other_user)

    def setUp(self):
        self.authenticate(self.token)
        self.habits_url = reverse('habits')
        self.today = date(2026, 1, 10)
        clock = patch('django.utils.timezone.localdate', side_effect=lambda: self.today)
        clock.start()
        self.addCleanup(clock.stop)

    def authenticate(self, token):
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {token.key}')

    def complete(self, habit, value=True):
        url = reverse('complete-habit', args=[habit.pk])
        return self.client.post(url, {'completed': value}, format='json')

    def assert_completion(self, response, completed, streak, last_date):
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['completed'], completed)
        self.assertEqual(response.data['streak'], streak)
        self.assertEqual(response.data['last_completed_date'], last_date.isoformat() if last_date else None)

    def test_create_list_edit_and_soft_delete_habit(self):
        response = self.client.post(self.habits_url, {
            'title': '  Read  ', 'description': 'Ten pages', 'streak': 99, 'completed': True,
            'active': False, 'user': self.other_user.pk,
        }, format='json')
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data['title'], 'Read')
        self.assertFalse(response.data['completed'])
        self.assertEqual(response.data['streak'], 0)
        habit = Habit.objects.get(pk=response.data['id'])
        self.assertEqual(habit.user, self.user)
        self.assertEqual(self.client.get(self.habits_url).data[0]['id'], habit.pk)
        self.assertEqual(self.client.post(self.habits_url, {'title': 'read'}, format='json').status_code, 400)

        update_url = reverse('update-habit', args=[habit.pk])
        response = self.client.put(update_url, {'title': '  Read a book  '}, format='json')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['title'], 'Read a book')
        self.assertEqual(response.data['description'], 'Ten pages')
        Habit.objects.create(user=self.user, title='Stretch')
        self.assertEqual(self.client.put(update_url, {'title': 'stretch'}, format='json').status_code, 400)

        delete_url = reverse('delete-habit', args=[habit.pk])
        self.assertEqual(self.client.delete(delete_url).status_code, 200)
        habit.refresh_from_db()
        self.assertFalse(habit.active)
        self.assertNotIn(habit.pk, [item['id'] for item in self.client.get(self.habits_url).data])
        self.assertEqual(self.client.delete(delete_url).status_code, 404)
        self.assertEqual(self.client.put(update_url, {'title': 'Hidden'}, format='json').status_code, 404)
        self.assertEqual(self.complete(habit).status_code, 404)
        self.assertEqual(self.client.post(self.habits_url, {'title': 'Read a book'}, format='json').status_code, 201)

    def test_invalid_titles_are_client_errors_on_create_and_edit(self):
        habit = Habit.objects.create(user=self.user, title='Read')
        update_url = reverse('update-habit', args=[habit.pk])
        for data in ({}, {'title': None}, {'title': {}}, {'title': 12}, {'title': '   '}, {'title': 'x' * 101}):
            with self.subTest(data=data):
                self.assertEqual(self.client.post(self.habits_url, data, format='json').status_code, 400)
                self.assertEqual(self.client.put(update_url, data, format='json').status_code, 400)
        habit.refresh_from_db()
        self.assertEqual(habit.title, 'Read')

    def test_another_user_cannot_list_or_change_an_owned_habit(self):
        habit = Habit.objects.create(user=self.user, title='Read')
        self.authenticate(self.other_token)
        self.assertEqual(self.client.get(self.habits_url).data, [])
        self.assertEqual(self.client.put(reverse('update-habit', args=[habit.pk]), {'title': 'Changed'}).status_code, 404)
        self.assertEqual(self.client.delete(reverse('delete-habit', args=[habit.pk])).status_code, 404)
        self.assertEqual(self.complete(habit).status_code, 404)
        self.assertEqual(self.client.post(self.habits_url, {'title': 'Read'}, format='json').status_code, 201)
        habit.refresh_from_db()
        self.assertTrue(habit.active)
        self.assertFalse(habit.completed)
        self.assertEqual(habit.title, 'Read')

    def test_completion_rejects_non_booleans(self):
        habit = Habit.objects.create(user=self.user, title='Read')
        for value in ('true', 1, None):
            with self.subTest(value=value):
                self.assertEqual(self.complete(habit, value).status_code, 400)
        url = reverse('complete-habit', args=[habit.pk])
        self.assertEqual(self.client.post(url, ['not an object'], format='json').status_code, 400)
        habit.refresh_from_db()
        self.assertFalse(habit.completed)

    def test_completion_is_idempotent_and_undo_restores_yesterday(self):
        habit = Habit.objects.create(user=self.user, title='Read')
        self.assert_completion(self.complete(habit), True, 1, self.today)
        self.assert_completion(self.complete(habit), True, 1, self.today)
        self.assert_completion(self.complete(habit, False), False, 0, None)
        self.assert_completion(self.complete(habit), True, 1, self.today)

        yesterday = self.today
        self.today += timedelta(days=1)
        # Completing directly must not depend on a read having reset yesterday's flag.
        self.assert_completion(self.complete(habit), True, 2, self.today)
        self.assert_completion(self.complete(habit, False), False, 1, yesterday)
        self.assert_completion(self.complete(habit, False), False, 1, yesterday)
        self.assert_completion(self.complete(habit), True, 2, self.today)
        self.assert_completion(self.complete(habit, False), False, 1, yesterday)
        self.today += timedelta(days=1)
        self.assert_completion(self.complete(habit), True, 1, self.today)

    def test_listing_derives_rollover_without_mutating_historical_data(self):
        yesterday = self.today - timedelta(days=1)
        habit = Habit.objects.create(
            user=self.user, title='Read', completed=True, last_completed_date=yesterday, streak=4,
        )
        response = self.client.get(self.habits_url)
        self.assertFalse(response.data[0]['completed'])
        self.assertEqual(response.data[0]['streak'], 4)
        self.today += timedelta(days=1)
        self.assertEqual(self.client.get(self.habits_url).data[0]['streak'], 0)
        habit.refresh_from_db()
        self.assertTrue(habit.completed)
        self.assertEqual(habit.streak, 4)
        self.assert_completion(self.complete(habit), True, 1, self.today)

    def test_completion_read_after_midnight_does_not_overwrite_a_new_day(self):
        habit = Habit.objects.create(user=self.user, title='Read')
        original_first = QuerySet.first

        def read_after_other_request(queryset):
            self.today += timedelta(days=1)
            Habit.objects.filter(pk=habit.pk).update(
                completed=True, last_completed_date=self.today, streak=2,
            )
            return original_first(queryset)

        with patch.object(QuerySet, 'first', autospec=True, side_effect=read_after_other_request):
            self.assert_completion(self.complete(habit), True, 2, self.today)
        habit.refresh_from_db()
        self.assertEqual(habit.last_completed_date, self.today)

    def test_completion_retry_reloads_the_day_and_state_after_a_conflict(self):
        habit = Habit.objects.create(user=self.user, title='Read')
        original_update = QuerySet.update
        attempt = 0

        def update_after_other_request(queryset, **changes):
            nonlocal attempt
            attempt += 1
            if attempt == 1:
                self.today += timedelta(days=1)
                original_update(
                    Habit.objects.filter(pk=habit.pk),
                    completed=True, last_completed_date=self.today, streak=2,
                )
            return original_update(queryset, **changes)

        with patch.object(QuerySet, 'update', autospec=True, side_effect=update_after_other_request):
            self.assert_completion(self.complete(habit), True, 2, self.today)
        self.assertEqual(attempt, 1)
        habit.refresh_from_db()
        self.assertEqual(habit.last_completed_date, self.today)

    def test_undo_started_yesterday_cannot_undo_todays_completion(self):
        habit = Habit.objects.create(
            user=self.user, title='Read', completed=True, last_completed_date=self.today, streak=1,
        )
        original_first = QuerySet.first

        def read_after_other_request(queryset):
            self.today += timedelta(days=1)
            Habit.objects.filter(pk=habit.pk).update(last_completed_date=self.today, streak=2)
            return original_first(queryset)

        with patch.object(QuerySet, 'first', autospec=True, side_effect=read_after_other_request):
            response = self.complete(habit, False)
        self.assertEqual(response.status_code, 409)
        habit.refresh_from_db()
        self.assertTrue(habit.completed)
        self.assertEqual(habit.streak, 2)
        self.assertEqual(habit.last_completed_date, self.today)

    def test_legacy_completion_flags_keep_yesterdays_streak(self):
        habit = Habit.objects.create(
            user=self.user, title='Read', completed=False,
            last_completed_date=self.today - timedelta(days=1), streak=3,
        )
        self.assert_completion(self.complete(habit), True, 4, self.today)
        Habit.objects.filter(pk=habit.pk).update(completed=False, streak=3)
        self.assert_completion(self.complete(habit), True, 4, self.today)
