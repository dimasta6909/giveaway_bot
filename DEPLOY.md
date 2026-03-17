# 🚀 Полная инструкция по запуску и тестированию

## Вариант 1: Локальный запуск (для тестирования)

### 1. Подготовка

```bash
# Перейдите в директорию проекта
cd c:\Users\SzeaZ\Desktop\giveaway_bot

# Проверьте Python (нужен 3.8+)
python --version

# Установите зависимости
pip install -r requirements.txt
```

### 2. Настройка .env

```bash
# Скопируйте пример
copy .env.example .env

# Отредактируйте .env (блокнотом или редактором)
notepad .env
```

**Минимальная конфигурация .env:**
```env
# Токен бота из @BotFather
BOT_TOKEN=1234567890:AABBccDDeeFFggHHiiJJkkLLmmNNooP

# Ваш Telegram ID (узнать в @userinfobot)
ADMIN_IDS=1459018345

# Пароль для админ-панели
ADMIN_USERNAME=admin
ADMIN_PASSWORD=ваш_пароль

# Домен или IP
DOMAIN=localhost

# Секретный ключ
SECRET_KEY=любой_секретный_ключ
```

### 3. Запуск (2 терминала)

**Терминал 1 - Flask приложение:**
```bash
python app.py
```

**Терминал 2 - Telegram бот:**
```bash
python bot.py
```

### 4. Проверка работы

**Откройте в браузере:**
- http://localhost/admin - Админ-панель
- http://localhost/health - Проверка API

**Логин/пароль по умолчанию:**
- Логин: `admin`
- Пароль: `admin123` (или ваш из .env)

---

## Вариант 2: Docker (рекомендуется для продакшена)

### 1. Подготовка

```bash
# Проверьте Docker
docker --version
docker-compose --version

# Перейдите в директорию проекта
cd c:\Users\SzeaZ\Desktop\giveaway_bot
```

### 2. Настройка .env

```bash
# Скопируйте пример
copy .env.example .env

# Отредактируйте
notepad .env
```

**Конфигурация для Docker:**
```env
BOT_TOKEN=1234567890:AABBccDDeeFFggHHiiJJkkLLmmNNooP
ADMIN_IDS=1459018345
ADMIN_USERNAME=admin
ADMIN_PASSWORD=ваш_пароль_для_админки
DOMAIN=ваш_ip_или_домен
SECRET_KEY=секретный_ключ
BOT_AUTO_START=true
```

### 3. Запуск Docker

```bash
# Запуск всех сервисов
docker-compose up -d

# Проверка статуса
docker-compose ps

# Просмотр логов
docker-compose logs -f app
docker-compose logs -f bot
```

### 4. Остановка

```bash
# Остановить всё
docker-compose down

# Остановить и удалить тома (БД!)
docker-compose down -v
```

---

## 📋 Тестирование функционала

### 1. Проверка API

```bash
# Health check
curl http://localhost/health

# Должно вернуть:
# {"status":"ok","timestamp":"2026-02-25T19:00:00.000000"}
```

### 2. Тест админ-панели

1. Откройте http://localhost/admin
2. Войдите (admin / ваш_пароль)
3. Создайте розыгрыш:
   - Название: "Тестовый розыгрыш"
   - Призы: "Приз 1, Приз 2"
   - Победителей: 2
   - Канал: `@your_channel` (или оставьте пустым)

### 3. Тест публикации в канал

**В админ-панели:**
1. Создайте розыгрыш
2. Нажмите на розыгрыш
3. Нажмите "📣 Опубликовать в канал"
4. Введите username канала (например, `@durov`)
5. Проверьте канал - должно появиться сообщение

**Проверка логов:**
```bash
docker logs giveaway_app 2>&1 | grep "Публикация"
```

### 4. Тест мини-апп в Telegram

1. Откройте вашего бота в Telegram
2. Нажмите `/start`
3. Нажмите "📱 Мои розыгрыши"
4. Должны отобразиться активные розыгрыши

### 5. Тест участия

1. В мини-апп выберите розыгрыш
2. Нажмите "🎁 Участвовать"
3. Проверьте в админ-панели - участник должен появиться

### 6. Тест выбора победителей

**В админ-панели:**
1. Откройте розыгрыш с участниками
2. Нажмите "🎲 Выбрать победителей"
3. **Автовыбор:** нажмите "🎲 Автовыбор"
4. **Ручной выбор:** кликните на участников → "✅ Выбрать"
5. Проверьте результаты

---

## 🔍 Проверка логов

### Docker

```bash
# Все логи в реальном времени
docker-compose logs -f

# Только приложение
docker logs -f giveaway_app

# Только бот
docker logs -f giveaway_bot

# Последние 100 строк
docker logs --tail 100 giveaway_app

# С временными метками
docker logs -t giveaway_app

# Поиск ошибок
docker logs giveaway_app 2>&1 | grep -i "error"
```

### Локально

```bash
# Логи в файлах
Get-Content logs/app.log -Wait -Tail 50
Get-Content logs/bot.log -Wait -Tail 50

# Linux/Mac
tail -f logs/app.log
tail -f logs/bot.log
```

---

## 🚀 Запуск на сервере (VPS)

### 1. Подготовка сервера

```bash
# Подключитесь к серверу
ssh user@your-server-ip

# Обновите систему
sudo apt update && sudo apt upgrade -y

# Установите Docker
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh

# Установите Docker Compose
sudo curl -L "https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
sudo chmod +x /usr/local/bin/docker-compose

# Проверьте
docker --version
docker-compose --version
```

### 2. Загрузка проекта

```bash
# Создайте директорию
sudo mkdir -p /opt/giveaway_bot
sudo chown $USER:$USER /opt/giveaway_bot

# Загрузите файлы (SCP или Git)
# Вариант 1 - Git
cd /opt/giveaway_bot
git clone <your-repo> .

# Вариант 2 - SCP (локально)
scp -r c:\Users\SzeaZ\Desktop\giveaway_bot\* user@server:/opt/giveaway_bot/
```

### 3. Настройка

```bash
cd /opt/giveaway_bot

# Создайте .env
nano .env
```

**Конфигурация для сервера:**
```env
BOT_TOKEN=1234567890:AABBccDDeeFFggHHiiJJkkLLmmNNooP
ADMIN_IDS=ваш_id
ADMIN_USERNAME=admin
ADMIN_PASSWORD=очень_сложный_пароль
DOMAIN=ваш-ip-или-домен
SECRET_KEY=очень_секретный_ключ
BOT_AUTO_START=true
```

### 4. Запуск

```bash
# Запустите Docker Compose
docker-compose up -d

# Проверьте статус
docker-compose ps

# Проверьте логи
docker-compose logs -f
```

### 5. Настройка Nginx (если нужен HTTPS)

```bash
# Создайте конфиг
sudo nano /etc/nginx/sites-available/giveaway

# Конфигурация:
server {
    listen 80;
    server_name your-domain.com;

    location / {
        proxy_pass http://localhost:8080;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}

# Включите
sudo ln -s /etc/nginx/sites-available/giveaway /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl restart nginx
```

### 6. SSL (Let's Encrypt)

```bash
# Установите Certbot
sudo apt install certbot python3-certbot-nginx -y

# Получите сертификат
sudo certbot --nginx -d your-domain.com

# Автообновление
sudo systemctl enable certbot.timer
sudo systemctl start certbot.timer
```

---

## 📊 Мониторинг

### Проверка статуса

```bash
# Статус контейнеров
docker-compose ps

# Использование ресурсов
docker stats

# Логи
docker-compose logs -f app
docker-compose logs -f bot
```

### Перезапуск

```bash
# Перезапуск всех сервисов
docker-compose restart

# Перезапуск конкретного
docker-compose restart app

# Полная пересборка
docker-compose down
docker-compose up -d --build
```

### Обновление

```bash
# Если используете Git
cd /opt/giveaway_bot
git pull
docker-compose up -d --build

# Если загрузили файлы вручную
docker-compose down
# Загрузите новые файлы
docker-compose up -d --build
```

---

## 🆘 Решение проблем

### Бот не запускается

```bash
# Проверьте токен
docker logs giveaway_bot | grep "BOT_TOKEN"

# Проверьте подключение
docker exec giveaway_bot ping api.telegram.org
```

### Публикация не работает

```bash
# Проверьте логи
docker logs giveaway_app | grep "Публикация"

# Проверьте что бот админ в канале
# Добавьте бота в канал как администратора
```

### Ошибка "Connection refused"

```bash
# Проверьте что приложение запущено
docker-compose ps

# Проверьте порты
docker-compose ps | grep app
# Должно быть :80
```

### БД не обновляется

```bash
# Запустите миграцию
docker exec giveaway_app python migrate_db.py
```

---

## ✅ Чеклист запуска

- [ ] Python установлен (3.8+)
- [ ] Зависимости установлены
- [ ] .env настроен
- [ ] BOT_TOKEN действителен
- [ ] ADMIN_IDS указан
- [ ] Приложение запущено
- [ ] Бот запущен
- [ ] Health check проходит
- [ ] Админ-панель доступна
- [ ] Бот отвечает на /start
- [ ] Публикация в канал работает
- [ ] Логи пишутся

---

**Готово! Бот запущен и работает! 🎉**
