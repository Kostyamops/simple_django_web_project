# Автореестр · практические работы 2.1–2.3

Константин Грицкевич, K3341. Проект `django_project_gritskevich`, приложение `project_first_app`.

## Локальный запуск

На macOS с установленными uv и PostgreSQL 17 (включая ICU и расширение btree_gist) выполните из каталога проекта

```sh
./run-local.sh
```

Скрипт создаёт окружение Python 3.10 в ~/.venvs/auto-practice, устанавливает Django 3.2.25, запускает локальный кластер PostgreSQL через Unix-сокет ~/.local/share/web-lab2, создаёт базу auto_practice и применяет миграции. Сайт турфирмы использует другую базу и другие имена cookie. Остановка сервера через Ctrl+C оставляет кластер запущенным.

[Открыть автореестр](http://127.0.0.1:8001/) · [Вход](http://127.0.0.1:8001/login/) · [Django-admin](http://127.0.0.1:8001/admin/)

| Роль | Логин | Пароль |
|---|---|---|
| Администратор | admin | Garage!2026 |
| Владелец | owner2 | Garage!2026 |

Данные вымышлены. Демоаккаунты предназначены только для локального запуска. На странице входа кнопки заполняют форму. Пароль администратора подходит и для Django-admin.

## Порядок демонстрации

### [Практика 2.1](https://docs.google.com/document/d/1HAJibz51G8bY8tLZB7LFWUZxtnSznRUxwUhE4PsSqys/edit)

1. Открыть [владельца № 1](http://127.0.0.1:8001/owner/1). При запросе отсутствующего номера сервер вернёт 404.
2. Войти как admin и открыть четыре раздела Django-admin. В models.py описаны Owner, Car, Ownership и DriverLicense. Первая миграция создаёт таблицы и ограничения PostgreSQL.
3. Открыть [автомобиль № 2](http://127.0.0.1:8001/car/2/). Дата окончания одного владения может совпадать с началом следующего. Пустое окончание означает открытый период. Пересечение периодов проверяют форма и ограничение PostgreSQL.

### [Практика 2.2](https://docs.google.com/document/d/1koLV9iGXJfL2yh88InKo4AVXxWqMIJOqmzT4XFYlWuU/edit)

1. Открыть [список владельцев](http://127.0.0.1:8001/owners/) и форму добавления. Список, карточка и создание реализованы функциями owners, owner и register.
2. В списке машин под учётной записью admin создать автомобиль, открыть его, поменять цвет и удалить тестовую запись через страницу подтверждения. Использованы ListView, DetailView, CreateView, UpdateView и DeleteView.
3. В карточке машины выбрать «Добавить период». Связь между автомобилями и владельцами реализована через ManyToManyField с промежуточной моделью Ownership.

### [Практика 2.3](https://docs.google.com/document/d/1kQ36RlRtxqpjtUtfr-WCWkuJ1SYvSG4220Ops2X0viw/edit)

1. Открыть [регистрацию](http://127.0.0.1:8001/register/). Владелец наследует AbstractUser. В форме есть дата рождения, номер паспорта, домашний адрес и национальность.
2. Войти как owner2 и сравнить [свою карточку](http://127.0.0.1:8001/owner/2) с [чужой](http://127.0.0.1:8001/owner/1). Личные данные и удостоверения видны только самому владельцу и сотрудникам.
3. В Django-admin проверить дополнительные поля в формах создания и изменения пользователя.

## Данные и тестирование

Команда seed_demo применяет Django Client к локальным маршрутам. Она создаёт суперпользователя, отправляет формы Django-admin для двух владельцев и четырёх автомобилей, затем через формы сайта добавляет ещё шесть владельцев и шесть автомобилей. Через Django-admin создаются 30 периодов. У каждого из 9 владельцев есть удостоверение и история минимум по трём машинам. Команда пропускает заполненную базу.

```sh
~/.venvs/auto-practice/bin/python manage.py test
~/.venvs/auto-practice/bin/python manage.py makemigrations --check --dry-run
```

Для запуска с собственным сервером PostgreSQL создайте пустую базу UTF-8. Задайте переменные POSTGRES_DB, POSTGRES_HOST, POSTGRES_PORT, POSTGRES_USER, POSTGRES_PASSWORD и DJANGO_SECRET_KEY. Нужна возможность установить btree_gist в базе, а для тестов — создать тестовую базу.

```sh
python3.10 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python manage.py migrate
export AUTO_DEMO=1
python manage.py seed_demo
python manage.py runserver 127.0.0.1:8001
```
