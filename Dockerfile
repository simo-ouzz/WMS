FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1
ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

RUN pip install Django==5.2 djangorestframework==3.16.0 psycopg2-binary \
    whitenoise django-cors-headers django-simple-history django-extensions \
    django-import-export django-crispy-forms crispy-bootstrap4 django-filter \
    django-session-timeout jazzmin pyjwt pillow reportlab openpyxl \
    python-docx

COPY . .

RUN python manage.py collectstatic --noinput || true

EXPOSE 8001

CMD ["sh", "-c", "python manage.py migrate --noinput && python manage.py collectstatic --noinput && gunicorn --bind 0.0.0.0:8001 prolog.wsgi:application --workers 4"]