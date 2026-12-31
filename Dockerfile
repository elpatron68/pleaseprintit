FROM python:3.13-slim
WORKDIR /app
RUN useradd -r -u 1000 app && mkdir /data /backups && chown app /data /backups
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY static ./static
COPY templates ./templates
COPY gunicorn.conf.py app.py config.py preview.py models.py backup.py mail.py ntfy.py push.py webpush.py moonraker.py creality.py camera.py i18n.py wartung-vorgaben.csv ./
USER app
EXPOSE 8000
CMD ["gunicorn", "-b", "0.0.0.0:8000", "--threads", "8", "--timeout", "120", "--no-control-socket", "app:app"]
