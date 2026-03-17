#!/bin/bash
set -e

echo "🚀 Giveaway Bot - Запуск"

mkdir -p data logs config backups

if [ ! -f .env ]; then
    echo "📝 Создаю .env..."
    cp .env.docker .env
    echo "⚠️  Заполни .env (BOT_TOKEN, ADMIN_IDS)"
fi

echo "🛑 Остановка..."
docker-compose down --remove-orphans 2>/dev/null || true

echo "📦 Сборка..."
docker-compose build

echo "🚀 Запуск..."
docker-compose up -d

sleep 3

echo ""
echo "✅ Готово!"
docker-compose ps
echo ""
echo "🌐 http://localhost/admin"
echo "🔐 admin / admin123"
