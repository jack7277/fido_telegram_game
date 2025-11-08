#!/usr/bin/env python3
"""
Скрипт для запуска тестов FIDO Bot
"""
import sys
import subprocess
import os


def run_command(cmd, description):
    """Запустить команду и вывести результат"""
    print(f"\n{'='*60}")
    print(f"  {description}")
    print(f"{'='*60}\n")

    result = subprocess.run(cmd, shell=True)

    if result.returncode != 0:
        print(f"\n❌ ОШИБКА: {description} завершилось с кодом {result.returncode}")
        return False
    else:
        print(f"\n✅ {description} успешно завершено")
        return True


def main():
    """Главная функция"""
    print("""
╔═══════════════════════════════════════════════════════════╗
║            FIDO Bot - Запуск тестов                        ║
╚═══════════════════════════════════════════════════════════╝
    """)

    # Проверка установки pytest
    try:
        import pytest
    except ImportError:
        print("❌ pytest не установлен!")
        print("Установите зависимости: pip install -r requirements-dev.txt")
        sys.exit(1)

    tests_passed = True

    # Выбор режима
    if len(sys.argv) > 1:
        mode = sys.argv[1]
    else:
        print("Выберите режим тестирования:")
        print("  1. Все тесты")
        print("  2. Только юнит-тесты")
        print("  3. Только интеграционные тесты")
        print("  4. С покрытием кода")
        print("  5. Быстрые тесты (без медленных)")

        try:
            choice = input("\nВаш выбор (1-5): ").strip()
        except KeyboardInterrupt:
            print("\n\nТестирование отменено")
            sys.exit(0)

        mode_map = {
            '1': 'all',
            '2': 'unit',
            '3': 'integration',
            '4': 'coverage',
            '5': 'fast'
        }
        mode = mode_map.get(choice, 'all')

    # Запуск тестов в зависимости от режима
    if mode == 'unit':
        tests_passed = run_command(
            'pytest tests/unit -v',
            "Юнит-тесты"
        )

    elif mode == 'integration':
        tests_passed = run_command(
            'pytest tests/integration -v',
            "Интеграционные тесты"
        )

    elif mode == 'coverage':
        tests_passed = run_command(
            'pytest --cov=. --cov-report=html --cov-report=term-missing',
            "Тесты с покрытием кода"
        )
        if tests_passed:
            print("\n📊 Отчет о покрытии создан в директории htmlcov/")
            print("   Откройте htmlcov/index.html в браузере")

    elif mode == 'fast':
        tests_passed = run_command(
            'pytest -v -m "not slow"',
            "Быстрые тесты"
        )

    else:  # all
        tests_passed = run_command(
            'pytest -v',
            "Все тесты"
        )

    # Итоговый результат
    print(f"\n{'='*60}")
    if tests_passed:
        print("✅ ВСЕ ТЕСТЫ ПРОШЛИ УСПЕШНО!")
    else:
        print("❌ НЕКОТОРЫЕ ТЕСТЫ НЕ ПРОШЛИ")
    print(f"{'='*60}\n")

    sys.exit(0 if tests_passed else 1)


if __name__ == '__main__':
    main()
