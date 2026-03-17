#!/usr/bin/env python3
"""
Giveaway Bot - Telegram Bot
Полная версия с логированием и поддержкой Mini App
"""

import asyncio
import logging
import sqlite3
import os
import json
from pathlib import Path
from aiogram import Bot, Dispatcher, types
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, WebAppInfo
from aiogram.filters import Command, CommandStart

# Импорт нашей системы логирования
from logger_config import get_bot_logger, get_telegram_logger

# Инициализация логгеров
logger = get_bot_logger()
tg_logger = get_telegram_logger()

# ========== КОНФИГУРАЦИЯ ==========
BOT_TOKEN = os.environ.get('BOT_TOKEN', '')
ADMIN_IDS_RAW = os.environ.get('ADMIN_IDS', '0')
if ',' in ADMIN_IDS_RAW:
    ADMIN_IDS = [int(x.strip()) for x in ADMIN_IDS_RAW.split(',') if x.strip()]
else:
    ADMIN_IDS = [int(ADMIN_IDS_RAW)] if ADMIN_IDS_RAW.strip() else []
DOMAIN = os.environ.get('DOMAIN', 'localhost')
BASE_URL = os.environ.get('BASE_URL', '')

if not BASE_URL:
    if DOMAIN and DOMAIN != 'localhost':
        BASE_URL = f"https://{DOMAIN}:8443"
    else:
        BASE_URL = "http://localhost"

USER_APP_URL = f"{BASE_URL}/user"
ADMIN_APP_URL = f"{BASE_URL}/admin"

logger.info(f"Bot configuration: TOKEN={'***' if BOT_TOKEN else 'NONE'}, ADMIN_IDS={ADMIN_IDS}, DOMAIN={DOMAIN}")
logger.info(f"User App URL: {USER_APP_URL}")
logger.info(f"Admin App URL: {ADMIN_APP_URL}")

if not BOT_TOKEN:
    logger.error("❌ BOT_TOKEN is not set!")
    exit(1)

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

# ========== БАЗА ДАННЫХ ==========
def get_db():
    db_path = os.environ.get('DB_PATH', '/app/data/giveaway.db' if os.path.exists('/app/data') else 'giveaway.db')
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn

# ========== ХЕНДЛЕРЫ ==========
@dp.message(CommandStart())
async def cmd_start(message: types.Message):
    """Обработка команды /start и startapp"""
    user = message.from_user
    logger.info(f"Command /start from user: {user.id} (@{user.username})")

    # Проверяем есть ли параметр startapp (для Mini App из канала)
    # BotFather передаёт startapp как аргумент после /start
    args = message.text.split() if message.text else []
    logger.info(f"Start args: {args}")

    if len(args) > 1:
        start_param = args[1]
        logger.info(f"Start parameter: {start_param}")

        # Проверяем формат giveaway<ID> или results<ID>
        if start_param.startswith('giveaway'):
            # Это запуск из Mini App кнопки в канале (розыгрыш)
            giveaway_id = start_param.replace('giveaway', '')
            logger.info(f"User {user.id} opened giveaway #{giveaway_id} from Mini App")

            # Сохраняем пользователя в БД
            save_user(user.id, user.username, user.full_name)

            # Отправляем кнопку для открытия розыгрыша
            keyboard = InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(
                    text="🎁 Открыть розыгрыш",
                    web_app=WebAppInfo(url=f"{USER_APP_URL}/giveaway/{giveaway_id}?user_id={user.id}&username={user.username}")
                )]
            ])

            await message.answer(
                f"🎁 Вы перешли к розыгрышу #{giveaway_id}!\n\n"
                f"Нажмите кнопку ниже чтобы участвовать:",
                reply_markup=keyboard
            )
            logger.info(f"Ответ отправлен пользователю {user.id}")
            return

        elif start_param.startswith('result'):
            # Это запуск из кнопки результатов
            giveaway_id = start_param.replace('result', '')
            logger.info(f"User {user.id} opened results for giveaway #{giveaway_id} from Mini App")

            # Сохраняем пользователя в БД
            save_user(user.id, user.username, user.full_name)

            # Отправляем кнопку для открытия результатов
            keyboard = InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(
                    text="🏆 Открыть результаты",
                    web_app=WebAppInfo(url=f"{USER_APP_URL}/results/{giveaway_id}?user_id={user.id}&username={user.username}")
                )]
            ])

            await message.answer(
                f"🏆 Результаты розыгрыша #{giveaway_id}\n\n"
                f"Нажмите кнопку ниже чтобы посмотреть:",
                reply_markup=keyboard
            )
            logger.info(f"Ответ отправлен пользователю {user.id}")
            return

    # Обычный /start - сохраняем пользователя и отправляем кнопку с user_id
    save_user(user.id, user.username, user.full_name)

    # Формируем URL с параметрами пользователя
    webapp_url = f"{USER_APP_URL}?user_id={user.id}&username={user.username}"
    if user.last_name:
        webapp_url += f"&full_name={user.first_name} {user.last_name}"
    else:
        webapp_url += f"&full_name={user.first_name}"

    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📱 Мои розыгрыши", web_app=WebAppInfo(url=webapp_url))]
    ])

    await message.answer(
        f"👋 Привет, {user.first_name}!\n\n"
        f"Я бот для проведения розыгрышей!\n"
        f"Нажми кнопку ниже чтобы участвовать в розыгрышах:",
        reply_markup=keyboard
    )
    logger.info(f"Ответ отправлен пользователю {user.id}")

@dp.message(Command("help"))
async def cmd_help(message: types.Message):
    """Обработка команды /help"""
    user = message.from_user
    logger.info(f"Command /help from user: {user.id}")
    
    await message.answer(
        "📚 <b>Помощь</b>\n\n"
        "/start - Начало работы\n"
        "/help - Показать эту справку\n\n"
        "Для участия в розыгрышах используйте кнопку в меню."
    )

@dp.message(Command("admin"))
async def cmd_admin(message: types.Message):
    """Обработка команды /admin для администраторов"""
    user = message.from_user
    
    if user.id not in ADMIN_IDS:
        logger.warning(f"Unauthorized admin access attempt from user {user.id}")
        await message.answer("❌ У вас нет прав администратора")
        return
    
    logger.info(f"Admin {user.id} accessed admin panel")
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="👑 Админ-панель", web_app=WebAppInfo(url=ADMIN_APP_URL))]
    ])
    
    await message.answer(
        "👑 <b>Админ-панель</b>\n\n"
        "Нажмите кнопку ниже для управления розыгрышами:",
        reply_markup=keyboard
    )

@dp.message(Command("my"))
async def cmd_my_giveaways(message: types.Message):
    """Показать розыгрыши пользователя"""
    user = message.from_user
    logger.info(f"User {user.id} requested their giveaways")
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📱 Мои розыгрыши", web_app=WebAppInfo(url=USER_APP_URL))]
    ])
    
    await message.answer(
        f"📱 <b>Ваши розыгрыши</b>\n\n"
        f"Нажмите кнопку чтобы просмотреть:",
        reply_markup=keyboard
    )

@dp.message()
async def echo(message: types.Message):
    """Обработка всех остальных сообщений"""
    user = message.from_user
    logger.debug(f"Message from user {user.id}: {message.text[:50] if message.text else 'empty'}")
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📱 Мои розыгрыши", web_app=WebAppInfo(url=USER_APP_URL))]
    ])
    
    await message.answer(
        "🎁 Используйте команды:\n\n"
        "/start - Главная\n"
        "/my - Мои розыгрыши\n"
        "/help - Помощь",
        reply_markup=keyboard
    )

# ========== ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ ==========
def save_user(user_id, username, full_name, referrer_id=None):
    """Сохранение пользователя в БД"""
    conn = get_db()
    c = conn.cursor()
    display_name = full_name or username or f"User_{user_id}"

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

    conn.commit()
    conn.close()

    action = "Обновлён" if exists else "Создан"
    logger.debug(f"Пользователь {action}: user_id={user_id}, username={username}")

# ========== ЗАПУСК ==========
async def main():
    """Запуск бота"""
    try:
        bot_me = await bot.get_me()
        logger.info(f"🤖 Bot started: @{bot_me.username} (ID: {bot_me.id})")
        logger.info(f"Bot name: {bot_me.first_name}")
    except Exception as e:
        logger.error(f"Failed to get bot info: {e}")
        logger.info("🤖 Starting bot...")

    logger.info("Polling started...")
    await dp.start_polling(bot)

if __name__ == '__main__':
    try:
        logger.info("=" * 50)
        logger.info("Giveaway Bot starting...")
        logger.info("=" * 50)
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Bot stopped by user")
    except Exception as e:
        logger.error(f"Bot crashed: {e}", exc_info=True)
    finally:
        logger.info("Bot shutdown complete")
