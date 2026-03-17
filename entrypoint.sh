#!/bin/sh
set -e

echo "========================================"
echo "🚀 Giveaway Bot - Запуск..."
echo "========================================"

# Инициализация БД
echo "📦 Инициализация базы данных..."
python -c "from app import init_db; init_db()"

# Проверка переменных окружения
echo ""
echo "🔧 Проверка конфигурации..."
echo "  BOT_TOKEN: ${BOT_TOKEN:-❌ НЕ ЗАДАН}"
echo "  ADMIN_IDS: ${ADMIN_IDS:-❌ НЕ ЗАДАН}"
echo "  DOMAIN: ${DOMAIN:-❌ НЕ ЗАДАН}"
echo "  BOT_AUTO_START: ${BOT_AUTO_START:-false}"
echo ""

if [ -z "$BOT_TOKEN" ]; then
    echo "⚠️  ПРЕДУПРЕЖДЕНИЕ: BOT_TOKEN не задан!"
fi
if [ -z "$ADMIN_IDS" ]; then
    echo "⚠️  ПРЕДУПРЕЖДЕНИЕ: ADMIN_IDS не задан!"
fi

# Запуск бота (если включено)
if [ "$BOT_AUTO_START" = "true" ]; then
    echo "🤖 Запуск Telegram бота..."
    python bot.py &
    BOT_PID=$!
    sleep 3
    echo "✅ Бот запущен (PID: $BOT_PID)"
else
    echo "ℹ️  Бот не запущен (BOT_AUTO_START=false)"
fi

# Запуск Flask
echo ""
echo "🌐 Запуск веб-сервера (Flask)..."
echo "========================================"
echo "✅ Все сервисы запущены!"
echo "========================================"
echo ""

exec python -c "from app import app; app.run(host='0.0.0.0', port=80, threaded=True, use_reloader=False)"
