#!/usr/bin/env python3
"""
Логирование для Giveaway Bot
Единая система логирования для Flask и Telegram бота
"""

import logging
import sys
from pathlib import Path
from datetime import datetime

# Создаём директорию для логов
LOGS_DIR = Path('logs')
LOGS_DIR.mkdir(exist_ok=True)

# Формат логов
LOG_FORMAT = '%(asctime)s | %(name)s | %(levelname)-8s | %(message)s'
DATE_FORMAT = '%Y-%m-%d %H:%M:%S'

# Уровень логирования (можно менять: DEBUG, INFO, WARNING, ERROR, CRITICAL)
LOG_LEVEL = logging.INFO


def setup_logger(name: str, log_file: str = None, level: int = LOG_LEVEL):
    """
    Настройка логгера
    
    Args:
        name: Имя логгера (обычно __name__)
        log_file: Путь к файлу лога (опционально)
        level: Уровень логирования
    
    Returns:
        logging.Logger: Настроенный логгер
    """
    logger = logging.getLogger(name)
    logger.setLevel(level)
    
    # Очищаем старые хендлеры
    if logger.handlers:
        logger.handlers.clear()
    
    # Форматтер
    formatter = logging.Formatter(LOG_FORMAT, datefmt=DATE_FORMAT)
    
    # Консольный хендлер (всегда включён)
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(level)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)
    
    # Файловый хендлер (если указан файл)
    if log_file:
        file_handler = logging.FileHandler(log_file, encoding='utf-8')
        file_handler.setLevel(level)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
    
    return logger


# Создаём основные логгеры
app_logger = setup_logger('app', LOGS_DIR / 'app.log')
bot_logger = setup_logger('bot', LOGS_DIR / 'bot.log')
db_logger = setup_logger('database', LOGS_DIR / 'db.log')
telegram_logger = setup_logger('telegram', LOGS_DIR / 'telegram.log')


def get_app_logger():
    """Получить логгер для Flask приложения"""
    return app_logger


def get_bot_logger():
    """Получить логгер для Telegram бота"""
    return bot_logger


def get_db_logger():
    """Получить логгер для базы данных"""
    return db_logger


def get_telegram_logger():
    """Получить логгер для Telegram API запросов"""
    return telegram_logger


# Логгер по умолчанию
logger = app_logger


if __name__ == '__main__':
    # Тест логирования
    print("Тестирование системы логирования...\n")
    
    app_logger.info("App logger initialized")
    app_logger.debug("Debug message")
    app_logger.info("Info message")
    app_logger.warning("Warning message")
    app_logger.error("Error message")
    
    print(f"\nЛоги сохранены в: {LOGS_DIR.absolute()}")
