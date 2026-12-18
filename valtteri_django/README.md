# Django Polls Project (Tutorial Parts 1-7)

Complete implementation of the official Django Tutorial (Parts 1 through 7)
with generic class-based views, atomic voting via `F()`, automated unit and
view tests, static assets, customized Django Admin, SQLite JSON backups
(`polls.json` and `all.json`), and MySQL database configuration.

> **GitHub submission note:** Rename this directory from `yourname_django` to
> `<yourname>_django` before pushing if required by your course instructions.

## Project Structure

- `mysite/` - Django project configuration (`settings.py`, `urls.py`)
- `polls/` - Polls application (models, generic views, URLs, templates,
  static files, admin customization, migrations, and automated tests)
- `templates/admin/base_site.html` - Custom Django Admin header override
- `polls.json` - UTF-8 JSON fixture backup of the `polls` app data
- `all.json` - Full UTF-8 JSON backup of the SQLite database
- `requirements.txt` - Python dependencies (`Django`, `mysqlclient`)

## 1. Environment Setup

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

On Ubuntu/Debian servers (such as an Azure VM), install the MySQL client build
dependencies before `pip install -r requirements.txt`:

```bash
sudo apt update
sudo apt install -y mysql-server pkg-config default-libmysqlclient-dev build-essential
```

## 2. MySQL Database Setup

Open the MySQL shell as root (`sudo mysql`) and create the database and user
matching `mysite/settings.py`:

```sql
CREATE DATABASE djangodb CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'django_user'@'localhost' IDENTIFIED BY 'django_password';
GRANT ALL PRIVILEGES ON djangodb.* TO 'django_user'@'localhost';
FLUSH PRIVILEGES;
EXIT;
```

## 3. Migrate, Create Superuser, and Restore Data

Apply database migrations, create an admin account, and load the backed-up
poll fixtures into MySQL:

```bash
python3 manage.py migrate
python3 manage.py createsuperuser
python3 manage.py loaddata polls.json
```

Verify the imported records:

```bash
python3 manage.py shell -c "from polls.models import Question, Choice; print(Question.objects.count(), Choice.objects.count())"
```

## 4. Run Automated Tests & Development Server

Run the full `polls` test suite (15 tests covering models, index/detail/results
views, voting, static assets, and custom admin branding):

```bash
python3 manage.py test polls
```

Start the development server:

```bash
python3 manage.py runserver
```

- Polls app: `http://127.0.0.1:8000/polls/`
- Admin panel: `http://127.0.0.1:8000/admin/`

### Deployment & Local SQLite Notes

- **Azure VM deployment:** Add your VM's public IP address or domain name to
  `ALLOWED_HOSTS` in `mysite/settings.py` (or set `ALLOWED_HOSTS = ["*"]` for
  temporary testing) and run `python3 manage.py runserver 0.0.0.0:8000`.
- **Running locally without MySQL:** Comment out the MySQL `DATABASES` block
  in `mysite/settings.py` and uncomment the SQLite3 `DATABASES` block directly
  beneath it.

