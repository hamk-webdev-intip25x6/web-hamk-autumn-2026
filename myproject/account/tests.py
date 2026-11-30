from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

PASSWORD = 'Correct-Horse-9'
User = get_user_model()


class HomePageTests(TestCase):
    def test_anonymous_user_sees_login_and_signup_links(self):
        response = self.client.get(reverse('home'))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'home.html')
        self.assertContains(response, 'You must login first.')
        self.assertContains(response, reverse('login'))
        self.assertContains(response, reverse('signup'))
        self.assertNotContains(response, 'Log out')

    def test_logged_in_user_sees_name_and_logout_button(self):
        user = User.objects.create_user(username='alice', password=PASSWORD)
        self.client.force_login(user)

        response = self.client.get(reverse('home'))

        self.assertContains(response, 'User logged in: alice')
        self.assertContains(response, 'Log out')
        self.assertContains(response, reverse('logout'))
        self.assertNotContains(response, 'You must login first.')

    def test_page_lists_links_to_all_apps(self):
        response = self.client.get(reverse('home'))

        for name in ['dictionary:index', 'feedback:index', 'gallery:index',
                     'guestbook:index', 'hello:index', 'moviedb:index']:
            with self.subTest(url_name=name):
                self.assertContains(response, reverse(name))

    def test_unicode_username_is_displayed(self):
        user = User.objects.create_user(username='käyttäjä', password=PASSWORD)
        self.client.force_login(user)

        response = self.client.get(reverse('home'))

        self.assertContains(response, 'User logged in: käyttäjä')


class LoginViewTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='alice', password=PASSWORD)

    def test_get_shows_login_form(self):
        response = self.client.get(reverse('login'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'name="username"')
        self.assertContains(response, 'name="password"')

    def test_valid_login_redirects_home_and_authenticates(self):
        response = self.client.post(reverse('login'), {'username': 'alice', 'password': PASSWORD})

        self.assertRedirects(response, reverse('home'))
        self.assertIn('_auth_user_id', self.client.session)

    def test_wrong_password_is_rejected(self):
        response = self.client.post(reverse('login'), {'username': 'alice', 'password': 'wrong-pass-1'})

        self.assertEqual(response.status_code, 200)
        self.assertIn('__all__', response.context['form'].errors)
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_password_is_case_sensitive(self):
        response = self.client.post(reverse('login'), {'username': 'alice', 'password': PASSWORD.lower()})

        self.assertEqual(response.status_code, 200)
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_unknown_user_is_rejected(self):
        response = self.client.post(reverse('login'), {'username': 'nobody', 'password': PASSWORD})

        self.assertEqual(response.status_code, 200)
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_empty_form_shows_required_field_errors(self):
        response = self.client.post(reverse('login'), {})

        self.assertEqual(response.status_code, 200)
        self.assertIn('username', response.context['form'].errors)
        self.assertIn('password', response.context['form'].errors)
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_overlong_username_is_rejected(self):
        response = self.client.post(reverse('login'), {'username': 'a' * 300, 'password': PASSWORD})

        self.assertEqual(response.status_code, 200)
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_inactive_user_cannot_login(self):
        self.user.is_active = False
        self.user.save()

        response = self.client.post(reverse('login'), {'username': 'alice', 'password': PASSWORD})

        self.assertEqual(response.status_code, 200)
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_unicode_username_can_login(self):
        User.objects.create_user(username='пользователь', password=PASSWORD)

        response = self.client.post(reverse('login'), {'username': 'пользователь', 'password': PASSWORD})

        self.assertRedirects(response, reverse('home'))
        self.assertIn('_auth_user_id', self.client.session)


class LogoutViewTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='alice', password=PASSWORD)

    def test_post_logs_out_and_redirects_home(self):
        self.client.force_login(self.user)

        response = self.client.post(reverse('logout'))

        self.assertRedirects(response, reverse('home'))
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_get_does_not_log_out(self):
        self.client.force_login(self.user)

        response = self.client.get(reverse('logout'))

        self.assertEqual(response.status_code, 405)
        self.assertIn('_auth_user_id', self.client.session)

    def test_home_shows_login_prompt_after_logout(self):
        self.client.force_login(self.user)
        self.client.post(reverse('logout'))

        response = self.client.get(reverse('home'))

        self.assertContains(response, 'You must login first.')


class SignUpViewTests(TestCase):
    def valid_data(self, **overrides):
        data = {'username': 'alice', 'password1': PASSWORD, 'password2': PASSWORD}
        data.update(overrides)
        return data

    def test_get_shows_signup_form(self):
        response = self.client.get(reverse('signup'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'name="password1"')
        self.assertContains(response, 'name="password2"')

    def test_valid_signup_creates_user_and_redirects_to_login(self):
        response = self.client.post(reverse('signup'), self.valid_data())

        self.assertRedirects(response, reverse('login'))
        user = User.objects.get(username='alice')
        self.assertTrue(user.check_password(PASSWORD))
        self.assertNotEqual(user.password, PASSWORD)

    def test_new_user_can_login_after_signup(self):
        self.client.post(reverse('signup'), self.valid_data())

        response = self.client.post(reverse('login'), {'username': 'alice', 'password': PASSWORD})

        self.assertRedirects(response, reverse('home'))
        self.assertIn('_auth_user_id', self.client.session)

    def test_multilingual_usernames_can_sign_up(self):
        names = {
            'Finnish': 'käyttäjä',
            'Arabic': 'مستخدم',
            'Cyrillic': 'пользователь',
            'Simplified Chinese': '用户',
        }
        for language, username in names.items():
            with self.subTest(language=language):
                response = self.client.post(
                    reverse('signup'),
                    self.valid_data(username=username, password1='Пароль-Секрет-2026', password2='Пароль-Секрет-2026'),
                )
                self.assertRedirects(response, reverse('login'))
                self.assertTrue(User.objects.filter(username=username).exists())

    def test_duplicate_username_is_rejected(self):
        User.objects.create_user(username='alice', password=PASSWORD)

        response = self.client.post(reverse('signup'), self.valid_data())

        self.assertEqual(response.status_code, 200)
        self.assertIn('username', response.context['form'].errors)
        self.assertEqual(User.objects.filter(username='alice').count(), 1)

    def test_password_mismatch_is_rejected(self):
        response = self.client.post(reverse('signup'), self.valid_data(password2='Other-Pass-42'))

        self.assertEqual(response.status_code, 200)
        self.assertIn('password2', response.context['form'].errors)
        self.assertFalse(User.objects.filter(username='alice').exists())

    def test_short_password_is_rejected(self):
        response = self.client.post(reverse('signup'), self.valid_data(password1='abc', password2='abc'))

        self.assertIn('password2', response.context['form'].errors)
        self.assertFalse(User.objects.filter(username='alice').exists())

    def test_numeric_password_is_rejected(self):
        response = self.client.post(reverse('signup'), self.valid_data(password1='12345678901', password2='12345678901'))

        self.assertIn('password2', response.context['form'].errors)
        self.assertFalse(User.objects.filter(username='alice').exists())

    def test_common_password_is_rejected(self):
        response = self.client.post(reverse('signup'), self.valid_data(password1='iloveyou', password2='iloveyou'))

        self.assertIn('password2', response.context['form'].errors)
        self.assertFalse(User.objects.filter(username='alice').exists())

    def test_password_similar_to_username_is_rejected(self):
        response = self.client.post(
            reverse('signup'),
            self.valid_data(username='johnsmith', password1='johnsmith1', password2='johnsmith1'),
        )

        self.assertIn('password2', response.context['form'].errors)
        self.assertFalse(User.objects.filter(username='johnsmith').exists())

    def test_username_with_invalid_characters_is_rejected(self):
        response = self.client.post(reverse('signup'), self.valid_data(username='bad name!'))

        self.assertIn('username', response.context['form'].errors)
        self.assertFalse(User.objects.filter(username='bad name!').exists())

    def test_overlong_username_is_rejected(self):
        response = self.client.post(reverse('signup'), self.valid_data(username='a' * 151))

        self.assertIn('username', response.context['form'].errors)
        self.assertFalse(User.objects.filter(username='a' * 151).exists())

    def test_empty_form_creates_no_user(self):
        response = self.client.post(reverse('signup'), {})

        self.assertEqual(response.status_code, 200)
        form_errors = response.context['form'].errors
        for field in ['username', 'password1', 'password2']:
            self.assertIn(field, form_errors)
        self.assertEqual(User.objects.count(), 0)

