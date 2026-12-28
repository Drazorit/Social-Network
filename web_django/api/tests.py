import shutil
import tempfile
import uuid
from io import BytesIO

from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from PIL import Image
from rest_framework.test import APITestCase

from social.models import Comment, Like, ModerationLog, Post

PASSWORD = 'Str0ng-pass-123'


class ApiTests(APITestCase):
    def setUp(self):
        self.author = User.objects.create_user('author', password=PASSWORD)
        self.other = User.objects.create_user('other', password=PASSWORD)
        self.moderator = User.objects.create_user('moder', password=PASSWORD, is_staff=True)
        self.post = Post.objects.create(author=self.author, text='Привет')
        self.url = f'/api/posts/{self.post.pk}/'

    def as_user(self, user):
        self.client.force_authenticate(user)

    def test_register_login_and_token(self):
        data = {'username': 'new', 'password': PASSWORD, 'is_staff': True}
        response = self.client.post('/api/auth/register/', data)
        self.assertEqual(response.status_code, 201)
        self.assertFalse(response.data['user']['is_staff'])
        self.assertTrue(hasattr(User.objects.get(username='new'), 'profile'))
        token = self.client.post('/api/auth/login/', data).data['token']
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {token}')
        self.assertEqual(self.client.get('/api/profile/me/').status_code, 200)

    def test_register_rejects_bad_data(self):
        for data in ({}, {'username': 'author', 'password': PASSWORD},
                     {'username': 'x', 'password': '123'}):
            self.assertEqual(self.client.post('/api/auth/register/', data).status_code, 400)

    def test_guest_reads_but_cannot_write(self):
        self.assertEqual(self.client.get('/api/posts/').status_code, 200)
        self.assertEqual(self.client.post('/api/posts/', {'text': 'x'}).status_code, 401)
        self.assertEqual(self.client.put(self.url + 'like/').status_code, 401)
        self.assertEqual(self.client.post(self.url + 'comments/', {'text': 'x'}).status_code, 401)

    def test_create_post_and_no_duplicates(self):
        self.as_user(self.other)
        data = {'text': 'Из телефона', 'client_id': str(uuid.uuid4())}
        first = self.client.post('/api/posts/', data)
        second = self.client.post('/api/posts/', data)
        self.assertEqual((first.status_code, second.status_code), (201, 200))
        self.assertEqual(first.data['id'], second.data['id'])
        self.assertEqual(first.data['status'], 'pending')
        self.assertEqual(self.client.post('/api/posts/', {'text': ''}).status_code, 400)

    def test_foreign_post_is_protected(self):
        self.as_user(self.other)
        self.assertEqual(self.client.patch(self.url, {'text': 'взлом'}).status_code, 403)
        self.assertEqual(self.client.delete(self.url).status_code, 403)
        self.assertEqual(self.client.patch(self.url + 'status/', {'status': 'approved'}).status_code, 403)

    def test_status_and_visibility(self):
        self.as_user(self.moderator)
        self.assertEqual(self.client.patch(self.url + 'status/', {}).status_code, 400)
        response = self.client.patch(self.url + 'status/', {'status': 'rejected'})
        self.assertEqual(response.data['status_display'], 'Отклонено')
        self.as_user(self.other)
        self.assertEqual(self.client.get('/api/posts/').data['count'], 0)
        self.assertEqual(self.client.get(self.url).status_code, 404)
        self.as_user(self.author)
        self.assertEqual(self.client.get(self.url).status_code, 200)
        # после правки автором пост снова уходит на проверку
        self.assertEqual(self.client.patch(self.url, {'text': 'Исправил'}).data['status'], 'pending')

    def test_like_and_comment_counts(self):
        self.as_user(self.other)
        self.client.put(self.url + 'like/', {'value': 2})
        response = self.client.put(self.url + 'like/', {'value': 4})
        self.client.post(self.url + 'comments/', {'text': 'раз'})
        self.client.post(self.url + 'comments/', {'text': 'два'})
        response = self.client.get(self.url)
        self.assertEqual((response.data['likes_count'], response.data['comments_count'],
                          response.data['rating'], response.data['my_like']), (1, 2, 4.0, 4))
        self.assertEqual(self.client.put(self.url + 'like/', {'value': 9}).status_code, 400)
        self.client.delete(self.url + 'like/')
        self.assertEqual(Like.objects.count(), 0)
        self.assertEqual(self.client.get(self.url + 'comments/').data['count'], 2)

    def test_moderator_delete_is_logged(self):
        comment = Comment.objects.create(post=self.post, author=self.other, text='спам')
        self.as_user(self.moderator)
        self.assertEqual(self.client.delete(f'/api/comments/{comment.pk}/').status_code, 204)
        self.assertEqual(self.client.delete(self.url).status_code, 204)
        self.assertEqual(ModerationLog.objects.count(), 2)
        self.assertEqual(self.client.get('/api/logs/').data['results'][1]['object_text'], 'спам')

    def test_moderator_pages(self):
        urls = ('/api/users/', '/api/comments/', '/api/logs/', '/api/stats/')
        self.as_user(self.other)
        for url in urls:
            self.assertEqual(self.client.get(url).status_code, 403, url)
        self.as_user(self.moderator)
        for url in urls:
            self.assertEqual(self.client.get(url).status_code, 200, url)
        stats = self.client.get('/api/stats/').data
        self.assertEqual((stats['totals']['posts'], len(stats['daily']), stats['daily'][-1]['posts']), (1, 30, 1))

    def test_pagination_search_and_dates(self):
        for i in range(11):
            Post.objects.create(author=self.other, text=f'пост {i}')
        self.assertEqual(len(self.client.get('/api/posts/').data['results']), 10)
        self.assertEqual(len(self.client.get('/api/posts/?page=2').data['results']), 2)
        self.assertEqual(self.client.get('/api/posts/?search=author').data['count'], 1)
        self.assertEqual(self.client.get('/api/posts/?date_to=2000-01-01').data['count'], 0)
        self.assertEqual(self.client.get('/api/posts/?date_from=abc').status_code, 400)

    def test_avatar_upload(self):
        media = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, media)
        image = BytesIO()
        Image.new('RGB', (10, 10)).save(image, 'PNG')
        self.as_user(self.author)
        with override_settings(MEDIA_ROOT=media):
            good = SimpleUploadedFile('a.png', image.getvalue(), 'image/png')
            response = self.client.patch('/api/profile/me/', {'avatar': good}, format='multipart')
            self.assertEqual(response.status_code, 200)
            self.assertIn('/media/avatars/', response.data['avatar'])
            bad = SimpleUploadedFile('a.png', b'not an image', 'image/png')
            self.assertEqual(self.client.patch('/api/profile/me/', {'avatar': bad},
                                               format='multipart').status_code, 400)

    def test_comment_is_not_duplicated(self):
        self.as_user(self.other)
        data = {'text': 'из телефона', 'client_id': str(uuid.uuid4())}
        codes = [self.client.post(self.url + 'comments/', data).status_code for _ in range(2)]
        self.assertEqual((codes, Comment.objects.count()), ([201, 200], 1))
