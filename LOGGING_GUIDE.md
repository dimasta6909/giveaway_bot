# 📋 Руководство по логированию - Giveaway Bot

## 📁 Структура логов

```
logs/
├── app.log         # Логи Flask приложения
├── bot.log         # Логи Telegram бота
├── db.log          # Логи базы данных
└── telegram.log    # Логи Telegram API запросов
```

---

## 🔧 Просмотр логов

### Docker режим

#### Все логи в реальном времени
```bash
docker logs -f giveaway_app
docker logs -f giveaway_bot
docker logs -f giveaway_nginx
```

#### Логи за последние 5 минут
```bash
docker logs --tail 100 --since 5m giveaway_app
```

#### Логи с временными метками
```bash
docker logs -t --tail 200 giveaway_app
```

#### Логи в файл
```bash
docker logs --tail 1000 giveaway_app > app_logs.txt 2>&1
```

#### Все логи одновременно (в разных терминалах)
```bash
# Терминал 1 - App
docker logs -f giveaway_app

# Терминал 2 - Bot
docker logs -f giveaway_bot

# Терминал 3 - Nginx
docker logs -f giveaway_nginx
```

### Локальный режим

#### Просмотр логов в реальном времени
```bash
# Linux/Mac
tail -f logs/app.log
tail -f logs/bot.log
tail -f logs/db.log
tail -f logs/telegram.log

# Windows PowerShell
Get-Content logs/app.log -Wait -Tail 50
Get-Content logs/bot.log -Wait -Tail 50
```

#### Поиск в логах
```bash
# Linux/Mac
grep "ERROR" logs/app.log
grep "publish" logs/app.log | tail -20

# Windows PowerShell
Select-String -Path logs/app.log -Pattern "ERROR" | Select-Object -Last 20
```

---

## 📊 Уровни логирования

| Уровень | Описание | Пример |
|---------|----------|--------|
| `DEBUG` | Отладочная информация | "Пользователь создан: user_id=123" |
| `INFO` | Общая информация | "✅ Пользователь присоединился к розыгрышу" |
| `WARNING` | Предупреждения | "Попытка участия без user_id" |
| `ERROR` | Ошибки | "❌ Ошибка публикации: Bot was blocked" |
| `CRITICAL` | Критические ошибки | "BOT_TOKEN не задан!" |

---

## 🎯 Что логируется

### Flask приложение (app.log)

#### Запросы
```
2026-02-25 19:30:15 | app | INFO     | Запрос на публикацию розыгрыша #5 в канал
2026-02-25 19:30:16 | app | INFO     | 📤 Публикация в @durov: Мега розыгрыш
2026-02-25 19:30:17 | app | INFO     | ✅ Опубликовано в @durov, message_id=123
```

#### Пользователи
```
2026-02-25 19:30:10 | app | INFO     | ✅ Пользователь 1459018345 присоединился к розыгрышу #5
2026-02-25 19:30:12 | app | INFO     | ❌ Пользователь 1459018345 покинул розыгрыш #5
```

#### Ошибки
```
2026-02-25 19:30:20 | app | ERROR    | ❌ Ошибка публикации: chat not found
2026-02-25 19:30:25 | app | WARNING  | Несанкционированная попытка публикации
```

### Telegram бот (bot.log)

#### Команды
```
2026-02-25 19:30:05 | bot | INFO     | Command /start from user: 1459018345 (@username)
2026-02-25 19:30:06 | bot | INFO     | Ответ отправлен пользователю 1459018345
```

#### Запуск
```
2026-02-25 19:30:00 | bot | INFO     | ==================================================
2026-02-25 19:30:00 | bot | INFO     | Giveaway Bot starting...
2026-02-25 19:30:00 | bot | INFO     | ==================================================
2026-02-25 19:30:01 | bot | INFO     | 🤖 Bot started: @giveaway_bot (ID: 123456789)
```

### База данных (db.log)

#### Инициализация
```
2026-02-25 19:30:00 | database | INFO     | Инициализация базы данных...
2026-02-25 19:30:00 | database | DEBUG    | Таблица проверена: users
2026-02-25 19:30:00 | database | DEBUG    | Таблица проверена: giveaways
2026-02-25 19:30:00 | database | INFO     | ✅ База данных успешно инициализирована
```

#### Операции
```
2026-02-25 19:30:10 | database | DEBUG    | Пользователь Создан: user_id=1459018345
2026-02-25 19:30:15 | database | INFO     | Реферал: 987654321 приглашён пользователем 1459018345
```

### Telegram API (telegram.log)

#### Проверка подписки
```
2026-02-25 19:30:12 | telegram | DEBUG    | Проверка подписки: user_id=1459018345, channel=@durov
2026-02-25 19:30:13 | telegram | DEBUG    | Статус пользователя 1459018345 в @durov: member, подписан: True
```

#### Ошибки API
```
2026-02-25 19:30:20 | telegram | ERROR    | Ошибка: бот не админ в канале @private_channel
2026-02-25 19:30:25 | telegram | ERROR    | Ошибка: недействительный токен бота
```

---

## 🔍 Поиск проблем

### Публикация не работает
```bash
# Ищем ошибки публикации
docker logs giveaway_app 2>&1 | grep -i "publish\|ошибка\|error"

# Проверяем Telegram API ответы
docker logs giveaway_app 2>&1 | grep "Telegram API"
```

### Пользователь не может участвовать
```bash
# Ищем действия пользователя
docker logs giveaway_app 2>&1 | grep "user_id=1459018345"

# Проверяем проверку подписки
docker logs giveaway_app 2>&1 | grep "Проверка подписки"
```

### Бот не отвечает
```bash
# Проверяем статус бота
docker logs giveaway_bot 2>&1 | grep "Bot started\|error\|crashed"

# Проверяем команды
docker logs giveaway_bot 2>&1 | grep "Command"
```

---

## 📈 Анализ статистики

### Количество запросов
```bash
# Подсчёт запросов за период
docker logs giveaway_app 2>&1 | grep "INFO" | wc -l
```

### Ошибки по типам
```bash
# Группировка ошибок
docker logs giveaway_app 2>&1 | grep "ERROR" | sort | uniq -c | sort -rn
```

### Активность пользователей
```bash
# Топ пользователей
docker logs giveaway_app 2>&1 | grep "user_id=" | \
  sed 's/.*user_id=\([0-9]*\).*/\1/' | sort | uniq -c | sort -rn | head -10
```

---

## ⚙️ Настройка уровня логирования

### В коде (logger_config.py)
```python
# Изменить уровень логирования
LOG_LEVEL = logging.DEBUG  # Больше деталей
LOG_LEVEL = logging.INFO   # Стандартно
LOG_LEVEL = logging.WARNING  # Только предупреждения
```

### В Docker (docker-compose.yml)
```yaml
environment:
  - LOG_LEVEL=DEBUG  # Можно переопределить
```

---

## 💡 Советы

1. **Регулярно чистите логи**
   ```bash
   # Очистка старых логов
   docker logs --tail 0 giveaway_app
   ```

2. **Используйте grep для поиска**
   ```bash
   # Поиск по времени
   docker logs --since 1h giveaway_app | grep "ERROR"
   ```

3. **Сохраняйте важные логи**
   ```bash
   # Экспорт ошибок за период
   docker logs --since 2026-02-25T00:00:00 \
     --until 2026-02-25T23:59:59 \
     giveaway_app 2>&1 | grep ERROR > errors_feb25.txt
   ```

4. **Мониторинг в реальном времени**
   ```bash
   # Утилита lnav для удобного просмотра
   sudo apt install lnav
   lnav logs/app.log logs/bot.log logs/db.log
   ```

---

## 🚀 Быстрый доступ

### Все команды для проверки
```bash
# Статус контейнеров
docker ps -a | grep giveaway

# Логи app (последнее)
docker logs --tail 50 giveaway_app

# Логи bot (последнее)
docker logs --tail 50 giveaway_bot

# Логи nginx (последнее)
docker logs --tail 50 giveaway_nginx

# Все логи вместе
docker logs giveaway_app 2>&1 | tail -100
docker logs giveaway_bot 2>&1 | tail -100
```

---

**Полная система логирования готова! 🎉**
