FROM python:3.11-slim
WORKDIR /srv/nightfall
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 REBUILD_INTERVAL=90
COPY requirements.txt .
RUN pip install --no-cache-dir Flask==3.0.3
COPY app.py .
COPY app ./app
EXPOSE 5000
CMD ["python", "app.py"]
