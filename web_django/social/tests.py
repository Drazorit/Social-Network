from django.contrib.auth.models import User
from django.test import Client, TestCase

from .models import Comment, Like, ModerationLog, Post


class SiteTests(TestCase):
    def setUp(self):
        self.author = User.objects.create_user('author', password='Str0ng-pass-123')
        self.other = User.objects.create_user('other', password='Str0ng-pass-123')
        self.post = Post.objects.create(author=self.author, text='Привет')
        self.url = f'/posts/{self.post.pk}/'

    def test_pages_open(self):
        for url in ('/', self.url, '/login/', '/register/'):
            self.assertEqual(self.client.get(url).status_code, 200, url)
        self.client.force_login(self.author)
        for url in ('/', self.url, '/me/', '/posts/new/', self.url + 'edit/', self.url + 'delete/'):
            self.assertEqual(self.client.get(url).status_code, 200, url)

    def test_register_create_and_logout(self):
        password = 'Str0ng-pass-123'
        self.client.post('/register/', {'username': 'new', 'password1': password, 'password2': password})
        self.client.post('/posts/new/', {'text': 'Первый'})
        self.assertTrue(Post.objects.filter(author__username='new', text='Первый').exists())
        self.client.post('/logout/')
        self.assertEqual(self.client.get('/me/').status_code, 302)
        self.client.post('/login/', {'username': 'new', 'password': password})
        self.assertEqual(self.client.get('/me/').status_code, 200)

    def test_empty_fields(self):
        self.client.force_login(self.author)
        response = self.client.post('/posts/new/', {'text': ''})
        self.assertContains(response, 'This field is required.')
        self.assertNotContains(response, ' required>')
        self.assertContains(self.client.post(self.url, {'text': ''}), 'This field is required.')
        self.assertEqual((Post.objects.count(), Comment.objects.count()), (1, 0))

    def test_comment_and_like(self):
        self.client.force_login(self.other)
        self.client.post(self.url, {'text': '<script>alert(1)</script>'})
        response = self.client.get(self.url)
        self.assertNotContains(response, '<script>alert')
        self.client.post(self.url + 'like/', {'value': 4})
        self.client.post(self.url + 'like/', {'value': 9})
        self.assertEqual(Like.objects.get().value, 4)
        self.client.post(self.url + 'like/', {'remove': 1})
        self.assertFalse(Like.objects.exists())

    def test_foreign_post_and_csrf(self):
        self.client.force_login(self.other)
        self.assertEqual(self.client.post(self.url + 'delete/').status_code, 403)
        self.assertEqual(self.client.post(self.url + 'edit/', {'text': 'x'}).status_code, 403)
        strict = Client(enforce_csrf_checks=True)
        strict.force_login(self.author)
        self.assertEqual(strict.post('/posts/new/', {'text': 'x'}).status_code, 403)

    def test_rejected_and_moderator(self):
        Post.objects.filter(pk=self.post.pk).update(status='rejected')
        self.assertEqual(self.client.get(self.url).status_code, 404)
        User.objects.create_user('moder', password='x', is_staff=True)
        self.client.login(username='moder', password='x')
        self.client.post(self.url + 'delete/')
        self.assertEqual((Post.objects.count(), ModerationLog.objects.count()), (0, 1))

    def test_pagination(self):
        Post.objects.bulk_create(Post(author=self.author, text=f'п{i}') for i in range(11))
        self.assertEqual(len(self.client.get('/').context['page']), 10)
        self.assertEqual(len(self.client.get('/?page=2').context['page']), 2)
