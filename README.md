# Social Network

Индивидуальный проект «Социальная сеть»: сайт с REST API, мобильное приложение и панель модератора.
Пользователи публикуют записи, комментируют их и ставят оценки от 1 до 5, модераторы проверяют содержимое.

## Технологии

| Компонент | Технологии |
|---|---|
| Сервер и сайт | Python 3.12, Django 5.2, Django REST Framework, SQLite, Bootstrap 5 |
| Мобильное приложение | Kotlin, Room, Retrofit, Coroutines, WorkManager |
| Панель модератора | C#, .NET 10, WPF (MVVM), LiveCharts2, MigraDoc |

## Архитектура

```mermaid
flowchart LR
    B[Браузер] -->|HTML, сессия и CSRF| S[Django]
    A[Android] -->|REST API, токен| API[Django REST Framework]
    W[Панель модератора WPF] -->|REST API, токен| API
    S --> DB[(SQLite)]
    API --> DB
    A --- R[(Room: кэш и очередь отправки)]
```

## Структура

    web_django/       сервер: config (настройки), social (модели и сайт), api (REST API), templates, static
    mobile_android/   приложение Android
    desktop_csharp/   панель модератора: Core (логика) и App (окна)
    doc/              документация, отчёт о тестировании, скриншоты

## Быстрый запуск (Windows)

    cd web_django
    py -3.12 -m venv venv
    venv\Scripts\activate
    pip install -r requirements.txt
    copy .env.example .env      (впишите SECRET_KEY)
    python manage.py migrate
    python manage.py createsuperuser
    python manage.py runserver

Сайт: http://127.0.0.1:8000/. Запуск клиентов описан в [SysAdmin Guide](doc/SysAdmin_Guide.md).

## Документация

- [Functional Requirements](doc/Functional_Requirements.md)
- [User Guide](doc/User_Guide.md)
- [SysAdmin Guide](doc/SysAdmin_Guide.md)
- [Отчёт о тестировании](doc/test_report.md)

## Скриншоты

Сняты с работающего сайта на демонстрационных данных.

| Лента | Публикация |
|---|---|
| ![Лента](doc/screenshots/site_feed.png) | ![Публикация](doc/screenshots/site_post.png) |

| Личный кабинет | Регистрация |
|---|---|
| ![Кабинет](doc/screenshots/site_cabinet.png) | ![Регистрация](doc/screenshots/site_register.png) |

| Узкий экран | Django Admin |
|---|---|
| ![Мобильная версия](doc/screenshots/site_mobile.png) | ![Админка](doc/screenshots/admin_posts.png) |

Скриншоты Android и панели модератора пока не добавлены.
