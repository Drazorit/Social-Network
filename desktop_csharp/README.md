# Панель модератора (C#, WPF, .NET 10)

## Запуск (Windows)

1. Запустите сервер: в `web_django` выполните `python manage.py runserver`.
2. Откройте `SocialModerator.sln` в Visual Studio 2026 (компонент «Разработка классических приложений .NET»).
3. Назначьте `SocialModerator.App` запускаемым проектом и нажмите F5.
   При первой сборке нужен интернет: загружаются пакеты NuGet.
4. Адрес сервера: `http://127.0.0.1:8000`. Войти можно только учётной записью модератора
   (`python manage.py createsuperuser`).

## Структура

- `SocialModerator.Core`: модели, клиент API (`Services/ApiClient.cs`), ViewModel.
- `SocialModerator.App`: окна WPF, графики (LiveCharts2), экспорт в PDF (MigraDoc).

## Возможности

Пользователи, публикации (одобрить, отклонить, удалить), комментарии (удалить),
статистика за 30 дней, журнал модерации с экспортом в PDF. Даты показаны в UTC.
