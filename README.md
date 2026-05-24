# EduPlatform — Enterprise AI-Powered Educational Management System

## Features

- **Role-Based Dashboards**: Super Admin, Admin, Mentor, Student
- **Group & Lesson Management**: Create courses, manage schedules, track offline and online lessons
- **AI Integration (GPT-4)**: AI assistant, automated test generation, lesson planning, plagiarism detection
- **Attendance & Homework**: Face-ID/QR ready attendance, robust homework grading system
- **Gamification**: Badges, XP tracking, Group Leaderboards
- **Communication**: WebSockets-based real-time chat and notifications
- **Payments Integration**: Ready for Payme/Click integration, Tracks debts, payment history
- **Scalable Infrastructure**: Dockerized, Celery for async tasks, Redis for caching, PostgreSQL

## Architecture
- **Backend**: Django, Django REST Framework, PostgreSQL, Redis, Celery, Channels (WebSockets)
- **Frontend**: Next.js 14, TailwindCSS, Zustand (planned/ready for integration)
- **Deployment**: Docker Compose, Nginx, Gunicorn/Uvicorn

## Setup Instructions

### Prerequisites
- Docker and Docker Compose installed
- Node.js 18+ (for frontend development)

### 1. Backend Setup

```bash
# Clone the project and navigate to the root directory
cd d:\Projects and data\lms

# Copy the environment file
cp .env.example .env
# Edit .env and provide your secret keys, DB passwords, and OpenAI API keys

# Start the services using Docker Compose
docker-compose up -d --build

# Run migrations
docker-compose exec backend python manage.py migrate

# Create a superuser
docker-compose exec backend python manage.py createsuperuser

# Load any seed data if applicable (optional)
# docker-compose exec backend python manage.py loaddata seed.json
```

### 2. Frontend Setup
*(Frontend uses Next.js 14 and TailwindCSS)*

```bash
cd frontend
npm install
npm run dev
```

### Accessing the Application
- **Frontend Dashboard**: `http://localhost:3000`
- **Backend API Docs (Swagger)**: `http://localhost:8000/api/docs/`
- **Django Admin Panel**: `http://localhost:8000/admin/`

## Production Deployment
For production, utilize the production-ready configurations provided:
```bash
docker-compose -f docker-compose.yml -f docker-compose.prod.yml up -d --build
```
Ensure you have set `DJANGO_SETTINGS_MODULE=config.settings.production` and updated your Nginx configurations (`nginx/nginx.conf`) with your domain names and SSL certificates (via Let's Encrypt / Certbot).
