# 🎯 Настройка логирования завершена!

## ✅ Что было сделано

### 1. Создана единая система логирования (`logger_config.py`)
- 4 отдельных логгера для разных компонентов
- Логирование в консоль и в файлы
- Уровни: DEBUG, INFO, WARNING, ERROR, CRITICAL

### 2. Обновлены компоненты

#### Flask приложение (`app.py`)
- ✅ Логирование инициализации БД
- ✅ Логирование создания/обновления пользователей
- ✅ Логирование проверки подписки Telegram
- ✅ Логирование участия в розыгрышах (join/leave)
- ✅ Логирование публикации в каналы (с деталями Telegram API)
- ✅ Логирование выбора победителей
- ✅ Логирование ошибок с trace

#### Telegram бот (`bot.py`)
- ✅ Полное логирование всех команд
- ✅ Логирование запуска/остановки
- ✅ Логирование ответов пользователям
- ✅ Логирование несанкционированного доступа

### 3. Обновлена Docker конфигурация
- ✅ Добавлен отдельный сервис для бота
- ✅ Увеличен размер логов до 10MB
- ✅ Добавлено 3 файла ротации логов
- ✅ Сетевая изоляция компонентов

---

## 📁 Структура файлов логов

```
giveaway_bot/
├── logs/
│   ├── app.log         # Логи Flask приложения
│   ├── bot.log         # Логи Telegram бота
│   ├── db.log          # Логи базы данных
│   └── telegram.log    # Логи Telegram API
├── logger_config.py    # Конфигурация логирования
├── app.py              # Приложение с логированием
├── bot.py              # Бот с логированием
└── LOGGING_GUIDE.md    # Полная документация
```

---

## 🚀 Просмотр логов

### Docker режим

```bash
# Логи Flask приложения
docker logs -f giveaway_app

# Логи Telegram бота
docker logs -f giveaway_bot

# Логи Nginx
docker logs -f giveaway_nginx

# Все логи с временными метками
docker logs -t --tail 100 giveaway_app
```

### Локальный режим

```bash
# Просмотр в реальном времени
tail -f logs/app.log
tail -f logs/bot.log

# Windows PowerShell
Get-Content logs/app.log -Wait -Tail 50
```

---

## 📊 Примеры логов

### Публикация в канал
```
2026-02-25 19:30:15 | app | INFO     | Запрос на публикацию розыгрыша #5 в канал
2026-02-25 19:30:15 | app | INFO     | WebApp URL: https://prizehub.ru:8443/user/giveaway/5
2026-02-25 19:30:15 | app | INFO     | Публикация сообщения в канал @durov
2026-02-25 19:30:15 | app | INFO     | 📤 Публикация в @durov: Мега розыгрыш iPhone
2026-02-25 19:30:16 | app | INFO     | 📊 Telegram API ответ: {'ok': True, 'result': {...}}
2026-02-25 19:30:16 | app | INFO     | ✅ Опубликовано в @durov, message_id=123
```

### Участие в розыгрыше
```
2026-02-25 19:30:10 | app | INFO     | ✅ Пользователь 1459018345 присоединился к розыгрышу #5
2026-02-25 19:30:12 | database | DEBUG | Пользователь Создан: user_id=1459018345
```

### Проверка подписки
```
2026-02-25 19:30:12 | telegram | DEBUG | Проверка подписки: user_id=1459018345, channel=@durov
2026-02-25 19:30:13 | telegram | DEBUG | Статус пользователя 1459018345 в @durov: member, подписан: True
```

### Команды бота
```
2026-02-25 19:30:05 | bot | INFO     | Command /start from user: 1459018345 (@username)
2026-02-25 19:30:06 | bot | INFO     | Ответ отправлен пользователю 1459018345
```

---

## 🔍 Поиск проблем

### Публикация не работает
```bash
docker logs giveaway_app 2>&1 | grep -i "publish\|ошибка\|error"
```

### Бот не отвечает
```bash
docker logs giveaway_bot 2>&1 | grep "Bot started\|error\|crashed"
```

### Ошибки базы данных
```bash
docker logs giveaway_app 2>&1 | grep "database\|sqlite"
```

---

## 📈 Мониторинг активности

### Топ пользователей
```bash
docker logs giveaway_app 2>&1 | grep "user_id=" | \
  sed 's/.*user_id=\([0-9]*\).*/\1/' | sort | uniq -c | sort -rn | head -10
```

### Количество ошибок
```bash
docker logs giveaway_app 2>&1 | grep "ERROR" | wc -l
```

### Активность за час
```bash
docker logs --since 1h giveaway_app 2>&1 | grep "INFO" | wc -l
```

---

## ⚙️ Настройка

### Изменить уровень логирования
В `logger_config.py`:
```python
LOG_LEVEL = logging.DEBUG  # Подробные логи
LOG_LEVEL = logging.INFO   # Стандартно
LOG_LEVEL = logging.WARNING  # Только ошибки
```

### Размер логов
В `docker-compose.yml`:
```yaml
logging:
  options:
    max-size: "50m"    # Максимальный размер
    max-file: "5"      # Количество файлов
```

---

## 📞 Быстрые команды

```bash
# Проверка статуса
docker ps | grep giveaway

# Просмотр последних 50 строк
docker logs --tail 50 giveaway_app
docker logs --tail 50 giveaway_bot

# Логи за последние 5 минут
docker logs --since 5m giveaway_app

# Экспорт логов в файл
docker logs giveaway_app > app_logs.txt 2>&1

# Очистка логов
docker logs --tail 0 giveaway_app
```

---

## ✅ Чеклист

- [x] Создан `logger_config.py` с 4 логгерами
- [x] Обновлён `app.py` с полным логированием
- [x] Обновлён `bot.py` с полным логированием
- [x] Обновлён `docker-compose.yml` с сервисом бота
- [x] Обновлён `Dockerfile` с поддержкой логов
- [x] Создан `LOGGING_GUIDE.md` с документацией
- [x] Все файлы проверены на синтаксис

---

**Полная система логирования готова к использованию! 🎉**

Для просмотра логов используйте:
```bash
docker logs -f giveaway_app
docker logs -f giveaway_bot
```
