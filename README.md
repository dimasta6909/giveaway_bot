# Giveaway Bot 🎁

Бот для проведения розыгрышей в Telegram с веб-админ панелью.

## 🚀 Возможности

- Проведение розыгрышей среди подписчиков каналов
- Веб-админ панель для управления
- Поддержка Docker и docker-compose
- Логирование событий
- База данных SQLite

## 📋 Требования

- Python 3.8+
- Docker и Docker Compose (рекомендуется)
- Токен бота из @BotFather

## ⚡ Быстрый старт

### 1. Клонирование репозитория

```bash
git clone <URL_РЕПОЗИТОРИЯ>
cd giveaway_bot
```

### 2. Настройка окружения

```bash
cp .env.example .env
nano .env  # или любой другой редактор
```

**Обязательные переменные в `.env`:**
| Переменная | Описание |
|------------|----------|
| `BOT_TOKEN` | Токен бота из @BotFather |
| `ADMIN_IDS` | Telegram ID админа (узнать в @userinfobot) |
| `SECRET_KEY` | Секретный ключ для сессий |
| `ADMIN_USERNAME` | Логин для админ-панели |
| `ADMIN_PASSWORD` | Пароль для админ-панели |

### 3. Запуск через Docker (рекомендуется)

```bash
docker-compose up -d
```

### 4. Запуск без Docker

```bash
pip install -r requirements.txt
python bot.py
python app.py
```

## 🔧 Управление

```bash
./start.sh      # Запуск контейнеров
./stop.sh       # Остановка контейнеров
./restart.sh    # Перезапуск контейнеров
docker-compose logs -f  # Просмотр логов
```

## 🌐 Доступ

- **Админ-панель:** http://IP_сервера/admin
- **Логин:** значение `ADMIN_USERNAME` из `.env`
- **Пароль:** значение `ADMIN_PASSWORD` из `.env`

## 📁 Структура проекта

```
giveaway_bot/
├── bot.py           # Основной файл бота
├── app.py           # Веб-админ панель
├── database.py      # Работа с базой данных
├── config/          # Конфигурация
├── templates/       # HTML шаблоны
├── static/          # CSS, JS, изображения
├── logs/            # Логи (не коммитится)
└── data/            # Данные (не коммитится)
```

## 📚 Документация

- [DEPLOY.md](DEPLOY.md) — Полная инструкция по развёртыванию
- [QUICKSTART.md](QUICKSTART.md) — Быстрый старт
- [SSL_SETUP.md](SSL_SETUP.md) — Настройка SSL

## ⚠️ Важно

- **Никогда не коммитьте файл `.env`** — он содержит чувствительные данные
- **Никогда не коммитьте `giveaway.db`** — база данных содержит пользовательские данные
- Файлы `.env` и `giveaway.db` добавлены в `.gitignore`

## 📄 Лицензия

MIT
