# Django Online Voting System (Enterprise Monolith)

A secure, transactional, monolithic Online Voting System built with Django and Tailwind CSS. This project was designed to demonstrate production-grade backend engineering principles, focusing on database-level data integrity, race condition prevention, and strict Role-Based Access Control (RBAC).

## 🚀 Key Features & Architectural Highlights

### 🛡️ Financial-Grade Transaction Safety
The core voting pipeline is wrapped in `transaction.atomic()` with `select_for_update()` row-level locks. Combined with strict SQL `unique_together` constraints, the system mathematically guarantees that double-voting is impossible, even during high-concurrency race conditions.

### 🔒 Comprehensive Security Posture
- **Password Hashing**: Employs PBKDF2 with SHA256 hashing for all user, voter, and candidate profiles.
- **Form Validation Pipelines**: Zero raw `request.POST` extraction. All data passes through rigorous Django Form coercion and validation pipelines to prevent data injection.
- **Route Protection**: Declarative RBAC decorators (`@user_passes_test(is_admin)`) hook into the middleware pipeline to intercept and bounce unauthorized access attempts.
- **Production Hardening**: Enforces `SECURE_SSL_REDIRECT`, `SECURE_HSTS_SECONDS`, and secure session cookies in production environments.

### ⚡ Optimized ORM Execution
Solves the infamous N+1 query problem commonly found in beginner Django projects. Dashboards utilize `select_related()` for SQL `INNER JOIN`s and `annotate()` with `Count` for hyper-efficient SQL `GROUP BY` aggregations directly at the database engine level.

### 🎨 Premium UI/UX (Tailwind CSS)
The frontend utilizes a robust Tailwind CSS (CDN) design system, completely overhauling primitive table layouts into modern, responsive, glassmorphic card layouts with intuitive server-side flash message integration.

## 🛠️ Technology Stack
- **Backend Framework:** Django (Python)
- **Database:** SQLite (Easily swappable to PostgreSQL)
- **Frontend:** Django Templates, HTML5, Vanilla CSS, Tailwind CSS (CDN)
- **Testing:** `django.test.TestCase` (Automated Integration Testing)

## ⚙️ Local Development Setup

1. **Clone the repository:**
   ```bash
   git clone https://github.com/yourusername/django-online-voting.git
   cd django-online-voting
   ```

2. **Create a virtual environment:**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies:**
   *(Ensure you have `django` and `python-dotenv` installed)*
   ```bash
   pip install django python-dotenv
   ```

4. **Set up Environment Variables:**
   Create a `.env` file in the root directory (alongside `manage.py`):
   ```env
   DEBUG=True
   SECRET_KEY=your_development_secret_key_here
   ALLOWED_HOSTS=127.0.0.1,localhost
   ```

5. **Run Migrations & Tests:**
   ```bash
   python manage.py makemigrations application
   python manage.py migrate
   python manage.py test application
   ```

6. **Create a Superuser & Run Server:**
   ```bash
   python manage.py createsuperuser
   python manage.py runserver
   ```
   Navigate to `http://127.0.0.1:8000` to access the application.

## 📖 Educational Documentation
This repository contains extensive in-code documentation (Docstrings) specifically written to explain the *Why* behind architectural choices, making it an excellent learning resource for developers transitioning from beginner to intermediate Django engineering.
