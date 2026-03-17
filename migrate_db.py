#!/usr/bin/env python3
"""
Скрипт миграции базы данных
Автоматически добавляет недостающие колонки и таблицы
"""

import sqlite3
import os

DB_PATH = os.environ.get('DB_PATH', '/app/data/giveaway.db' if os.path.exists('/app/data') else 'giveaway.db')

def get_db():
    conn = sqlite3.connect(DB_PATH, timeout=30.0)
    conn.execute('PRAGMA journal_mode=WAL')
    conn.execute('PRAGMA busy_timeout=30000')
    conn.row_factory = sqlite3.Row
    return conn

def migrate():
    """Выполняет миграцию базы данных"""
    conn = get_db()
    c = conn.cursor()
    
    print("🔄 Начинаю миграцию базы данных...")
    
    # Получаем список существующих колонок в таблице users
    c.execute("PRAGMA table_info(users)")
    users_columns = [col['name'] for col in c.fetchall()]
    
    # Получаем список существующих колонок в таблице giveaways
    c.execute("PRAGMA table_info(giveaways)")
    giveaways_columns = [col['name'] for col in c.fetchall()]
    
    migrations_applied = 0
    
    # ===== МИГРАЦИЯ: users.role =====
    if 'role' not in users_columns:
        print("📌 Добавляю колонку 'role' в таблицу users...")
        c.execute("ALTER TABLE users ADD COLUMN role TEXT DEFAULT 'participant'")
        migrations_applied += 1
        print("   ✅ Колонка 'role' добавлена")
    else:
        print("   ✓ Колонка 'role' уже существует")
    
    # ===== МИГРАЦИЯ: users.referrals_count =====
    if 'referrals_count' not in users_columns:
        print("📌 Добавляю колонку 'referrals_count' в таблицу users...")
        c.execute("ALTER TABLE users ADD COLUMN referrals_count INTEGER DEFAULT 0")
        migrations_applied += 1
        print("   ✅ Колонка 'referrals_count' добавлена")
    else:
        print("   ✓ Колонка 'referrals_count' уже существует")
    
    # ===== МИГРАЦИЯ: users.registered_at =====
    if 'registered_at' not in users_columns:
        print("📌 Добавляю колонку 'registered_at' в таблицу users...")
        c.execute("ALTER TABLE users ADD COLUMN registered_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP")
        migrations_applied += 1
        print("   ✅ Колонка 'registered_at' добавлена")
    else:
        print("   ✓ Колонка 'registered_at' уже существует")
    
    # ===== МИГРАЦИЯ: giveaways.post_text =====
    if 'post_text' not in giveaways_columns:
        print("📌 Добавляю колонку 'post_text' в таблицу giveaways...")
        c.execute("ALTER TABLE giveaways ADD COLUMN post_text TEXT DEFAULT ''")
        migrations_applied += 1
        print("   ✅ Колонка 'post_text' добавлена")
    else:
        print("   ✓ Колонка 'post_text' уже существует")
    
    # ===== МИГРАЦИЯ: giveaways.channel_post_id =====
    if 'channel_post_id' not in giveaways_columns:
        print("📌 Добавляю колонку 'channel_post_id' в таблицу giveaways...")
        c.execute("ALTER TABLE giveaways ADD COLUMN channel_post_id TEXT DEFAULT ''")
        migrations_applied += 1
        print("   ✅ Колонка 'channel_post_id' добавлена")
    else:
        print("   ✓ Колонка 'channel_post_id' уже существует")
    
    # ===== МИГРАЦИЯ: giveaways.is_completed =====
    if 'is_completed' not in giveaways_columns:
        print("📌 Добавляю колонку 'is_completed' в таблицу giveaways...")
        c.execute("ALTER TABLE giveaways ADD COLUMN is_completed INTEGER DEFAULT 0")
        migrations_applied += 1
        print("   ✅ Колонка 'is_completed' добавлена")
    else:
        print("   ✓ Колонка 'is_completed' уже существует")
    
    # ===== МИГРАЦИЯ: giveaways.completed_at =====
    if 'completed_at' not in giveaways_columns:
        print("📌 Добавляю колонку 'completed_at' в таблицу giveaways...")
        c.execute("ALTER TABLE giveaways ADD COLUMN completed_at TIMESTAMP")
        migrations_applied += 1
        print("   ✅ Колонка 'completed_at' добавлена")
    else:
        print("   ✓ Колонка 'completed_at' уже существует")
    
    # ===== МИГРАЦИЯ: giveaways.participants_count =====
    if 'participants_count' not in giveaways_columns:
        print("📌 Добавляю колонку 'participants_count' в таблицу giveaways...")
        c.execute("ALTER TABLE giveaways ADD COLUMN participants_count INTEGER DEFAULT 0")
        migrations_applied += 1
        print("   ✅ Колонка 'participants_count' добавлена")
    else:
        print("   ✓ Колонка 'participants_count' уже существует")
    
    # ===== Создаём таблицы если не существуют =====
    tables = [
        '''CREATE TABLE IF NOT EXISTS referrals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            referrer_id INTEGER NOT NULL,
            referred_id INTEGER NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )''',
        '''CREATE TABLE IF NOT EXISTS server_settings (
            key TEXT PRIMARY KEY,
            value TEXT
        )''',
        '''CREATE TABLE IF NOT EXISTS event_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            event_type TEXT,
            message TEXT,
            details TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )'''
    ]
    
    for table in tables:
        table_name = table.split(' ')[4]
        c.execute(table)
        print(f"   ✓ Таблица '{table_name}' проверена")
    
    # ===== Создаём индексы если не существуют =====
    indexes = [
        'CREATE INDEX IF NOT EXISTS idx_participants_giveaway ON participants(giveaway_id)',
        'CREATE INDEX IF NOT EXISTS idx_participants_user ON participants(user_id)',
        'CREATE INDEX IF NOT EXISTS idx_winners_giveaway ON winners(giveaway_id)',
        'CREATE INDEX IF NOT EXISTS idx_giveaways_active ON giveaways(is_active)',
        'CREATE INDEX IF NOT EXISTS idx_giveaways_completed ON giveaways(is_completed)'
    ]
    
    for idx in indexes:
        c.execute(idx)
        idx_name = idx.split(' ')[5]
        print(f"   ✓ Индекс '{idx_name}' проверен")
    
    conn.commit()
    conn.close()
    
    print("\n" + "=" * 50)
    if migrations_applied > 0:
        print(f"✅ Миграция завершена! Применено {migrations_applied} изменений")
    else:
        print("✅ База данных актуальна. Миграции не требуются")
    print("=" * 50)

if __name__ == '__main__':
    migrate()
