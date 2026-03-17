# 🔐 Настройка HTTPS с Let's Encrypt

## Вариант 1: Автоматическая установка Certbot

```bash
# Установка Certbot
sudo apt update
sudo apt install certbot python3-certbot-nginx -y

# Получение сертификата
sudo certbot --nginx -d ваш-домен.ru

# Автоматическое обновление
sudo certbot renew --dry-run
```

## Вариант 2: Ручная установка SSL

### 1. Получение сертификатов

```bash
# Создаем директорию
mkdir -p nginx/ssl

# Генерируем самоподписанный сертификат (для тестов)
openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
  -keyout nginx/ssl/selfsigned.key \
  -out nginx/ssl/selfsigned.crt \
  -subj "/C=RU/ST=Moscow/L=Moscow/O=GiveawayBot/CN=localhost"
```

### 2. Для продакшена используйте Let's Encrypt

```bash
# Остановите nginx в Docker
docker-compose down

# Установите certbot
sudo apt install certbot -y

# Получите сертификаты
sudo certbot certonly --standalone -d ваш-домен.ru

# Скопируйте сертификаты в папку nginx/ssl
sudo cp /etc/letsencrypt/live/ваш-домен.ru/fullchain.pem nginx/ssl/
sudo cp /etc/letsencrypt/live/ваш-домен.ru/privkey.pem nginx/ssl/

# Запустите Docker
docker-compose up -d
```

## Обновление nginx.conf для HTTPS

Добавьте в nginx/nginx.conf:

```nginx
server {
    listen 443 ssl http2;
    server_name ваш-домен.ru;

    ssl_certificate /etc/nginx/ssl/fullchain.pem;
    ssl_certificate_key /etc/nginx/ssl/privkey.pem;
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers HIGH:!aNULL:!MD5;

    # ... остальные настройки
}

# Редирект с HTTP на HTTPS
server {
    listen 80;
    server_name ваш-домен.ru;
    return 301 https://$server_name$request_uri;
}
```

## Автообновление сертификатов

```bash
# Скрипт для обновления
cat > /usr/local/bin/renew-cert.sh << 'EOF'
#!/bin/bash
certbot renew --quiet
docker-compose restart nginx
EOF

chmod +x /usr/local/bin/renew-cert.sh

# Добавьте в cron
echo "0 3 * * * /usr/local/bin/renew-cert.sh" | sudo crontab -
```
