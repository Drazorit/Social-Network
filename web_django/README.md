# Серверная часть (Django + DRF)

## Запуск (Windows, Python 3.12)

    py -3.12 -m venv venv
    venv\Scripts\activate
    pip install -r requirements.txt
    copy .env.example .env      (впишите SECRET_KEY в одинарных кавычках)
    python manage.py migrate
    python manage.py createsuperuser
    python manage.py runserver

Тесты: `python manage.py test`

- Сайт: http://127.0.0.1:8000/ (Bootstrap загружается из интернета)
- Админка: http://127.0.0.1:8000/admin/
- API: http://127.0.0.1:8000/api/posts/

Клиенты передают токен в заголовке `Authorization: Token <ключ>`.
Ключ выдают `/api/auth/register/` и `/api/auth/login/`.
