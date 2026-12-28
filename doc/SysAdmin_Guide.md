# SysAdmin Guide

Инструкция для локального (учебного) запуска. Развёртывание на публичном сервере не настроено:
`runserver` и `DEBUG=True` для этого не подходят.

## Что установить

- Python 3.12
- Android Studio (для приложения)
- Visual Studio 2026 с компонентом «Разработка классических приложений .NET» (для панели)

## Сервер

    cd web_django
    py -3.12 -m venv venv
    venv\Scripts\activate
    pip install -r requirements.txt
    copy .env.example .env
    python manage.py migrate
    python manage.py createsuperuser
    python manage.py runserver

Ключ для `SECRET_KEY` (впишите в `.env` в одинарных кавычках):

    python -c "from django.core.management.utils import get_random_secret_key as k; print(k())"

| Переменная | Назначение |
|---|---|
| `SECRET_KEY` | секретный ключ, обязателен |
| `DEBUG` | `True` для локального запуска, иначе не отдаются стили админки и картинки |
| `ALLOWED_HOSTS` | адреса, по которым открывают сервер, через запятую |
| `DB_NAME` | имя файла SQLite |

Bootstrap загружается из интернета.

## Android

Откройте папку `mobile_android` в Android Studio и дождитесь синхронизации Gradle
(от обновления Android Gradle Plugin откажитесь). Для эмулятора адрес сервера `http://10.0.2.2:8000/`.

Для настоящего телефона в той же сети: запустите `python manage.py runserver 0.0.0.0:8000`,
добавьте IP компьютера в `ALLOWED_HOSTS` и укажите `http://IP:8000/` на экране входа.

APK: Build → Build APK(s), файл в `app/build/outputs/apk/debug/`.

## Панель модератора

Откройте `desktop_csharp/SocialModerator.sln`, назначьте `SocialModerator.App` запускаемым проектом,
нажмите F5. При первой сборке нужен интернет для пакетов NuGet. Адрес сервера: `http://127.0.0.1:8000`.

## Модераторы

Учётная запись из `createsuperuser` уже модератор. Другому пользователю: `/admin/` → Users →
отметить `Staff status`. Этого достаточно для API и панели; для действий в админке
нужны ещё права на модели или `Superuser status`.

## Резервная копия

Остановите сервер и скопируйте `web_django/db.sqlite3` и папку `web_django/media/`.
Для восстановления верните их на место.

## API

Токен передаётся в заголовке `Authorization: Token <ключ>`. Страницы списков содержат по 10 записей.

| Метод и адрес | Доступ |
|---|---|
| `POST /api/auth/register/`, `POST /api/auth/login/` | все |
| `GET /api/posts/`, `GET /api/posts/{id}/` | все |
| `POST /api/posts/` | пользователь |
| `PUT`, `PATCH`, `DELETE /api/posts/{id}/` | автор или модератор |
| `PATCH /api/posts/{id}/status/` | модератор |
| `GET`, `POST /api/posts/{id}/comments/` | чтение всем, запись пользователю |
| `PUT`, `DELETE /api/posts/{id}/like/` | пользователь |
| `GET /api/comments/` | модератор |
| `DELETE /api/comments/{id}/` | автор или модератор |
| `GET`, `PATCH /api/profile/me/` | пользователь |
| `GET /api/users/`, `/api/logs/`, `/api/stats/` | модератор |

## Частые проблемы

| Проблема | Решение |
|---|---|
| «Заполните SECRET_KEY» | создайте `web_django/.env` |
| `Bad Request (400)` с телефона | добавьте IP в `ALLOWED_HOSTS` |
| Нет связи из эмулятора | используйте `10.0.2.2`, а не `127.0.0.1` |

## Тесты

    python manage.py test
