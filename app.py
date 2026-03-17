#!/usr/bin/env python3
"""
Giveaway Bot - Flask Web Application
Оптимизированная версия с полным логированием
"""

from flask import Flask, render_template, request, jsonify, session, redirect
import sqlite3
import json
import random
import os
import logging
from datetime import datetime, timedelta
import requests
from pathlib import Path
from logger_config import get_app_logger, get_db_logger, get_telegram_logger

# Инициализация логгеров
logger = get_app_logger()
db_logger = get_db_logger()
tg_logger = get_telegram_logger()

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'giveaway-secret-key-change-me')
app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(hours=24)
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024
app.config['SESSION_COOKIE_SECURE'] = True
app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'

# Путь к БД: проверяем /app/data (Docker) или локальный
DB_PATH = os.environ.get('DB_PATH', '/app/data/giveaway.db' if os.path.exists('/app/data') else 'giveaway.db')
LOGS_DIR = Path(os.environ.get('LOGS_DIR', '/app/logs' if os.path.exists('/app/logs') else 'logs'))

# Конфигурация ТОЛЬКО из переменных окружения (.env)
BOT_TOKEN = os.environ.get('BOT_TOKEN', '')
ADMIN_IDS_RAW = os.environ.get('ADMIN_IDS', '0')
if ',' in ADMIN_IDS_RAW:
    ADMIN_IDS = [int(x.strip()) for x in ADMIN_IDS_RAW.split(',') if x.strip()]
else:
    ADMIN_IDS = [int(ADMIN_IDS_RAW)] if ADMIN_IDS_RAW.strip() else []
DOMAIN = os.environ.get('DOMAIN', 'localhost')
BASE_URL = os.environ.get('BASE_URL', '')

# Если BASE_URL не задан, формируем из DOMAIN
if not BASE_URL:
    if DOMAIN and DOMAIN != 'localhost':
        BASE_URL = f"https://{DOMAIN}:8443"
    else:
        BASE_URL = "http://localhost"

logger.info(f"Configuration: BOT_TOKEN={'***' if BOT_TOKEN else 'NONE'}, ADMIN_IDS={ADMIN_IDS}, BASE_URL={BASE_URL}")

print(f"Configuration loaded: BOT_TOKEN={'***' if BOT_TOKEN else 'NONE'}, ADMIN_IDS={ADMIN_IDS}, DOMAIN={DOMAIN}")

# ========== CORS ==========
@app.after_request
def add_cors_headers(response):
    response.headers['Access-Control-Allow-Origin'] = '*'
    response.headers['Access-Control-Allow-Headers'] = 'Content-Type, Authorization, Origin, Accept'
    response.headers['Access-Control-Allow-Methods'] = 'GET, POST, OPTIONS'
    # Отключаем кэширование для HTML
    if request.path.endswith('.html') or request.path == '/admin':
        response.headers['Cache-Control'] = 'no-cache, no-store, must-revalidate'
        response.headers['Pragma'] = 'no-cache'
        response.headers['Expires'] = '0'
    return response

# ========== База данных ==========
def get_db():
    conn = sqlite3.connect(DB_PATH, timeout=30.0, check_same_thread=False)
    conn.execute('PRAGMA journal_mode=WAL')
    conn.execute('PRAGMA busy_timeout=30000')
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """Инициализация БД - вызывает migrate_db.py"""
    db_logger.info("Запуск миграции базы данных...")
    
    # Импортируем и запускаем миграцию
    from migrate_db import migrate
    migrate()
    
    db_logger.info("База данных готова")

def save_user(user_id, username, full_name, referrer_id=None):
    """
    Сохранение пользователя в БД

    Args:
        user_id: Telegram user ID
        username: Telegram username
        full_name: Full name
        referrer_id: ID пользователя который пригласил (опционально)
    """
    conn = get_db()
    c = conn.cursor()
    display_name = full_name or username or f"User_{user_id}"

    # Проверяем существует ли пользователь
    c.execute('SELECT 1 FROM users WHERE user_id = ?', (user_id,))
    exists = c.fetchone() is not None

    if not exists:
        # Новый пользователь - устанавливаем роль 'participant' по умолчанию
        c.execute('INSERT INTO users (user_id, username, full_name, role) VALUES (?, ?, ?, ?)',
                  (user_id, username, display_name, 'participant'))
    else:
        # Существующий - обновляем только имя и username
        c.execute('UPDATE users SET username = ?, full_name = ? WHERE user_id = ?',
                  (username, display_name, user_id))

    if referrer_id and referrer_id != user_id and not exists:
        c.execute('SELECT 1 FROM users WHERE user_id = ?', (int(referrer_id),))
        if c.fetchone():
            c.execute('INSERT OR IGNORE INTO referrals (referrer_id, referred_id) VALUES (?, ?)',
                      (int(referrer_id), user_id))
            c.execute('UPDATE users SET referrals_count = referrals_count + 1 WHERE user_id = ?',
                      (int(referrer_id),))
            db_logger.info(f"Реферал: {user_id} приглашён пользователем {referrer_id}")

    conn.commit()
    conn.close()

    action = "Обновлён" if exists else "Создан"
    db_logger.debug(f"Пользователь {action}: user_id={user_id}, username={username}")

def get_user_role(user_id):
    conn = get_db()
    c = conn.cursor()
    c.execute('SELECT role FROM users WHERE user_id = ?', (user_id,))
    row = c.fetchone()
    conn.close()
    return row['role'] if row else 'participant'

# ========== Маршруты ==========
@app.route('/health')
def health():
    return jsonify({'status': 'ok', 'timestamp': datetime.now().isoformat()})

@app.route('/')
def index():
    return redirect('/user')

@app.route('/user')
def user_page():
    user_id = request.args.get('user_id')
    username = request.args.get('username')
    full_name = request.args.get('full_name')
    referrer_id = request.args.get('ref')
    giveaway_id = request.args.get('giveaway')
    
    # Обработка параметра из Telegram Mini App (startapp)
    tg_start_param = request.args.get('tgWebAppStartParam')
    if tg_start_param and tg_start_param.startswith('giveaway'):
        giveaway_id = tg_start_param.replace('giveaway', '')
        logger.info(f"Open giveaway #{giveaway_id} from Telegram startapp")

    if not user_id:
        # Если есть startapp но нет user_id - запоминаем в session
        if giveaway_id:
            session['pending_giveaway'] = giveaway_id
        return render_template('webapp_intro.html')

    save_user(user_id, username, full_name, referrer_id)

    if giveaway_id:
        return render_template('giveaway_single.html', user_id=user_id, username=username, giveaway_id=giveaway_id)

    return render_template('user_dashboard.html', user_id=user_id, username=username)

@app.route('/user/giveaway/<int:giveaway_id>')
def user_giveaway(giveaway_id):
    user_id = request.args.get('user_id')
    username = request.args.get('username', '')
    if not user_id:
        return redirect('/user')
    save_user(user_id, username, None)
    return render_template('giveaway_single.html', user_id=user_id, username=username, giveaway_id=giveaway_id)

@app.route('/user/results/<int:giveaway_id>')
def user_results(giveaway_id):
    user_id = request.args.get('user_id')
    username = request.args.get('username', '')
    if not user_id:
        return redirect('/user')
    return render_template('results.html', user_id=user_id, username=username, giveaway_id=giveaway_id)

# ========== Утилиты ==========
def normalize_channel_username(channel):
    """
    Преобразует любой формат ссылки на Telegram канал в @username
    
    Поддерживаемые форматы:
    - @channel_name -> @channel_name
    - channel_name -> @channel_name
    - https://t.me/channel_name -> @channel_name
    - t.me/channel_name -> @channel_name
    - https://telegram.me/channel_name -> @channel_name
    - -1001234567890 (ID канала) -> -1001234567890
    """
    if not channel:
        return None
    
    channel = channel.strip()
    
    # Если это ID канала (число или начинается с -100)
    if channel.lstrip('-').isdigit():
        return channel
    
    # Удаляем протокол и домен
    if channel.startswith('https://'):
        channel = channel[8:]
    elif channel.startswith('http://'):
        channel = channel[7:]
    
    # Удаляем t.me или telegram.me
    if channel.startswith('t.me/'):
        channel = channel[5:]
    elif channel.startswith('telegram.me/'):
        channel = channel[12:]
    
    # Удаляем @ в начале если есть
    if channel.startswith('@'):
        channel = channel[1:]
    
    # Удаляем / в конце если есть
    channel = channel.rstrip('/')
    
    # Если пустой после обработки
    if not channel:
        return None
    
    # Добавляем @ в начало для username
    return f"@{channel}"


# ========== API ==========
def check_telegram_subscription(user_id, channel_username):
    """
    Проверяет подписку пользователя на Telegram канал
    
    Args:
        user_id: ID пользователя в Telegram
        channel_username: Username канала (в любом формате)
    
    Returns:
        bool: True если подписан или ошибка проверки
    """
    if not BOT_TOKEN or not channel_username:
        tg_logger.warning("Проверка подписки пропущена: нет токена или канала")
        return True
    
    try:
        # Нормализуем username канала
        chat_id = normalize_channel_username(channel_username)
        if not chat_id:
            tg_logger.warning(f"Некорректный username канала: {channel_username}")
            return True
        
        tg_logger.debug(f"Проверка подписки: user_id={user_id}, channel={chat_id}")
        
        url = f"https://api.telegram.org/bot{BOT_TOKEN}/getChatMember"
        response = requests.post(url, json={'chat_id': chat_id, 'user_id': user_id}, timeout=5)
        data = response.json()
        
        if data.get('ok'):
            status = data['result']['status']
            is_member = status in ['creator', 'administrator', 'member']
            tg_logger.debug(f"Статус пользователя {user_id} в {chat_id}: {status}, подписан: {is_member}")
            return is_member
        else:
            error_desc = data.get('description', 'Unknown error')
            error_code = data.get('error_code')
            
            if error_code == 401:
                tg_logger.error("Ошибка: недействительный токен бота")
            elif error_code == 403:
                tg_logger.error(f"Ошибка: бот не админ в канале {chat_id}")
            elif error_code == 400:
                tg_logger.error(f"Ошибка проверки подписки: {error_desc}")
            else:
                tg_logger.warning(f"Ошибка Telegram API: {error_code} - {error_desc}")
                
    except requests.exceptions.Timeout:
        tg_logger.warning(f"Таймаут при проверке подписки на {channel_username}")
    except requests.exceptions.RequestException as e:
        tg_logger.error(f"Ошибка сети при проверке подписки: {e}")
    except Exception as e:
        tg_logger.error(f"Ошибка проверки подписки: {e}")
    
    # Возвращаем True при ошибке, чтобы не блокировать пользователя
    return True

@app.route('/api/join/<int:giveaway_id>', methods=['POST'])
def join_giveaway(giveaway_id):
    """
    Участие в розыгрыше
    
    POST /api/join/{giveaway_id}
    Body: {"user_id": 123456}
    """
    data = request.json
    user_id = data.get('user_id')
    
    if not user_id:
        logger.warning(f"Попытка участия без user_id в розыгрыше #{giveaway_id}")
        return jsonify({'success': False, 'error': 'User ID required'}), 400

    conn = get_db()
    c = conn.cursor()
    c.execute('SELECT * FROM giveaways WHERE id = ? AND is_active = 1', (giveaway_id,))
    giveaway = c.fetchone()
    
    if not giveaway:
        logger.warning(f"Розыгрыш #{giveaway_id} не найден или не активен")
        conn.close()
        return jsonify({'success': False, 'error': 'Розыгрыш не найден'}), 404

    c.execute('SELECT 1 FROM participants WHERE giveaway_id = ? AND user_id = ?', (giveaway_id, user_id))
    if c.fetchone():
        logger.info(f"Пользователь {user_id} уже участвует в розыгрыше #{giveaway_id}")
        conn.close()
        return jsonify({'success': False, 'error': 'Вы уже участвуете'}), 400

    if giveaway['require_subscription'] and giveaway['subscription_channel']:
        if not check_telegram_subscription(user_id, giveaway['subscription_channel']):
            logger.info(f"Пользователь {user_id} не подписан на {giveaway['subscription_channel']}")
            conn.close()
            return jsonify({'success': False, 'error': 'Подписка обязательна', 'require_subscription': True}), 403

    c.execute('INSERT INTO participants (giveaway_id, user_id) VALUES (?, ?)', (giveaway_id, user_id))
    c.execute('UPDATE giveaways SET participants_count = participants_count + 1 WHERE id = ?', (giveaway_id,))
    conn.commit()
    conn.close()
    
    logger.info(f"✅ Пользователь {user_id} присоединился к розыгрышу #{giveaway_id}")
    return jsonify({'success': True, 'message': 'Вы успешно участвуете!'})

@app.route('/api/leave/<int:giveaway_id>', methods=['POST'])
def leave_giveaway(giveaway_id):
    """
    Отказ от участия в розыгрыше
    
    POST /api/leave/{giveaway_id}
    Body: {"user_id": 123456}
    """
    data = request.json
    user_id = data.get('user_id')
    
    if not user_id:
        return jsonify({'success': False, 'error': 'User ID required'}), 400

    conn = get_db()
    c = conn.cursor()
    
    # Проверяем участвует ли пользователь
    c.execute('SELECT 1 FROM participants WHERE giveaway_id = ? AND user_id = ?', (giveaway_id, user_id))
    if not c.fetchone():
        logger.info(f"Пользователь {user_id} не участвует в розыгрыше #{giveaway_id}")
        conn.close()
        return jsonify({'success': False, 'error': 'Вы не участвуете'}), 404
    
    c.execute('DELETE FROM participants WHERE giveaway_id = ? AND user_id = ?', (giveaway_id, user_id))
    c.execute('UPDATE giveaways SET participants_count = participants_count - 1 WHERE id = ?', (giveaway_id,))
    conn.commit()
    conn.close()
    
    logger.info(f"❌ Пользователь {user_id} покинул розыгрыш #{giveaway_id}")
    return jsonify({'success': True, 'message': 'Участие отменено'})

@app.route('/api/user/<int:user_id>/giveaways')
def get_user_giveaways(user_id):
    filter_type = request.args.get('filter', 'all')
    role = request.args.get('role', 'participant')

    conn = get_db()
    c = conn.cursor()

    if role == 'creator':
        c.execute('''SELECT g.*,
            (SELECT COUNT(*) FROM participants p WHERE p.giveaway_id = g.id) as participant_count
            FROM giveaways g WHERE g.creator_id = ? ORDER BY g.created_at DESC''', (user_id,))
    else:
        # Возвращаем ТОЛЬКО розыгрыши, в которых пользователь участвует
        c.execute('''SELECT g.*, p.joined_at,
            (SELECT COUNT(*) FROM participants WHERE giveaway_id = g.id) as participant_count
            FROM giveaways g
            INNER JOIN participants p ON g.id = p.giveaway_id AND p.user_id = ?
            ORDER BY g.is_completed ASC, g.ends_at ASC''', (user_id,))

    rows = c.fetchall()
    conn.close()

    giveaways = []
    for row in rows:
        if filter_type == 'active' and row['is_completed']:
            continue
        if filter_type == 'completed' and not row['is_completed']:
            continue

        # Безопасная загрузка призов
        prizes = []
        if row['prizes']:
            try:
                prizes = json.loads(row['prizes'])
            except (json.JSONDecodeError, TypeError):
                prizes = []

        giveaways.append({
            'id': row['id'], 'title': row['title'], 'description': row['description'],
            'image_url': row['image_url'], 'prizes': prizes,
            'winners_count': row['winners_count'],
            'participants_count': row['participant_count'] or row['participants_count'],
            'ends_at': row['ends_at'], 'is_active': bool(row['is_active']),
            'is_completed': bool(row['is_completed']), 'created_at': row['created_at']
        })
    return jsonify(giveaways)

@app.route('/api/giveaways/active')
def get_active_giveaways():
    """Получить все активные розыгрыши для мини-апп"""
    conn = get_db()
    c = conn.cursor()
    c.execute('''SELECT g.*,
        (SELECT COUNT(*) FROM participants WHERE giveaway_id = g.id) as participant_count
        FROM giveaways g WHERE g.is_active = 1 AND g.is_completed = 0
        ORDER BY g.ends_at ASC''')
    rows = c.fetchall()
    conn.close()

    giveaways = []
    for row in rows:
        giveaways.append({
            'id': row['id'], 'title': row['title'], 'description': row['description'],
            'image_url': row['image_url'], 'prizes': json.loads(row['prizes']) if row['prizes'] else [],
            'winners_count': row['winners_count'],
            'participants_count': row['participant_count'] or row['participants_count'],
            'ends_at': row['ends_at'], 'is_active': True,
            'is_completed': False, 'created_at': row['created_at']
        })
    return jsonify(giveaways)

@app.route('/api/giveaway/<int:giveaway_id>')
def get_giveaway(giveaway_id):
    user_id = request.args.get('user_id')
    conn = get_db()
    c = conn.cursor()
    c.execute('''SELECT g.*, (SELECT COUNT(*) FROM participants WHERE giveaway_id = g.id) as participant_count
        FROM giveaways g WHERE g.id = ?''', (giveaway_id,))
    row = c.fetchone()
    if not row:
        conn.close()
        return jsonify({'error': 'Розыгрыш не найден'}), 404

    is_participating = False
    is_winner = False
    if user_id:
        c.execute('SELECT 1 FROM participants WHERE giveaway_id = ? AND user_id = ?', (giveaway_id, user_id))
        is_participating = bool(c.fetchone())
        c.execute('SELECT 1 FROM winners WHERE giveaway_id = ? AND user_id = ?', (giveaway_id, user_id))
        is_winner = bool(c.fetchone())
    conn.close()

    # Безопасная загрузка призов
    prizes = []
    if row['prizes']:
        try:
            prizes = json.loads(row['prizes'])
        except (json.JSONDecodeError, TypeError):
            prizes = []

    return jsonify({
        'id': row['id'], 'title': row['title'], 'description': row['description'],
        'image_url': row['image_url'], 'prizes': prizes,
        'winners_count': row['winners_count'],
        'participants_count': row['participant_count'] or row['participants_count'],
        'ends_at': row['ends_at'], 'button_text': row['button_text'],
        'is_active': bool(row['is_active']), 'is_completed': bool(row['is_completed']),
        'is_participating': is_participating, 'is_winner': is_winner
    })

@app.route('/api/giveaway/<int:giveaway_id>/results')
def get_giveaway_results(giveaway_id):
    conn = get_db()
    c = conn.cursor()
    c.execute('SELECT * FROM giveaways WHERE id = ?', (giveaway_id,))
    giveaway = c.fetchone()
    if not giveaway:
        conn.close()
        return jsonify({'error': 'Розыгрыш не найден'}), 404

    c.execute('''SELECT w.*, u.username, u.full_name FROM winners w
        JOIN users u ON w.user_id = u.user_id WHERE w.giveaway_id = ? ORDER BY w.won_at ASC''', (giveaway_id,))
    winners = [{'user_id': r['user_id'], 'username': r['username'], 'full_name': r['full_name'],
                'prize': r['prize'], 'selection_method': r['selection_method']} for r in c.fetchall()]
    conn.close()

    return jsonify({'giveaway': {'id': giveaway['id'], 'title': giveaway['title'],
                                  'is_completed': bool(giveaway['is_completed'])}, 'winners': winners})

# ========== ADMIN ==========
@app.route('/admin')
def admin_panel():
    return render_template('admin.html', admin_ids=ADMIN_IDS)

@app.route('/admin/login', methods=['POST'])
def admin_login():
    data = request.json
    if data.get('username') == os.environ.get('ADMIN_USERNAME', 'admin') and \
       data.get('password') == os.environ.get('ADMIN_PASSWORD', 'admin123'):
        session['admin_logged'] = True
        return jsonify({'success': True})
    return jsonify({'success': False, 'error': 'Неверные данные'}), 401

@app.route('/api/admin/giveaways', methods=['GET', 'POST'])
def admin_giveaways():
    if not session.get('admin_logged'):
        logger.warning('❌ Unauthorized access to /api/admin/giveaways')
        return jsonify({'error': 'Unauthorized', 'redirect': '/admin'}), 401

    if request.method == 'POST':
        try:
            data = request.json
            if not data:
                return jsonify({'error': 'Invalid JSON'}), 400
            
            conn = get_db()
            c = conn.cursor()
            c.execute('''INSERT INTO giveaways (creator_id, title, description, image_url, post_text, prizes, winners_count, ends_at,
                button_text, require_subscription, subscription_channel, channel_username, is_active) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''',
                (data.get('creator_id', ADMIN_IDS[0]) if ADMIN_IDS else 0, data.get('title'),
                data.get('description', ''), data.get('image_url', ''),
                data.get('post_text', ''),
                json.dumps(data.get('prizes', [])),
                data.get('winners_count', 1), data.get('ends_at'),
                data.get('button_text', '🎁 Участвовать'),
                1 if data.get('require_subscription', False) else 0,
                data.get('subscription_channel', ''),
                data.get('channel_username', ''),
                1 if data.get('is_active', True) else 0))
            giveaway_id = c.lastrowid
            conn.commit()
            conn.close()
            logger.info(f"✅ Создан розыгрыш #{giveaway_id}")
            return jsonify({'success': True, 'id': giveaway_id})
        except Exception as e:
            logger.error(f"❌ Ошибка создания: {e}")
            return jsonify({'error': str(e)}), 500

    try:
        conn = get_db()
        c = conn.cursor()
        c.execute('SELECT * FROM giveaways ORDER BY created_at DESC')
        rows = c.fetchall()
        conn.close()
        
        return jsonify([{'id': r['id'], 'title': r['title'], 'description': r['description'], 'image_url': r['image_url'],
                        'participants_count': r['participants_count'],
                        'is_active': bool(r['is_active']), 'is_completed': bool(r['is_completed']),
                        'ends_at': r['ends_at'], 'created_at': r['created_at'],
                        'channel_username': r['channel_username'], 'winners_count': r['winners_count']} for r in rows])
    except Exception as e:
        logger.error(f"❌ Ошибка загрузки: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/admin/giveaway/<int:giveaway_id>', methods=['GET', 'PUT', 'DELETE'])
def admin_giveaway(giveaway_id):
    if not session.get('admin_logged'):
        return jsonify({'error': 'Unauthorized'}), 401
    
    conn = get_db()
    c = conn.cursor()
    
    if request.method == 'GET':
        c.execute('SELECT * FROM giveaways WHERE id = ?', (giveaway_id,))
        row = c.fetchone()
        if not row:
            conn.close()
            return jsonify({'error': 'Not found'}), 404
        c.execute('SELECT user_id FROM participants WHERE giveaway_id = ?', (giveaway_id,))
        participants = [r['user_id'] for r in c.fetchall()]
        c.execute('''SELECT w.*, u.username, u.full_name FROM winners w
            JOIN users u ON w.user_id = u.user_id WHERE w.giveaway_id = ?''', (giveaway_id,))
        winners = [{'user_id': w['user_id'], 'username': w['username'], 'full_name': w['full_name'],
                    'prize': w['prize'], 'selection_method': w['selection_method']} for w in c.fetchall()]
        conn.close()
        
        # Безопасная загрузка призов
        prizes = []
        if row['prizes']:
            try:
                prizes = json.loads(row['prizes'])
            except (json.JSONDecodeError, TypeError):
                prizes = []
        
        return jsonify({'id': row['id'], 'title': row['title'], 'description': row['description'],
                        'image_url': row['image_url'], 'post_text': row['post_text'],
                        'channel_username': row['channel_username'], 'channel_post_id': row['channel_post_id'],
                        'prizes': prizes, 'winners_count': row['winners_count'],
                        'ends_at': row['ends_at'], 'button_text': row['button_text'],
                        'require_subscription': bool(row['require_subscription']),
                        'subscription_channel': row['subscription_channel'],
                        'is_active': bool(row['is_active']), 'is_completed': bool(row['is_completed']),
                        'participants': participants, 'winners': winners})
    
    elif request.method == 'PUT':
        data = request.json
        # Обработка изображения
        image_url = data.get('image_url', '')
        if not image_url and data.get('description'):
            # Пытаемся найти картинку в описании
            import re
            url_match = re.search(r'https?://[^\s]+', data.get('description', ''))
            if url_match:
                image_url = url_match.group()
        
        c.execute('''UPDATE giveaways SET title = ?, description = ?, image_url = ?, post_text = ?, prizes = ?,
            winners_count = ?, ends_at = ?, button_text = ?, is_active = ?, is_completed = ?,
            require_subscription = ?, subscription_channel = ?, channel_username = ?
            WHERE id = ?''',
            (data.get('title'), data.get('description', ''), image_url, data.get('post_text', ''),
             json.dumps(data.get('prizes', [])), data.get('winners_count', 1),
             data.get('ends_at'), data.get('button_text', '🎁 Участвовать'),
             1 if data.get('is_active', True) else 0,
             1 if data.get('is_completed', False) else 0,
             1 if data.get('require_subscription', False) else 0,
             data.get('subscription_channel', ''),
             data.get('channel_username', ''), giveaway_id))
        conn.commit()
        conn.close()
        return jsonify({'success': True})
    
    elif request.method == 'DELETE':
        logger.info(f"🗑️ Удаление розыгрыша #{giveaway_id}")
        c.execute('DELETE FROM winners WHERE giveaway_id = ?', (giveaway_id,))
        c.execute('DELETE FROM participants WHERE giveaway_id = ?', (giveaway_id,))
        c.execute('DELETE FROM giveaways WHERE id = ?', (giveaway_id,))
        conn.commit()
        conn.close()
        logger.info(f"✅ Розыгрыш #{giveaway_id} удалён")
        return jsonify({'success': True})

# Публикация/снятие с публикации
@app.route('/api/admin/giveaway/<int:giveaway_id>/toggle-publish', methods=['POST'])
def toggle_publish(giveaway_id):
    if not session.get('admin_logged'):
        return jsonify({'error': 'Unauthorized'}), 401

    conn = get_db()
    c = conn.cursor()
    c.execute('SELECT is_active, is_completed FROM giveaways WHERE id = ?', (giveaway_id,))
    row = c.fetchone()
    if not row:
        conn.close()
        return jsonify({'error': 'Розыгрыш не найден'}), 404

    # Если завершён - нельзя изменить статус публикации
    if row[1]:  # is_completed
        conn.close()
        return jsonify({'error': 'Завершённый розыгрыш нельзя изменить'}), 400

    new_status = 0 if row[0] else 1
    c.execute('UPDATE giveaways SET is_active = ? WHERE id = ?', (new_status, giveaway_id))
    conn.commit()
    conn.close()

    return jsonify({'success': True, 'is_active': bool(new_status)})

# Публикация в канал через бота
@app.route('/api/admin/giveaway/<int:giveaway_id>/publish-to-channel', methods=['POST'])
def publish_to_channel(giveaway_id):
    """
    Публикация розыгрыша в Telegram канал
    
    POST /api/admin/giveaway/{id}/publish-to-channel
    Body: {"channel_username": "@channel"} - опционально, если не указано берётся из БД
    
    Returns:
        {"success": true, "message_id": 123} или {"error": "ошибка"}
    """
    logger.info(f"Запрос на публикацию розыгрыша #{giveaway_id} в канал")
    
    if not session.get('admin_logged'):
        logger.warning(f"Несанкционированная попытка публикации розыгрыша #{giveaway_id}")
        return jsonify({'error': 'Unauthorized'}), 401

    data = request.json or {}

    conn = get_db()
    c = conn.cursor()
    c.execute('SELECT * FROM giveaways WHERE id = ?', (giveaway_id,))
    gw = c.fetchone()

    if not gw:
        logger.error(f"Розыгрыш #{giveaway_id} не найден")
        conn.close()
        return jsonify({'error': 'Розыгрыш не найден'}), 404

    # Канал из запроса или из БД
    channel = data.get('channel_username') or gw['channel_username']

    if not channel:
        logger.warning(f"Не указан канал для розыгрыша #{giveaway_id}")
        conn.close()
        return jsonify({'error': 'Не указан канал. Введите @username или ссылку'}), 400

    # Нормализуем username канала
    normalized_channel = normalize_channel_username(channel)
    if not normalized_channel:
        logger.error(f"Некорректный формат канала: {channel}")
        conn.close()
        return jsonify({'error': 'Некорректный формат канала. Используйте @username или ссылку'}), 400

    # Сохраняем нормализованный канал если его не было или он изменился
    if not gw['channel_username'] or gw['channel_username'] != normalized_channel:
        c.execute('UPDATE giveaways SET channel_username = ? WHERE id = ?', (normalized_channel, giveaway_id))
        conn.commit()
        logger.info(f"Канал для розыгрыша #{giveaway_id} установлен: {normalized_channel}")

    conn.close()

    # Проверяем токен бота
    if not BOT_TOKEN:
        logger.error("❌ BOT_TOKEN не задан!")
        return jsonify({'error': 'BOT_TOKEN не задан в конфигурации'}), 500

    # Формируем ссылку на Mini App через бота
    bot_username = "PickMePlease_bot"
    webapp_url = f"https://t.me/{bot_username}/app?startapp=giveaway{giveaway_id}"

    logger.info(f"Mini App URL: {webapp_url}")

    # Используем кастомный текст если есть, иначе шаблонный
    if gw['post_text']:
        text = gw['post_text']
    else:
        text = f"🎁 <b>{gw['title']}</b>\n\n"
        if gw['description']:
            text += f"{gw['description']}\n\n"
        text += "👉 <b>Нажми кнопку ниже чтобы участвовать!</b>"

    # Используем url вместо web_app (web_app не работает в каналах)
    keyboard = {
        "inline_keyboard": [[{
            "text": "🎁 Участвовать",
            "url": webapp_url
        }]]
    }

    has_image = gw['image_url'] and gw['image_url'].startswith('http')

    if has_image:
        url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendPhoto"
        data_send = {
            "chat_id": normalized_channel,
            "photo": gw['image_url'],
            "caption": text,
            "parse_mode": "HTML",
            "reply_markup": json.dumps(keyboard)
        }
        logger.info(f"Публикация фото в канал {normalized_channel}")
    else:
        url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
        data_send = {
            "chat_id": normalized_channel,
            "text": text,
            "parse_mode": "HTML",
            "reply_markup": json.dumps(keyboard)
        }
        logger.info(f"Публикация сообщения в канал {normalized_channel}")

    logger.info(f"📤 Публикация в {normalized_channel}: {gw['title']}")
    response = requests.post(url, json=data_send, timeout=10)
    result = response.json()

    logger.info(f"📊 Telegram API ответ: {result}")

    if result.get('ok'):
        message_id = result['result']['message_id']
        conn = get_db()
        c = conn.cursor()
        c.execute('UPDATE giveaways SET channel_post_id = ? WHERE id = ?', (str(message_id), giveaway_id))
        conn.commit()
        conn.close()
        logger.info(f"✅ Опубликовано в {normalized_channel}, message_id={message_id}")
        return jsonify({'success': True, 'message_id': message_id})
    else:
        error_msg = result.get('description', 'Ошибка Telegram API')
        logger.error(f"❌ Ошибка публикации: {error_msg}")
        return jsonify({'error': error_msg}), 400

@app.route('/api/admin/giveaway/<int:giveaway_id>/select-winners', methods=['POST'])
def select_winners(giveaway_id):
    if not session.get('admin_logged'):
        return jsonify({'error': 'Unauthorized'}), 401

    data = request.json
    winner_ids = data.get('winner_ids', [])
    selected_by = data.get('selected_by', ADMIN_IDS[0]) if ADMIN_IDS else 0
    selection_type = data.get('type', 'auto')  # 'auto' или 'manual'

    conn = get_db()
    c = conn.cursor()
    c.execute('SELECT * FROM giveaways WHERE id = ?', (giveaway_id,))
    giveaway = c.fetchone()
    if not giveaway:
        conn.close()
        return jsonify({'error': 'Розыгрыш не найден'}), 404

    c.execute('SELECT user_id FROM participants WHERE giveaway_id = ?', (giveaway_id,))
    participants = [r['user_id'] for r in c.fetchall()]
    if len(participants) == 0:
        conn.close()
        return jsonify({'error': 'Нет участников'}), 400

    winners_count = giveaway['winners_count']

    # Определяем победителей
    if winner_ids:
        # Ручной или автоматический выбор с переданными ID
        selected_winners = winner_ids[:winners_count]
        selection_method = selection_type if selection_type in ['auto', 'manual'] else 'auto'
    else:
        # Автоматический случайный выбор
        selected_winners = random.sample(participants, min(winners_count, len(participants)))
        selection_method = 'auto'

    # Безопасная загрузка призов
    prizes = []
    if giveaway['prizes']:
        try:
            prizes = json.loads(giveaway['prizes'])
        except (json.JSONDecodeError, TypeError):
            prizes = []
    if not prizes:
        prizes = ['Приз']

    # Удаляем старых победителей если есть
    c.execute('DELETE FROM winners WHERE giveaway_id = ?', (giveaway_id,))

    for i, winner_id in enumerate(selected_winners):
        prize = prizes[i] if i < len(prizes) else prizes[-1]
        c.execute('''INSERT INTO winners (giveaway_id, user_id, prize, selection_method, selected_by)
            VALUES (?, ?, ?, ?, ?)''', (giveaway_id, winner_id, prize, selection_method, selected_by))

    c.execute('UPDATE giveaways SET is_completed = 1, completed_at = CURRENT_TIMESTAMP WHERE id = ?', (giveaway_id,))
    conn.commit()
    conn.close()
    return jsonify({'success': True, 'winners': selected_winners})

@app.route('/api/admin/giveaway/<int:giveaway_id>/reset', methods=['POST'])
def reset_giveaway(giveaway_id):
    if not session.get('admin_logged'):
        return jsonify({'error': 'Unauthorized'}), 401
    conn = get_db()
    c = conn.cursor()
    c.execute('DELETE FROM winners WHERE giveaway_id = ?', (giveaway_id,))
    c.execute('UPDATE giveaways SET is_completed = 0, completed_at = NULL WHERE id = ?', (giveaway_id,))
    conn.commit()
    conn.close()
    return jsonify({'success': True})

@app.route('/api/admin/giveaway/<int:giveaway_id>/publish-results', methods=['POST'])
def publish_results(giveaway_id):
    """Публикация результатов розыгрыша в канал"""
    if not session.get('admin_logged'):
        return jsonify({'error': 'Unauthorized'}), 401

    data = request.json or {}

    conn = get_db()
    c = conn.cursor()
    c.execute('SELECT * FROM giveaways WHERE id = ?', (giveaway_id,))
    gw = c.fetchone()

    if not gw:
        conn.close()
        return jsonify({'error': 'Розыгрыш не найден'}), 404

    # Проверяем что есть победители
    c.execute('SELECT w.*, u.username, u.full_name FROM winners w JOIN users u ON w.user_id = u.user_id WHERE w.giveaway_id = ?', (giveaway_id,))
    winners = c.fetchall()
    
    if not winners:
        conn.close()
        return jsonify({'error': 'Нет победителей'}), 400

    channel = data.get('channel_username') or gw['channel_username']
    if not channel:
        conn.close()
        return jsonify({'error': 'Не указан канал'}), 400

    normalized_channel = normalize_channel_username(channel)
    if not normalized_channel:
        conn.close()
        return jsonify({'error': 'Некорректный формат канала'}), 400

    conn.close()

    if not BOT_TOKEN:
        logger.error("❌ BOT_TOKEN не задан!")
        return jsonify({'error': 'BOT_TOKEN не задан'}), 500

    # Формируем текст результатов
    text = f"🏆 <b>Результаты розыгрыша: {gw['title']}</b>\n\n"

    if gw['description']:
        text += f"{gw['description']}\n\n"

    text += "<b>Победители:</b>\n"
    for i, w in enumerate(winners, 1):
        # Если есть username - делаем кликабельную ссылку
        if w['username']:
            winner_name = f'<a href="https://t.me/{w["username"]}">{w["full_name"] or "@"+w["username"]}</a>'
        else:
            winner_name = w['full_name'] or f'User {w["user_id"]}'
        text += f"\n{i}. {winner_name} - {w['prize']}"

    text += "\n\n🎉 Поздравляем победителей!"

    # Кнопка - открывает Mini App с результатами
    # Используем тот же формат что и "Участвовать", но с параметром result
    bot_username = "PickMePlease_bot"
    webapp_url = f"https://t.me/{bot_username}/app?startapp=result{giveaway_id}"
    keyboard = {
        "inline_keyboard": [[{
            "text": "🏆 Результаты",
            "url": webapp_url
        }]]
    }

    try:
        url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
        data_send = {
            "chat_id": normalized_channel,
            "text": text,
            "parse_mode": "HTML",
            "reply_markup": json.dumps(keyboard)
        }

        logger.info(f"📤 Публикация результатов в {normalized_channel}")
        response = requests.post(url, json=data_send, timeout=10)
        result = response.json()

        if result.get('ok'):
            logger.info(f"✅ Результаты опубликованы в {normalized_channel}")
            return jsonify({'success': True})
        else:
            error_msg = result.get('description', 'Ошибка Telegram API')
            logger.error(f"❌ Ошибка: {error_msg}")
            return jsonify({'error': error_msg}), 400

    except Exception as e:
        logger.error(f"❌ Исключение: {e}")
        return jsonify({'error': str(e)}), 500

# ========== SERVER ==========
@app.route('/server')
def server_panel():
    if not session.get('admin_logged'):
        return redirect('/admin')
    return render_template('server_panel.html')

@app.route('/api/server/settings')
def get_server_settings():
    if not session.get('admin_logged'):
        return jsonify({'error': 'Unauthorized'}), 401

    conn = get_db()
    c = conn.cursor()
    c.execute('SELECT COUNT(*) FROM users')
    users_count = c.fetchone()[0]
    c.execute('SELECT COUNT(*) FROM giveaways')
    giveaways_count = c.fetchone()[0]
    c.execute('SELECT COUNT(*) FROM participants')
    participants_count = c.fetchone()[0]
    c.execute('SELECT COUNT(*) FROM winners')
    winners_count = c.fetchone()[0]
    conn.close()

    return jsonify({
        'bot_token': '***',
        'admin_ids': ','.join(map(str, ADMIN_IDS)),
        'domain': DOMAIN,
        'bot_running': True,
        'stats': {'users': users_count, 'giveaways': giveaways_count,
                  'participants': participants_count, 'winners': winners_count}
    })

@app.route('/api/server/logs')
def get_server_logs():
    if not session.get('admin_logged'):
        return jsonify({'error': 'Unauthorized'}), 401
    
    log_type = request.args.get('type', 'app')
    log_file = LOGS_DIR / f'{log_type}.log'
    
    if not log_file.exists():
        return jsonify([])
    
    try:
        with open(log_file) as f:
            lines = f.readlines()[-100:]
        return jsonify([{'line': line.strip()} for line in lines])
    except:
        return jsonify([])

@app.route('/api/server/bot/control', methods=['POST'])
def bot_control():
    if not session.get('admin_logged'):
        return jsonify({'error': 'Unauthorized'}), 401

    data = request.json
    action = data.get('action', 'restart')
    
    # Просто сохраняем действие в БД для логирования
    conn = get_db()
    c = conn.cursor()
    c.execute('INSERT INTO event_logs (event_type, message, details) VALUES (?, ?, ?)',
              ('bot_control', f'Action: {action}', json.dumps(data)))
    conn.commit()
    conn.close()
    
    # В Docker режиме бот управляется через docker-compose
    # Этот эндпоинт только для логирования действия
    return jsonify({'success': True, 'message': f'Бот: {action}', 'note': 'Перезапустите контейнер для применения'})

# ========== Инициализация ==========
init_db()

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=80, threaded=True, use_reloader=False)
