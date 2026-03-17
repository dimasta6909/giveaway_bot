# ⚡ Быстрый старт

## 🚀 Запуск (выберите вариант)

### Вариант 1: Docker (рекомендуется)
```bash
cd c:\Users\SzeaZ\Desktop\giveaway_bot
docker-compose up -d
docker-compose logs -f
```

### Вариант 2: Локально (2 терминала)
```bash
# Терминал 1
python app.py

# Терминал 2
python bot.py
```

---

## 📋 Настройка .env (обязательно!)

```env
BOT_TOKEN=получить_в_BotFather
ADMIN_IDS=ваш_id_из_userinfobot
ADMIN_USERNAME=admin
ADMIN_PASSWORD=ваш_пароль
DOMAIN=localhost
```

---

## 🧪 Быстрое тестирование

### 1. Проверка API
```bash
curl http://localhost/health
```

### 2. Админ-панель
- URL: http://localhost/admin
- Логин: `admin`
- Пароль: из .env

### 3. Telegram бот
- Откройте бота
- Нажмите `/start`
- Нажмите "📱 Мои розыгрыши"

---

## 🔍 Логи

```bash
# Docker
docker logs -f giveaway_app
docker logs -f giveaway_bot

# Локально
Get-Content logs/app.log -Wait
Get-Content logs/bot.log -Wait
```

---

## 🛠️ Команды Docker

```bash
# Статус
docker-compose ps

# Логи
docker-compose logs -f

# Перезапуск
docker-compose restart

# Остановка
docker-compose down

# Запуск
docker-compose up -d
```

---

## 📊 Проверка работы

1. ✅ Health check: http://localhost/health
2. ✅ Админка: http://localhost/admin
3. ✅ Бот: /start в Telegram
4. ✅ Мини-апп: кнопка в боте

---

## 🆘 Если что-то не работает

```bash
# Проверьте .env
notepad .env

# Проверьте логи
docker-compose logs app
docker-compose logs bot

# Перезапустите
docker-compose down
docker-compose up -d
```

---

## 📚 Полная документация

- `DEPLOY.md` - Развёртывание
- `LOGGING_GUIDE.md` - Логи
- `FUNCTIONS_CHECK.md` - Проверка функций
- `IMPORTS_CHECK.md` - Проверка импортов
