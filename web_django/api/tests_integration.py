"""Интеграционные сценарии: настоящий HTTP-сервер, запросы как у Android и десктопа."""
import json
import uuid
from urllib.error import HTTPError
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen

from django.contrib.auth.models import User
from django.test import LiveServerTestCase

PASSWORD = 'Str0ng-pass-77'


class ClientScenariosTest(LiveServerTestCase):
    def call(self, method, path, token=None, form=None, data=None):
        """form: тело как у Android, data: JSON как у десктопной панели."""
        headers, body = {}, None
        if token:
            headers['Authorization'] = f'Token {token}'
        if form is not None:
            headers['Content-Type'] = 'application/x-www-form-urlencoded'
            body = urlencode(form).encode()
        if data is not None:
            headers['Content-Type'] = 'application/json'
            body = json.dumps(data).encode()
        request = Request(f'{self.live_server_url}/api/{path}', body, headers, method=method)
        try:
            with urlopen(request, timeout=10) as response:
                raw = response.read()
                return response.status, json.loads(raw) if raw else None
        except HTTPError as error:
            with error:
                return error.code, json.loads(error.read())

    def setUp(self):
        User.objects.create_superuser('mod', 'mod@example.com', PASSWORD)
        code, auth = self.call('POST', 'auth/register/', form={'username': 'phone', 'password': PASSWORD})
        self.assertEqual(code, 201)
        self.user = auth['token']
        code, auth = self.call('POST', 'auth/login/', data={'username': 'mod', 'password': PASSWORD})
        self.assertEqual(code, 200)
        self.assertTrue(auth['user']['is_staff'])
        self.mod = auth['token']

    def new_post(self, text='Привет из телефона'):
        code, post = self.call('POST', 'posts/', self.user,
                               form={'text': text, 'client_id': str(uuid.uuid4())})
        self.assertEqual(code, 201)
        return post

    def test_android_post_reaches_moderator_and_status_returns(self):
        post = self.new_post()
        _, page = self.call('GET', 'posts/?status=pending', self.mod)
        self.assertEqual([p['id'] for p in page['results']], [post['id']])

        code, _ = self.call('PATCH', f"posts/{post['id']}/status/", self.mod, data={'status': 'approved'})
        self.assertEqual(code, 200)
        _, seen = self.call('GET', f"posts/{post['id']}/", self.user)
        self.assertEqual(seen['status'], 'approved')

        with urlopen(f'{self.live_server_url}/', timeout=10) as response:
            self.assertIn('Привет из телефона', response.read().decode())

    def test_offline_queue_resend_and_deleted_post(self):
        form = {'text': 'Написано без сети', 'client_id': str(uuid.uuid4())}
        _, first = self.call('POST', 'posts/', self.user, form=form)
        code, second = self.call('POST', 'posts/', self.user, form=form)
        self.assertEqual((code, second['id']), (200, first['id']))

        code, _ = self.call('DELETE', f"posts/{first['id']}/", self.mod)
        self.assertEqual(code, 204)
        # Отложенные комментарий и лайк к удалённому посту получают 404, и телефон их отбрасывает
        code, _ = self.call('POST', f"posts/{first['id']}/comments/", self.user,
                            form={'text': 'поздно', 'client_id': str(uuid.uuid4())})
        self.assertEqual(code, 404)
        code, _ = self.call('PUT', f"posts/{first['id']}/like/", self.user, form={'value': 5})
        self.assertEqual(code, 404)
        _, logs = self.call('GET', 'logs/', self.mod)
        self.assertEqual((logs['results'][0]['action'], logs['results'][0]['object_id']),
                         ('delete', first['id']))

    def test_fields_that_clients_read(self):
        post = self.new_post()
        self.call('POST', f"posts/{post['id']}/comments/", self.user,
                  form={'text': 'комментарий', 'client_id': str(uuid.uuid4())})
        self.assertLessEqual({'id', 'author', 'text', 'image', 'status', 'status_display', 'client_id',
                              'created_at', 'likes_count', 'comments_count', 'rating', 'my_like'}, set(post))
        _, comments = self.call('GET', 'comments/', self.mod)
        self.assertLessEqual({'id', 'post', 'author', 'text', 'client_id', 'created_at'},
                             set(comments['results'][0]))
        _, users = self.call('GET', 'users/', self.mod)
        self.assertLessEqual({'id', 'username', 'email', 'is_staff', 'date_joined', 'avatar'},
                             set(users['results'][0]))
        _, stats = self.call('GET', 'stats/', self.mod)
        self.assertEqual((stats['totals']['posts'], len(stats['daily'])), (1, 30))

    def test_required_fields(self):
        post = self.new_post()
        for path, form in (('auth/register/', {'username': '', 'password': ''}),
                           ('auth/login/', {'username': '', 'password': ''}),
                           ('posts/', {'text': ''}),
                           (f"posts/{post['id']}/comments/", {'text': ''})):
            with self.subTest(path=path):
                token = None if path.startswith('auth') else self.user
                self.assertEqual(self.call('POST', path, token, form=form)[0], 400)

    def test_access_errors(self):
        self.assertEqual(self.call('GET', 'posts/', 'wrong-token')[0], 401)
        self.assertEqual(self.call('POST', 'posts/', form={'text': 'гость'})[0], 401)
        for path in ('users/', 'comments/', 'logs/', 'stats/'):
            with self.subTest(path=path):
                self.assertEqual(self.call('GET', path, self.user)[0], 403)

    def test_search_ignores_case_in_russian(self):
        post = self.new_post('Привет, Стокгольм (тест)')
        for query in ('привет', 'СТОКГОЛЬМ', '(тест)', 'PHONE'):
            with self.subTest(query=query):
                _, page = self.call('GET', 'posts/?search=' + quote(query), self.user)
                self.assertEqual([p['id'] for p in page['results']], [post['id']])
                with urlopen(f'{self.live_server_url}/?q={quote(query)}', timeout=10) as response:
                    self.assertIn('Стокгольм', response.read().decode())

    def test_script_in_text_is_escaped_on_site(self):
        post = self.new_post('<script>alert(1)</script>')
        with urlopen(f"{self.live_server_url}/posts/{post['id']}/", timeout=10) as response:
            html = response.read().decode()
        self.assertNotIn('<script>alert(1)</script>', html)
        self.assertIn('&lt;script&gt;', html)
