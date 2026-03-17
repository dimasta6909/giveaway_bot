#!/usr/bin/env python3
"""
Проверка завершённости всех функций в app.py
"""

import ast

def check_function_completeness():
    with open('app.py', 'r', encoding='utf-8') as f:
        code = f.read()
    
    tree = ast.parse(code)
    
    print("=" * 80)
    print("FUNCTION COMPLETENESS CHECK")
    print("=" * 80)
    
    functions = []
    issues = []
    
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef):
            # Пропускаем декорированные функции (маршруты Flask)
            is_route = any(
                isinstance(dec, ast.Call) and 
                hasattr(dec.func, 'attr') and 
                dec.func.attr == 'route'
                for dec in node.decorator_list
            )
            
            # Получаем последнюю строку тела функции
            body = node.body
            if body:
                last_stmt = body[-1]
                
                # Проверяем тип последнего утверждения
                has_return = isinstance(last_stmt, ast.Return)
                has_raise = isinstance(last_stmt, ast.Raise)
                
                # Для Flask routes нормально возвращать jsonify
                last_line_info = ""
                if has_return:
                    if isinstance(last_stmt.value, ast.Call):
                        if isinstance(last_stmt.value.func, ast.Name):
                            last_line_info = f"return {last_stmt.value.func.id}()"
                        elif isinstance(last_stmt.value.func, ast.Attribute):
                            last_line_info = f"return {last_stmt.value.func.attr}()"
                    else:
                        last_line_info = "return value"
                elif has_raise:
                    last_line_info = "raise exception"
                else:
                    last_line_info = type(last_stmt).__name__
                
                func_info = {
                    'name': node.name,
                    'line': node.lineno,
                    'has_return': has_return or is_route,
                    'has_raise': has_raise,
                    'last_line': last_line_info,
                    'is_route': is_route,
                    'args': [arg.arg for arg in node.args.args]
                }
                
                functions.append(func_info)
                
                # Проверяем потенциальные проблемы
                if not has_return and not has_raise and not is_route:
                    if node.name not in ['init_db', 'save_user']:  # Эти функции могут не иметь return
                        issues.append(f"[WARN] {node.name} (line {node.lineno}): no explicit return")
    
    print(f"\nTotal functions: {len(functions)}\n")
    
    # Группируем по типам
    routes = [f for f in functions if f['is_route']]
    utils = [f for f in functions if not f['is_route']]
    
    print(f"Flask routes: {len(routes)}")
    print(f"Utility functions: {len(utils)}")
    
    print("\n" + "-" * 80)
    print("UTILITY FUNCTIONS")
    print("-" * 80)
    for func in sorted(utils, key=lambda x: x['line']):
        status = "[OK]" if func['has_return'] or func['name'] in ['init_db', 'save_user'] else "[??]"
        print(f"{status} {func['name']:30} line {func['line']:4} | {func['last_line']}")
    
    print("\n" + "-" * 80)
    print("FLASK ROUTES")
    print("-" * 80)
    for func in sorted(routes, key=lambda x: x['line']):
        print(f"[OK] {func['name']:30} line {func['line']:4} | {func['last_line']}")
    
    print("\n" + "=" * 80)
    if issues:
        print(f"POTENTIAL ISSUES: {len(issues)}")
        for issue in issues:
            print(f"  {issue}")
    else:
        print("ALL FUNCTIONS COMPLETED CORRECTLY!")
    
    print("=" * 80)
    
    return len(issues) == 0

if __name__ == '__main__':
    import sys
    success = check_function_completeness()
    sys.exit(0 if success else 1)
