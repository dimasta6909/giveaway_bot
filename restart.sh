#!/bin/bash
echo "🔄 Перезапуск..."
docker-compose restart
echo "✅ Готово"
docker-compose ps
