#!/bin/bash
echo "🛑 Остановка..."
docker-compose down --remove-orphans
echo "✅ Остановлено"
