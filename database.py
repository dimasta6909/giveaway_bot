#!/usr/bin/env python3
"""
База данных - инициализация
"""

import sqlite3

DB_PATH = '/app/data/giveaway.db'

def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    
    tables = [
        '''CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            username TEXT, full_name TEXT,
            role TEXT DEFAULT 'participant',
            referrals_count INTEGER DEFAULT 0,
            registered_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )''',
        '''CREATE TABLE IF NOT EXISTS giveaways (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            creator_id INTEGER, title TEXT NOT NULL, description TEXT,
            image_url TEXT DEFAULT '', post_url TEXT DEFAULT '',
            channel_username TEXT DEFAULT '', channel_post_id TEXT DEFAULT '',
            prizes TEXT DEFAULT '[]', winners_count INTEGER DEFAULT 1,
            ends_at TIMESTAMP, button_text TEXT DEFAULT '🎁 Участвовать',
            require_subscription INTEGER DEFAULT 0, subscription_channel TEXT DEFAULT '',
            is_active INTEGER DEFAULT 1, participants_count INTEGER DEFAULT 0,
            is_completed INTEGER DEFAULT 0, completed_at TIMESTAMP,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )''',
        '''CREATE TABLE IF NOT EXISTS participants (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            giveaway_id INTEGER, user_id INTEGER,
            joined_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(giveaway_id, user_id)
        )''',
        '''CREATE TABLE IF NOT EXISTS winners (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            giveaway_id INTEGER NOT NULL, user_id INTEGER NOT NULL,
            prize TEXT, selection_method TEXT DEFAULT 'auto',
            selected_by INTEGER, announced INTEGER DEFAULT 0,
            won_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )''',
        '''CREATE TABLE IF NOT EXISTS referrals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            referrer_id INTEGER NOT NULL, referred_id INTEGER NOT NULL,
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
        c.execute(table)
    
    indexes = [
        'CREATE INDEX IF NOT EXISTS idx_participants_giveaway ON participants(giveaway_id)',
        'CREATE INDEX IF NOT EXISTS idx_participants_user ON participants(user_id)',
        'CREATE INDEX IF NOT EXISTS idx_winners_giveaway ON winners(giveaway_id)',
        'CREATE INDEX IF NOT EXISTS idx_giveaways_active ON giveaways(is_active)'
    ]
    
    for idx in indexes:
        c.execute(idx)
    
    conn.commit()
    conn.close()
    print("✅ База данных готова")

if __name__ == '__main__':
    init_db()
