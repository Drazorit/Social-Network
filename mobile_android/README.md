# Android-клиент

1. Запустите сервер: `python manage.py migrate`, затем `python manage.py runserver`.
2. Android Studio → Open → папка `mobile_android`, дождитесь синхронизации Gradle.
3. Если Studio предложит обновить Android Gradle Plugin, откажитесь.
4. Запустите на эмуляторе. Адрес сервера по умолчанию: `http://10.0.2.2:8000/`.
5. APK: Build → Build APK(s), файл появится в `app/build/outputs/apk/debug/`.

Настоящий телефон: `python manage.py runserver 0.0.0.0:8000`, IP компьютера добавить
в `ALLOWED_HOSTS` (.env) и указать на экране входа `http://IP:8000/`.
