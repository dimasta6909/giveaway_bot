# Установка Giveaway Bot

## Требования

- Docker
- Docker Compose
- 1 ГБ RAM
- 1 ядро CPU

## Шаг 1: Подготовка

```bash
mkdir -p /opt/giveaway_bot
cd /opt/giveaway_bot
```

## Шаг 2: Загрузка файлов

Скопируй файлы проекта в `/opt/giveaway_bot`

## Шаг 3: Настройка

```bash
cp .env.docker .env
nano .env
```

**Заполни обязательно:**
```
BOT_TOKEN=123456:ABC-DEF1234ghIkl-zyx57W2v1u123ew11
ADMIN_IDS=123456789
```

## Шаг 4: Запуск

```bash
chmod +x *.sh
./start.sh
```

## Шаг 5: Проверка

```bash
docker-compose ps
docker-compose logs
```

## Решение проблем

### Ошибка Permission Denied
```bash
chmod -R 777 data logs config
```

### Бот не запускается
```bash
# Проверь токен в .env
# Установи BOT_AUTO_START=true
docker-compose restart
```

### Сайт не открывается
```bash
# Проверь порт 80
netstat -tlnp | grep :80
# Проверь логи
docker-compose logs app
```
