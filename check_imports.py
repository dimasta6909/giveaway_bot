#!/usr/bin/env python3
"""
Проверка всех импортов и зависимостей
"""

import sys

def check_imports():
    """Проверка всех необходимых импортов"""
    
    print("=" * 60)
    print("IMPORTS AND DEPENDENCIES CHECK")
    print("=" * 60)
    
    errors = []
    
    # Стандартные библиотеки
    print("\n[LIB] Standard libraries:")
    std_libs = ['sqlite3', 'json', 'random', 'os', 'logging', 'datetime', 'pathlib']
    for lib in std_libs:
        try:
            __import__(lib)
            print(f"  [OK] {lib}")
        except ImportError as e:
            print(f"  [ERR] {lib}: {e}")
            errors.append(f"{lib}: {e}")
    
    # Сторонние библиотеки
    print("\n[LIB] Third-party libraries:")
    third_party = [
        ('flask', ['Flask', 'render_template', 'request', 'jsonify', 'session', 'redirect']),
        ('requests', None),
        ('aiogram', ['Bot', 'Dispatcher', 'types']),
        ('aiohttp', None),
    ]
    
    for module, items in third_party:
        try:
            mod = __import__(module)
            print(f"  [OK] {module}")
            if items:
                for item in items:
                    if hasattr(mod, item):
                        print(f"    [OK] {item}")
                    else:
                        print(f"    [??] {item} (not found)")
                        errors.append(f"{module}.{item} not found")
        except ImportError as e:
            print(f"  [ERR] {module}: {e}")
            errors.append(f"{module}: {e}")
    
    # Локальные модули
    print("\n[LIB] Local modules:")
    local_modules = ['logger_config', 'database']
    for mod in local_modules:
        try:
            __import__(mod)
            print(f"  [OK] {mod}")
        except ImportError as e:
            print(f"  [ERR] {mod}: {e}")
            errors.append(f"{mod}: {e}")
        except Exception as e:
            print(f"  [WARN] {mod}: {type(e).__name__}: {e}")
    
    # Проверка logger_config
    print("\n[LIB] logger_config exports:")
    try:
        from logger_config import get_app_logger, get_bot_logger, get_db_logger, get_telegram_logger
        print(f"  [OK] get_app_logger")
        print(f"  [OK] get_bot_logger")
        print(f"  [OK] get_db_logger")
        print(f"  [OK] get_telegram_logger")
    except ImportError as e:
        print(f"  [ERR] logger_config imports: {e}")
        errors.append(f"logger_config: {e}")
    
    # Проверка app
    print("\n[LIB] app module:")
    try:
        import app
        print(f"  [OK] app imports successfully")
        print(f"  [OK] Flask app created: {app.app.name}")
        print(f"  [OK] Routes defined: {len(app.app.url_map._rules)} routes")
    except Exception as e:
        print(f"  [ERR] app: {type(e).__name__}: {e}")
        errors.append(f"app: {e}")
    
    # Проверка bot
    print("\n[LIB] bot module:")
    try:
        import bot
        print(f"  [OK] bot imports successfully")
    except Exception as e:
        print(f"  [ERR] bot: {type(e).__name__}: {e}")
        errors.append(f"bot: {e}")
    
    # Итоги
    print("\n" + "=" * 60)
    if errors:
        print(f"ERRORS FOUND: {len(errors)}")
        for err in errors:
            print(f"   - {err}")
        return False
    else:
        print("ALL IMPORTS VERIFIED SUCCESSFULLY!")
        return True

if __name__ == '__main__':
    success = check_imports()
    sys.exit(0 if success else 1)
