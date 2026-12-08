FROM python:3.11-slim

WORKDIR /app

# Install dependencies first for better layer caching
COPY app/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY app/ .

EXPOSE 5000

# gunicorn runs the Flask app (app.py defines `app`)
CMD ["gunicorn", "-w", "2", "-b", "0.0.0.0:5000", "app:app"]
