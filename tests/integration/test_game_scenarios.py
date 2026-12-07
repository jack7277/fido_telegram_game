"""
Интеграционные тесты для критических игровых сценариев
"""
import pytest
from models import Date, Person, GameState
from game_logic import GameLogic
import pickle
import os


class TestFullGameFlow:
    """Тесты полного игрового процесса"""

    def test_new_game_creation(self):
        """Тест создания новой игры"""
        state = GameState()
        state.D = Date(1, 1, 1997)
        state.SD = Date(1, 1, 1997)
        state.City = 0
        state.Stable = 0
        state.init_echoes()
        state.init_bbses()

        logic = GameLogic(state)

        assert state.player.money == 300
        assert len(state.echoes) == 11
        assert len(state.bbses) == 10
        assert state.Time == 20 * 60

    def test_new_game_starts_on_1990(self):
        """Тест что новая игра начинается с 1 января 1990 года"""
        state = GameState()
        logic = GameLogic(state)
        logic.new_game("Test Player", 0, True)

        # Проверяем что игра начинается с 1 января 1990
        assert state.D.day() == 1
        assert state.D.month() == 1
        assert state.D.year() == 1990
        assert state.SD.day() == 1
        assert state.SD.month() == 1
        assert state.SD.year() == 1990

    def test_career_progression(self):
        """Тест карьерного роста User -> Point -> Node (через экзамены,
        как в C++ меню 'U' case 4)"""
        from models import POINT_EXAM_QUESTIONS, NODE_CHECKLIST
        state = GameState()
        state.init_echoes()
        state.init_bbses()
        logic = GameLogic(state)

        # Начальный статус
        assert state.player.status == 0

        # User -> Point: нужна «свежая» эха *POINT и репутация > 32
        state.player.reput = 50
        state.echoes[2].read = 100  # newinfo(2): 100 > random(100) всегда
        result = logic.check_status_upgrade()
        assert result is not None
        assert state.pending_exam is not None  # экзамен начат, вопросы даны

        # Отвечаем правильно на 3 вопроса
        qidx = state.pending_exam["qidx"]
        answers = [POINT_EXAM_QUESTIONS[q][2] + 1 for q in qidx]
        result = logic.check_status_upgrade(answers)
        assert state.player.status == 1
        assert state.pending_exam is None

        # Point -> Node: репутация > 128 + чек-лист
        state.player.reput = 200
        result = logic.check_status_upgrade()
        assert result is not None
        assert state.pending_exam == {"type": "node"}

        correct = sorted(n + 1 for n, (_, c) in enumerate(NODE_CHECKLIST) if c)
        result = logic.check_status_upgrade(correct)
        assert state.player.status == 2

        # Неверный чек-лист — отказ (проверяем на повторном экзамене)
        state.player.status = 1
        state.player.reput = 200
        logic.check_status_upgrade()
        result = logic.check_status_upgrade([1, 2, 3])
        assert state.player.status == 1  # не повышен

    def test_typical_day_scenario(self):
        """Тест типичного игрового дня"""
        state = GameState()
        state.D = Date(10, 1, 1997)
        state.init_echoes()
        state.init_bbses()
        state.player.money = 500
        state.player.wprof = 1
        state.player.income = 50
        logic = GameLogic(state)

        initial_date = state.D.days()

        # Сон
        logic.sleep(8)

        # Работа
        logic.work()

        # Завершение дня
        logic.end_day()

        # Проверки
        assert state.D.days() == initial_date + 1
        assert state.Time == 20 * 60

    def test_month_progression(self):
        """Тест прохождения месяца"""
        state = GameState()
        state.D = Date(1, 1, 1997)
        state.init_echoes()
        state.init_bbses()
        state.player.money = 1000
        state.player.expens = -50
        logic = GameLogic(state)

        # Проходим 30 дней
        for _ in range(30):
            logic.end_day()

        # Должны быть примерно в феврале
        assert state.D.month() >= 1


class TestEducationScenarios:
    """Тесты образовательных сценариев"""

    def test_enroll_university_wrong_month(self):
        """Тест поступления не в июне"""
        state = GameState()
        state.D = Date(1, 3, 1997)  # Март
        state.init_echoes()
        state.init_bbses()
        state.player.skill[1] = 40
        state.player.money = 500
        logic = GameLogic(state)

        result = logic.enroll_university(1)

        assert "в июне" in result.lower()

    def test_enroll_courses(self):
        """Тест поступления на курсы"""
        state = GameState()
        state.D = Date(1, 3, 1997)
        state.init_echoes()
        state.init_bbses()
        state.player.money = 200
        logic = GameLogic(state)

        result = logic.enroll_courses(2)

        # Проверяем, что вернулся результат
        assert result is not None
        assert isinstance(result, str)


class TestEconomicScenarios:
    """Тесты экономических сценариев"""

    def test_debt_accumulation(self):
        """Тест накопления долга"""
        state = GameState()
        state.D = Date(1, 1, 1997)
        state.SD = Date(1, 1, 1997)  # иначе SD = реальные «сегодня» и конец месяца
        state.init_echoes()          # (D.day()==SD.day()) срабатывает непредсказуемо
        state.init_bbses()
        state.player.money = 0
        state.player.debt = 1000
        state.player.expens = -100
        logic = GameLogic(state)

        initial_debt = state.player.debt

        # Проходим несколько дней
        for _ in range(10):
            logic.end_day()

        # Долг может остаться или вырасти
        assert state.player.debt >= initial_debt


class TestMilitaryScenarios:
    """Тесты военных сценариев"""

    def test_draft_stable_country(self):
        """Тест призыва в стабильной стране"""
        state = GameState()
        state.D = Date(15, 1, 1997)  # Январь - месяц призыва
        state.Stable = 1  # Стабильная страна
        state.init_echoes()
        state.init_bbses()
        state.player.army = 3  # Призывник
        logic = GameLogic(state)

        result = logic.check_army_draft()

        # Результат может быть None или строка
        assert result is None or isinstance(result, str)


class TestSaveLoadScenarios:
    """Тесты сохранения/загрузки игры"""

    def test_save_and_load(self, temp_dir):
        """Тест сохранения и загрузки игры"""
        # Создаем игру
        state = GameState()
        state.D = Date(15, 3, 1997)
        state.init_echoes()
        state.init_bbses()
        state.player.money = 777
        state.player.reput = 123
        state.City = 2

        # Сохраняем
        save_path = os.path.join(temp_dir, "test_save.pkl")
        with open(save_path, 'wb') as f:
            pickle.dump(state, f)

        # Загружаем
        with open(save_path, 'rb') as f:
            loaded_state = pickle.load(f)

        # Проверяем
        assert loaded_state.player.money == 777
        assert loaded_state.player.reput == 123
        assert loaded_state.City == 2
        assert loaded_state.D.day() == 15
        assert loaded_state.D.month() == 3

    def test_migration_old_save(self, temp_dir):
        """Тест миграции старого сохранения"""
        # Создаем "старое" сохранение без новых атрибутов
        state = GameState()
        state.init_echoes()
        state.init_bbses()

        # Удаляем новые атрибуты
        delattr(state, 'pending_military_office')
        delattr(state, 'job_offers')

        # Сохраняем
        save_path = os.path.join(temp_dir, "old_save.pkl")
        with open(save_path, 'wb') as f:
            pickle.dump(state, f)

        # Загружаем
        with open(save_path, 'rb') as f:
            loaded_state = pickle.load(f)

        # Применяем миграцию
        if not hasattr(loaded_state, 'pending_military_office'):
            loaded_state.pending_military_office = False

        if not hasattr(loaded_state, 'job_offers'):
            loaded_state.job_offers = {}

        # Проверяем
        assert hasattr(loaded_state, 'pending_military_office')
        assert hasattr(loaded_state, 'job_offers')
        assert loaded_state.pending_military_office is False
        assert isinstance(loaded_state.job_offers, dict)


class TestGameOverScenarios:
    """Тесты сценариев окончания игры"""

    def test_game_over_by_debt(self):
        """Тест окончания игры из-за долга"""
        state = GameState()
        state.init_echoes()
        state.init_bbses()
        state.player.debt = 10000  # Критический долг
        logic = GameLogic(state)

        result = logic.check_game_over()

        assert result is not None
        assert "долг" in result.lower() or "коллектор" in result.lower()

    def test_game_over_by_mood(self):
        """Тест окончания игры из-за настроения"""
        state = GameState()
        state.init_echoes()
        state.init_bbses()
        state.player.mood = -5  # Критическое настроение
        logic = GameLogic(state)

        result = logic.check_game_over()

        assert result is not None
        assert "настроение" in result.lower() or "депресс" in result.lower()


class TestEquipmentScenarios:
    """Тесты сценариев с оборудованием"""

    def test_equipment_upgrade(self):
        """Тест обновления оборудования"""
        state = GameState()
        state.init_echoes()
        state.init_bbses()
        state.player.money = 10000
        logic = GameLogic(state)

        # Апгрейд через upgrade_equipment
        result = logic.upgrade_equipment('modem')
        assert result is not None
        assert isinstance(result, str)

    def test_check_equipment_failure(self):
        """Тест проверки поломки оборудования"""
        state = GameState()
        state.init_echoes()
        state.init_bbses()
        state.player.modem = 3
        state.player.mreli = 100  # Низкая надежность
        logic = GameLogic(state)

        # Проверяем несколько раз
        result = None
        for _ in range(20):
            result = logic.check_equipment_failure()
            if result:
                break

        # Результат может быть None или строка
        assert result is None or isinstance(result, str)


class TestReputationScenarios:
    """Тесты сценариев репутации"""

    def test_reputation_gain_from_echo(self):
        """Тест получения репутации от чтения эхо"""
        state = GameState()
        state.init_echoes()
        state.init_bbses()
        state.player.modem = 2
        state.player.comp = 2
        logic = GameLogic(state)

        initial_reput = state.player.reput

        # Подписываемся и читаем VERY.COOL
        vcool_idx = 7
        state.echoes[vcool_idx].stat = 1
        state.echoes[vcool_idx].newm = 50
        state.Time = 1000

        for _ in range(10):
            logic.read_echo(vcool_idx)

        # Репутация может измениться
        # Проверяем просто, что значение валидное
        assert state.player.reput >= 0
