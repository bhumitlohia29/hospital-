# Hospital Receptionist & Emergency Management System

Django 5/6 + DRF + PostgreSQL/SQLite + Bootstrap 5 + Leaflet + Gemini AI + MSG91/SendGrid

## Quick start (dev - SQLite, no extra setup)
```bash
pip install -r requirements.txt
cp .env.example .env
python manage.py makemigrations
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```
Open: http://127.0.0.1:8000/ | Admin dash: /admin-dashboard/ | SOS: /sos/ | Map: /map/ | Driver: /driver/ | API docs: /api/docs/

## Seed demo data (optional)
```bash
python manage.py shell
```
```python
from apps.admin_panel.models import Doctor, TimeSlot, Service
from datetime import date, time
d = Doctor.objects.create(name='Dr. Sharma', specialization='Cardiologist', qualifications='MBBS, MD', experience_years=12, consultation_fee=800)
TimeSlot.objects.create(doctor=d, date=date.today(), start_time=time(10,0), end_time=time(10,30))
Service.objects.create(name='Blood Test', price=300, description='CBC')
```

## Env vars
See `.env.example`: `GEMINI_API_KEY`, `MSG91_AUTH_KEY`, `SENDGRID_API_KEY`, `POSTGRES_*`.
- Without keys: chatbot uses rule-based Hindi/English fallback, SMS/Email are mocked (logged).
- Without `POSTGRES_DB`: SQLite `db.sqlite3` is used.

## APIs
- POST /api/auth/register/ (username, password, phone)
- POST /api/auth/login/ (JWT)
- GET/POST /api/patient/appointments/
- PUT /api/patient/appointments/<id>/ (action: cancel)
- POST /api/patient/sos/
- GET /api/admin/appointments/ | PUT /api/admin/appointments/<id>/approve|reject/ | GET /api/admin/analytics/
- POST /api/emergency/request/ | GET /api/emergency/requests/ | PUT /api/emergency/requests/<id>/assign/
- GET /api/emergency/ambulance/<id>/location/ | GET /api/driver/assignments/ | PUT /api/driver/assignments/<id>/status/ | POST /api/driver/location/
- POST /api/chatbot/ {message}
- GET /api/notifications/

## Docker (PostgreSQL + Gunicorn + Nginx)
```bash
docker compose up --build
```

## Mobile-first
Bootstrap 5 grid, hamburger offcanvas (<768px), 44px+ touch targets, swipe-left to cancel appointment cards, viewport meta, PWA manifest + service worker.

## Notes
- Maps: Leaflet + OpenStreetMap (free, no key).
- Animations: GSAP (cards, SOS pulse).
- Charts: Chart.js on admin dashboard.
