# PolygonMigration

## Overview
PolygonMigration is a Django app that copies a programming problem from [Polygon](https://polygon.codeforces.com/) into PostgreSQL and uploads the test files to object storage. Staff users fetch a problem, set a difficulty and tags, save it, then migrate the test text and the test files.

## Features
- **Polygon Integration:** Fetch problems and test cases directly from Polygon using API keys.
- **Database Migration:** Store problem statements, metadata, and test cases in a PostgreSQL database.
- **Object storage:** Upload test files through one storage interface. `STORAGE_PROVIDER=minio` uses any S3-compatible store (MinIO, RustFS, AWS S3, or Cloudflare R2). `STORAGE_PROVIDER=azure` still uses Azure Blob Storage.
- **Tagging & Metadata:** Add, search, and manage tags and difficulty levels for each problem.
- **Admin Interface:** Manage users, problems, tags, and test cases via Django admin.
- **Custom User Model:** Email-based authentication with extended user profile fields.
- **Staff-Only Access:** Only staff users can access migration features.

## Workflow
1. **Login:** Staff users log in via `/users/login/` using their email and password.
2. **Fetch Problem:** Enter a Polygon Problem ID to fetch problem details and test cases.
3. **Review & Tag:** Review the fetched problem, select difficulty, and add tags.
4. **Migrate to Database:** Save the problem and metadata to the local database.
5. **Migrate Test Cases:** Save test text in PostgreSQL, and upload the full input and output files to storage.
6. **View & Manage:** Use the admin interface for advanced management of problems, tags, and users.

## Setup Instructions
### 1. Prerequisites
- Python 3.12
- Docker, for PostgreSQL, Redis, and MinIO
- Polygon API key and secret

### 2. Clone the Repository
```bash
git clone <repo-url>
cd Polygon-migration/PolygonMigration
```

### 3. Create and Activate a Virtual Environment
```bash
python -m venv venv
# On Windows:
venv\Scripts\activate
# On Unix/Mac:
source venv/bin/activate
```

### 4. Install Dependencies
```bash
pip install -r ../requirement.txt
```

### 5. Configure Environment Variables
Copy `PolygonMigration/.env.example` to `PolygonMigration/.env`, beside `manage.py`, and configure the following variables:
```env
SECRET_KEY=your-django-secret-key
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1

# Database
DB_NAME=your_db_name
DB_USER=your_db_user
DB_PASSWORD=your_db_password
DB_HOST=localhost
DB_PORT=5432

# Polygon API
POLYGON_API_KEY=your_polygon_api_key
POLYGON_API_SECRET=your_polygon_api_secret

# Storage. minio means any S3-compatible store.
STORAGE_PROVIDER=minio
MINIO_ENDPOINT=localhost:9000
MINIO_ACCESS_KEY=your-access-key
MINIO_SECRET_KEY=your-secret-key
MINIO_BUCKET_NAME=testcases
MINIO_SECURE=False

# Azure is used only when STORAGE_PROVIDER=azure
# AZURE_STORAGE_ACCOUNT_URL=https://<your-storage-account>.blob.core.windows.net/
# AZURE_TENANT_ID=your-tenant-id
# AZURE_CLIENT_ID=your-client-id
# AZURE_USERNAME=your-azure-username
# AZURE_PASSWORD=your-azure-password
# AZURE_CONTAINER_NAME=your-container-name

# Redis
REDIS_HOST=localhost
REDIS_PORT=6379
REDIS_PASSWORD=
REDIS_SSL=False
```

### 6. Start Postgres, Redis, and MinIO

```bash
docker run --name polygon-postgres -e POSTGRES_PASSWORD=postgres -e POSTGRES_DB=polygon_migration -p 5432:5432 -d postgres:15
docker run --name polygon-redis -p 6379:6379 -d redis:7
docker run -d --name polygon-minio -p 9000:9000 -p 9001:9001 -e MINIO_ROOT_USER=minioadmin -e MINIO_ROOT_PASSWORD=minioadmin minio/minio server /data --console-address ":9001"
```

Open `http://localhost:9001`, create a bucket named `testcases`, and put the same user and password in `MINIO_ACCESS_KEY` and `MINIO_SECRET_KEY`. This project was run against an S3-compatible store with `STORAGE_PROVIDER=minio`. The console shows files at `test_cases/{database_id}/01` and `01.a`.

`get_storage()` in `problems/storage.py` picks the provider. `minio`, `s3`, `rustfs`, and `r2` all use `S3CompatibleStorage`.

### 7. Database Setup
- Ensure PostgreSQL is running.
- **If you have not set up the database and user yet, follow these steps:**

  1. Open a terminal and access the PostgreSQL prompt (you may need to enter your system password):
     ```bash
     psql -U postgres
     ```
  2. Create a new database (replace `your_db_name` with your desired database name):
     ```sql
     CREATE DATABASE your_db_name;
     ```
  3. Create a new user (replace `your_db_user` and `your_db_password` with your desired username and password):
     ```sql
     CREATE USER your_db_user WITH PASSWORD 'your_db_password';
     ```
  4. Grant all privileges on the new database to the new user:
     ```sql
     GRANT ALL PRIVILEGES ON DATABASE your_db_name TO your_db_user;
     ```
  5. Exit the PostgreSQL prompt:
     ```sql
     \q
     ```

- Update your `.env` file with the database name, user, and password you just created.
- Run migrations:
```bash
python manage.py migrate
```

### 8. Create a Superuser
```bash
python manage.py createsuperuser
```

### 9. Collect Static Files (for production)
```bash
python manage.py collectstatic
```

### 10. Run the Development Server
```bash
python manage.py runserver
```

Access the app at [http://localhost:8000/](http://localhost:8000/)

## Usage
- **Login:** Go to `/users/login/` and log in as a staff user.
- **Main Interface:** Use the home page to fetch and migrate problems by Polygon ID.
- **Admin Panel:** Access `/admin/` for advanced management.
- **Migration:**
  - Fetch a problem by Polygon ID.
  - Select difficulty and tags.
  - Migrate to the database.
  - Click "Migrate Test Description to Database", then "Migrate Test Cases to Storage".

## Environment Variables Reference
| Variable                  | Description                                 |
|--------------------------|---------------------------------------------|
| SECRET_KEY                | Django secret key                           |
| DEBUG                     | Django debug mode (True/False)              |
| ALLOWED_HOSTS             | Comma-separated allowed hosts               |
| DB_NAME                   | PostgreSQL database name                    |
| DB_USER                   | PostgreSQL user                             |
| DB_PASSWORD               | PostgreSQL password                         |
| DB_HOST                   | PostgreSQL host                             |
| DB_PORT                   | PostgreSQL port                             |
| POLYGON_API_KEY           | Polygon API key                             |
| POLYGON_API_SECRET        | Polygon API secret                          |
| STORAGE_PROVIDER          | `minio` or `azure`. `minio` also accepts `s3`, `rustfs`, and `r2` |
| MINIO_ENDPOINT            | S3 endpoint, for example `localhost:9000`   |
| MINIO_ACCESS_KEY          | S3 access key                               |
| MINIO_SECRET_KEY          | S3 secret key                               |
| MINIO_BUCKET_NAME         | Bucket name                                 |
| MINIO_SECURE              | `True` for https, `False` for local http    |
| AZURE_STORAGE_ACCOUNT_URL | Azure account URL, only for `azure`         |
| AZURE_TENANT_ID           | Azure tenant ID, only for `azure`           |
| AZURE_CLIENT_ID           | Azure client ID, only for `azure`           |
| AZURE_USERNAME            | Azure username, only for `azure`            |
| AZURE_PASSWORD            | Azure password, only for `azure`            |
| AZURE_CONTAINER_NAME      | Azure container name, only for `azure`      |
| REDIS_HOST                | Redis host (optional)                       |
| REDIS_PORT                | Redis port (optional)                       |
| REDIS_PASSWORD            | Redis password (optional)                   |
| REDIS_SSL                 | Redis SSL (optional, True/False)            |

## Project Structure
```
PolygonMigration/
├── contents/         # Topic and content management
├── problems/         # Polygon migration logic, models, views
├── users/            # Custom user model and authentication
├── static/           # Static files (CSS, JS, etc.)
├── staticfiles/      # Collected static files (for production)
├── logs/             # Log files
├── manage.py         # Django management script
├── PolygonMigration/ # Project settings and URLs
```