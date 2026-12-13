# Документация по тестированию FIDO Bot

## Обзор

Проект покрыт автоматическими тестами для обеспечения качества кода и предотвращения регрессий.

## Структура тестов

```
tests/
├── __init__.py
├── conftest.py              # Общие фикстуры для всех тестов
├── unit/                    # Юнит-тесты
│   ├── __init__.py
│   ├── test_models.py       # Тесты моделей данных
│   ├── test_game_logic.py   # Тесты игровой логики
│   └── test_tg_net.py       # Тесты сетевого слоя (ретраи, IP-пиннинг)
└── integration/             # Интеграционные тесты
    ├── __init__.py
    └── test_game_scenarios.py  # Тесты игровых сценариев
```

Всего: **101 тест** (юнит: models, game_logic, tg_net; интеграционные: сценарии игры).

## Установка зависимостей для тестирования

```bash
pip install -r requirements-dev.txt
```

Это установит:
- `pytest` - фреймворк для тестирования
- `pytest-cov` - покрытие кода
- `pytest-mock` - мокирование объектов
- `pytest-xdist` - параллельный запуск тестов
- Инструменты для анализа кода: `pylint`, `flake8`, `mypy`
- Автоформатирование: `black`, `isort`

## Запуск тестов

### Все тесты
```bash
python run_tests.py
```
или
```bash
pytest
```

### Только юнит-тесты
```bash
python run_tests.py
# Выбрать опцию 2
```
или
```bash
pytest tests/unit -v
```

### Только интеграционные тесты
```bash
pytest tests/integration -v
```

### С покрытием кода
```bash
python run_tests.py
# Выбрать опцию 4
```
или
```bash
pytest --cov=. --cov-report=html --cov-report=term-missing
```

После этого откройте `htmlcov/index.html` в браузере для детального отчета.

### Быстрые тесты (без медленных)
```bash
pytest -v -m "not slow"
```

### Параллельный запуск (для ускорения)
```bash
pytest -n auto
```

### Аудит паритета с C++ (headless_sim)
```bash
python headless_sim.py --games 5 --days 60      # быстрая проверка
python headless_sim.py --games 60 --days 400    # полный аудит (HEADLESS_AUDIT.md)
```
Агент-симулятор прогоняет игровую логику без Telegram/GUI/диска и сверяет
поведение с оригиналом C++ (`c_src/`). Критерий успеха: пробы OK, FAIL=0, WARN=0.
Результат пишется в `headless_out.txt`.

## Типы тестов

### 1. Юнит-тесты (`tests/unit/`)

Тестируют отдельные компоненты в изоляции.

#### test_models.py
Покрывает:
- **TestDate**: Класс Date (создание, арифметика, конвертация)
- **TestPerson**: Класс Person (инициализация, репутация)
- **TestGameState**: Класс GameState (создание игры, инициализация)
- **TestBBS**: Класс BBS
- **TestEcho**: Классы эхоконференций
- **TestConstants**: Константы игры
- **TestEdgeCases**: Граничные случаи

#### test_game_logic.py
Покрывает:
- **TestGameLogicInit**: Инициализация GameLogic
- **TestSleep**: Функция сна
- **TestWork**: Работа
- **TestBuyEquipment**: Покупка оборудования
- **TestStudy**: Система обучения
- **TestEcho**: Система эхоконференций
- **TestBBS**: Система BBS
- **TestMilitary**: Военная система
- **TestEconomicCrisis**: Экономические кризисы
- **TestEndDay**: Завершение дня
- **TestReliability**: Надежность оборудования
- **TestGameOver**: Условия окончания игры
- **TestStatusProgression**: Прогрессия статуса
- **TestMigration**: Миграция старых сохранений

#### test_tg_net.py
Покрывает сетевой слой `tg_net.py`:
- **TestRetryTransientErrors**: ретраи 429 (с учётом `Retry-After`) и 502/5xx
  с экспоненциальным бэкгофом; исчерпание ретраев; отсутствие ретрая для
  клиентских ошибок (4xx); неизменность параметров запроса при ретрае
- **TestConnectionRepin**: ре-пиннинг IP при ошибке соединения и единичный повтор

### 2. Интеграционные тесты (`tests/integration/`)

Тестируют полные игровые сценарии.

#### test_game_scenarios.py
Покрывает:
- **TestFullGameFlow**: Создание игры, карьерный рост, день/месяц
- **TestEducationScenarios**: Университет, курсы
- **TestEconomicScenarios**: Долг, кризисы
- **TestBBSScenarios**: Upload/download, баны
- **TestMilitaryScenarios**: Призыв, отсрочки
- **TestSaveLoadScenarios**: Сохранение/загрузка, миграция
- **TestGameOverScenarios**: Окончание игры
- **TestEquipmentScenarios**: Обновление оборудования
- **TestReputationScenarios**: Получение репутации

## Фикстуры (conftest.py)

Доступные фикстуры:
- `temp_dir` - временная директория
- `sample_date` - тестовая дата
- `sample_person` - тестовый персонаж
- `sample_game_state` - тестовое состояние игры
- `sample_game_logic` - тестовый объект GameLogic
- `sample_bbs` - тестовый BBS
- `mock_random` - контроль случайности

### Пример использования фикстуры

```python
def test_something(sample_game_state):
    # sample_game_state уже создан и готов к использованию
    assert sample_game_state.player.money == 500
```

## Написание новых тестов

### Шаблон юнит-теста

```python
class TestMyFeature:
    """Тесты для моей фичи"""

    def test_basic_functionality(self, sample_game_logic):
        """Тест базовой функциональности"""
        state = sample_game_logic.state

        # Arrange (подготовка)
        state.player.money = 1000

        # Act (действие)
        result = sample_game_logic.my_function()

        # Assert (проверка)
        assert state.player.money < 1000
        assert "успех" in result.lower()
```

### Шаблон интеграционного теста

```python
class TestMyScenario:
    """Тест полного сценария"""

    def test_complete_flow(self):
        """Тест полного потока"""
        # Создаем игру
        state = GameState()
        state.init_echoes()
        state.init_bbses()
        logic = GameLogic(state)

        # Выполняем сценарий
        logic.do_action1()
        logic.do_action2()

        # Проверяем результат
        assert state.some_value == expected_value
```

## Маркеры тестов

Используйте маркеры для категоризации:

```python
@pytest.mark.slow
def test_long_running():
    """Медленный тест"""
    pass

@pytest.mark.unit
def test_unit():
    """Юнит-тест"""
    pass

@pytest.mark.integration
def test_integration():
    """Интеграционный тест"""
    pass
```

Запуск по маркерам:
```bash
pytest -m unit          # Только юнит-тесты
pytest -m integration   # Только интеграционные
pytest -m "not slow"    # Без медленных тестов
```

## Покрытие кода

Порог: минимум 25% покрытия (`--cov-fail-under=25` в `pytest.ini`).
Текущее покрытие: ~30% (101 тест, ~1.5 сек).

Текущее покрытие можно проверить:
```bash
pytest --cov=. --cov-report=term-missing
```

Файлы, не требующие покрытия:
- `run_bot.py` - точка входа
- `tests/*` - сами тесты
- `*/__pycache__/*` - скомпилированные файлы

## Continuous Integration (CI)

Для настройки CI (GitHub Actions, GitLab CI и т.д.) используйте:

```yaml
# .github/workflows/tests.yml
name: Tests

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      - name: Set up Python
        uses: actions/setup-python@v2
        with:
          python-version: 3.9
      - name: Install dependencies
        run: |
          pip install -r requirements-dev.txt
      - name: Run tests
        run: |
          pytest --cov=. --cov-report=xml
      - name: Upload coverage
        uses: codecov/codecov-action@v2
```

## Отладка тестов

### Запуск одного теста
```bash
pytest tests/unit/test_models.py::TestDate::test_date_creation_with_parameters -v
```

### Запуск с выводом print
```bash
pytest -s
```

### Запуск с остановкой на первой ошибке
```bash
pytest -x
```

### Запуск с дебаггером
```bash
pytest --pdb
```

## Лучшие практики

1. **Один тест = одна проверка**: Каждый тест должен проверять одну конкретную вещь
2. **Используйте понятные имена**: `test_user_can_buy_modem_with_sufficient_money`
3. **AAA паттерн**: Arrange, Act, Assert
4. **Изолируйте тесты**: Тесты не должны зависеть друг от друга
5. **Используйте фикстуры**: Избегайте дублирования кода
6. **Тестируйте граничные случаи**: 0, отрицательные числа, максимумы
7. **Мокируйте внешние зависимости**: Telegram API, файловую систему и т.д.

## Проверка качества кода

### Линтинг
```bash
pylint *.py
flake8 *.py
```

### Проверка типов
```bash
mypy *.py
```

### Автоформатирование
```bash
black *.py
isort *.py
```

## Частые проблемы

### Тесты не находятся
- Убедитесь, что в каждой директории есть `__init__.py`
- Имена файлов должны начинаться с `test_`
- Имена классов должны начинаться с `Test`
- Имена функций должны начинаться с `test_`

### Ошибки импорта
- Проверьте, что корневая директория в PYTHONPATH
- Запускайте тесты из корня проекта
- В `conftest.py` есть `sys.path.insert(0, ...)`

### Тесты проходят локально, но не на CI
- Проверьте версии Python
- Проверьте зависимости в requirements-dev.txt
- Проверьте пути к файлам (абсолютные vs относительные)

## Метрики качества

Рекомендуемые метрики:
- **Покрытие кода**: ≥ 25% (порог `pytest.ini`); текущее ~30%
- **Время выполнения**: < 60 секунд для всех тестов
- **Flaky tests**: 0 (тесты должны быть стабильными)

## Дополнительные ресурсы

- [Документация pytest](https://docs.pytest.org/)
- [pytest-cov](https://pytest-cov.readthedocs.io/)
- [Best practices](https://docs.pytest.org/en/stable/goodpractices.html)

## Вклад в тесты

При добавлении новой функциональности:
1. Напишите тесты ДО написания кода (TDD)
2. Убедитесь, что все тесты проходят
3. Проверьте покрытие новых функций
4. Запустите линтеры

При исправлении багов:
1. Напишите тест, воспроизводящий баг
2. Исправьте баг
3. Убедитесь, что тест теперь проходит
4. Проверьте, что другие тесты не сломались
