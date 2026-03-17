#!/usr/bin/env python3
"""
Тест функции normalize_channel_username
"""

import sys
sys.path.insert(0, '.')

from app import normalize_channel_username

# Тесты
test_cases = [
    # (вход, ожидаемый выход)
    ('@durov', '@durov'),
    ('durov', '@durov'),
    ('https://t.me/durov', '@durov'),
    ('https://t.me/durov/', '@durov'),
    ('t.me/durov', '@durov'),
    ('telegram.me/durov', '@durov'),
    ('https://telegram.me/durov', '@durov'),
    ('@test_channel', '@test_channel'),
    ('test_channel', '@test_channel'),
    ('https://t.me/test_channel', '@test_channel'),
    ('-1001234567890', '-1001234567890'),
    ('  @spaced  ', '@spaced'),
    ('', None),
    (None, None),
]

print("Testing normalize_channel_username\n")
print("=" * 60)

passed = 0
failed = 0

for i, (input_val, expected) in enumerate(test_cases, 1):
    result = normalize_channel_username(input_val)
    status = "PASS" if result == expected else "FAIL"
    
    if result == expected:
        passed += 1
    else:
        failed += 1
    
    print(f"{i:2}. {status} | Input: {repr(input_val):35} | Expected: {repr(expected):15} | Got: {repr(result)}")

print("=" * 60)
print(f"Passed: {passed}/{len(test_cases)}")
print(f"Failed: {failed}/{len(test_cases)}")

if failed == 0:
    print("\nAll tests passed!")
else:
    print(f"\n{failed} test(s) failed")
    sys.exit(1)
