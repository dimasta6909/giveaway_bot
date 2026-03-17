FROM python:3.11-slim

WORKDIR /app

# Установка системных зависимостей
RUN apt-get update && apt-get install -y --no-install-recommends \
    sqlite3 \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Python зависимости
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# Приложение
COPY *.py ./
COPY templates/ ./templates/
COPY static/ ./static/

# Директории для данных и логов
RUN mkdir -p /app/data /app/logs /app/config && chmod -R 777 /app

# Создаём директорию для логов внутри контейнера
RUN mkdir -p /app/logs && chmod 777 /app/logs

EXPOSE 80

# Скрипт запуска
COPY entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh

# Логирование в stdout для Docker
ENV PYTHONUNBUFFERED=1

ENTRYPOINT ["/entrypoint.sh"]
