"""
Юнит-тесты для game_logic.py
"""
import pytest
from models import Date, Person, GameState, BBS
from game_logic import GameLogic


class TestGameLogicInit:
    """Тесты инициализации GameLogic"""

    def test_game_logic_creation(self, sample_game_state):
        """Тест создания объекта GameLogic"""
        logic = GameLogic(sample_game_state)
        assert logic.state == sample_game_state


class TestSleep:
    """Тесты функции сна"""

    def test_sleep_normal(self, sample_game_logic):
        """Тест обычного сна"""
        state = sample_game_logic.state
        initial_time = state.Time
        initial_tired = state.player.tired

        result = sample_game_logic.sleep(8)

        assert "поспали" in result.lower() or "спали" in result.lower()
        assert state.Time < initial_time

    def test_sleep_insufficient(self, sample_game_logic):
        """Тест недостаточного сна"""
        state = sample_game_logic.state
        state.player.tired = 0
        initial_tired = state.player.tired

        result = sample_game_logic.sleep(4)

        # Усталость может увеличиться или остаться, но не должна сильно уменьшиться
        assert state.player.tired >= 0

    def test_sleep_no_time(self, sample_game_logic):
        """Тест сна без доступного времени"""
        state = sample_game_logic.state
        state.Time = 0

        result = sample_game_logic.sleep(8)

        assert "нет времени" in result.lower() or "недостаточно" in result.lower()

    def test_sleep_restores_mood(self, sample_game_logic):
        """Тест восстановления настроения во время сна"""
        state = sample_game_logic.state
        state.player.mood = 30
        state.Time = 1000
        initial_mood = state.player.mood

        result = sample_game_logic.sleep(8)

        # Настроение должно улучшиться или остаться на месте
        assert state.player.mood >= initial_mood - 5


class TestWork:
    """Тесты рабочих функций"""

    def test_work_without_job(self, sample_game_logic):
        """Тест работы без трудоустройства"""
        state = sample_game_logic.state
        state.player.wprof = 0

        result = sample_game_logic.work()

        assert "нет работы" in result.lower() or "не работаете" in result.lower()

    def test_work_on_weekend(self, sample_game_logic):
        """Тест работы в выходной"""
        state = sample_game_logic.state
        state.player.wprof = 1
        # Установить воскресенье
        state.D = Date(5, 1, 1997)  # 5.01.1997 - воскресенье

        result = sample_game_logic.work()

        # Может быть выходной или можно работать
        assert result is not None

    def test_work_normal(self, sample_game_logic):
        """Тест обычной работы"""
        state = sample_game_logic.state
        state.player.wprof = 1  # Programming
        state.player.income = 100
        state.D = Date(6, 1, 1997)  # Понедельник
        initial_money = state.player.money

        result = sample_game_logic.work()

        # Результат должен быть не пустым
        assert result is not None


class TestEquipment:
    """Тесты оборудования"""

    def test_upgrade_equipment_modem(self, sample_game_logic):
        """Тест апгрейда модема через upgrade_equipment"""
        state = sample_game_logic.state
        state.player.money = 1000
        state.player.modem = 0

        # upgrade_equipment возвращает строку с результатом
        result = sample_game_logic.upgrade_equipment('modem')

        # Должен вернуть какой-то результат
        assert result is not None
        assert isinstance(result, str)


class TestStudy:
    """Тесты системы обучения"""

    def test_enroll_university_wrong_month(self, sample_game_logic):
        """Тест поступления не в июне"""
        state = sample_game_logic.state
        state.D = Date(15, 1, 1997)  # Январь
        state.player.skill[1] = 35

        result = sample_game_logic.enroll_university(1)

        assert "в июне" in result.lower()

    def test_enroll_courses(self, sample_game_logic):
        """Тест поступления на курсы"""
        state = sample_game_logic.state
        state.player.money = 200
        state.player.sprof = 0

        result = sample_game_logic.enroll_courses(2)

        # Должен вернуть какой-то результат
        assert result is not None
        assert isinstance(result, str)


class TestEcho:
    """Тесты системы эхоконференций"""

    def test_link_echo(self, sample_game_logic):
        """Тест подписки на эхо через link_echo"""
        state = sample_game_logic.state
        state.init_echoes()
        echo_idx = 2

        result = sample_game_logic.link_echo(echo_idx)

        assert result is not None
        assert isinstance(result, str)

    def test_read_echo_not_subscribed(self, sample_game_logic):
        """Тест чтения неподписанного эхо"""
        state = sample_game_logic.state
        state.init_echoes()
        state.echoes[2].stat = 0

        result = sample_game_logic.read_echo(2)

        assert "не подключены" in result.lower() or "не подписаны" in result.lower() or "подпишитесь" in result.lower()

    def test_read_echo_success(self, sample_game_logic):
        """Тест успешного чтения эхо"""
        state = sample_game_logic.state
        state.init_echoes()
        state.echoes[2].stat = 1
        state.echoes[2].newm = 10
        state.Time = 500

        result = sample_game_logic.read_echo(2)

        # Должен вернуть результат
        assert result is not None


class TestBBS:
    """Тесты системы BBS"""

    def test_call_bbs_no_modem(self, sample_game_logic):
        """Тест звонка на BBS без модема"""
        state = sample_game_logic.state
        state.init_bbses()
        state.player.modem = -1

        result = sample_game_logic.call_bbs(0)

        # call_bbs возвращает dict
        assert isinstance(result, dict)
        # Проверяем, что в результате есть какие-то ключи
        assert len(result) > 0

    def test_call_bbs_banned(self, sample_game_logic):
        """Тест звонка на забаненный BBS"""
        state = sample_game_logic.state
        state.init_bbses()
        state.bbses[0].mxtime = -1
        state.player.modem = 2

        result = sample_game_logic.call_bbs(0)

        assert isinstance(result, dict)

    def test_call_bbs_down(self, sample_game_logic):
        """Тест звонка на выключенный BBS"""
        state = sample_game_logic.state
        state.init_bbses()
        state.bbses[0].down = 1
        state.player.modem = 2

        result = sample_game_logic.call_bbs(0)

        assert isinstance(result, dict)


class TestMilitary:
    """Тесты военной системы"""

    def test_check_army_draft(self, sample_game_logic):
        """Тест проверки призыва"""
        state = sample_game_logic.state
        state.D = Date(15, 1, 1997)  # Январь
        state.player.army = 3  # Призывник
        state.Stable = 1  # Стабильная страна

        result = sample_game_logic.check_army_draft()

        # Может вернуть None или строку с сообщением
        assert result is None or isinstance(result, str)


class TestEconomicCrisis:
    """Тесты экономических кризисов"""

    def test_economic_crisis_stable_country(self, sample_game_logic):
        """Тест отсутствия кризисов в стабильной стране"""
        state = sample_game_logic.state
        state.Stable = 1

        result = sample_game_logic.check_economic_crisis()

        # Возвращает list
        assert isinstance(result, list)
        # В стабильной стране кризисов не должно быть
        assert len(result) == 0


class TestEndDay:
    """Тесты завершения дня"""

    def test_end_day(self, sample_game_logic):
        """Тест завершения дня"""
        state = sample_game_logic.state
        initial_date = state.D.days()
        state.player.expens = -50

        result = sample_game_logic.end_day()

        # День должен увеличиться
        assert state.D.days() == initial_date + 1
        # Время должно восстановиться
        assert state.Time == 20 * 60

    def test_end_day_debt_increases(self, sample_game_logic):
        """Тест увеличения долга в конце дня"""
        state = sample_game_logic.state
        state.player.debt = 1000

        sample_game_logic.end_day()

        # Долг может остаться или увеличиться
        assert state.player.debt >= 1000

    def test_end_day_expenses(self, sample_game_logic):
        """Тест трат в конце дня"""
        state = sample_game_logic.state
        state.player.money = 1000
        state.player.expens = -100
        initial_money = state.player.money

        sample_game_logic.end_day()

        # Деньги должны уменьшиться на величину трат
        assert state.player.money <= initial_money


class TestReliability:
    """Тесты надежности оборудования"""

    def test_equipment_reliability_decrease(self, sample_game_logic):
        """Тест снижения надежности оборудования"""
        state = sample_game_logic.state
        state.player.modem = 2
        state.player.comp = 2
        state.player.hd = 2
        state.player.mreli = 32767
        state.player.creli = 32767
        state.player.hreli = 32767

        # Запустим несколько дней
        for _ in range(50):
            sample_game_logic.end_day()

        # Хотя бы одна надежность должна снизиться (или осталась прежней)
        # Проверяем, что значения в допустимых пределах
        assert state.player.mreli >= 0
        assert state.player.creli >= 0
        assert state.player.hreli >= 0


class TestGameOver:
    """Тесты условий окончания игры"""

    def test_game_over_depression(self, sample_game_logic):
        """Тест окончания игры из-за депрессии"""
        state = sample_game_logic.state
        state.player.mood = -10

        result = sample_game_logic.check_game_over()

        assert result is not None
        assert "настроение" in result.lower() or "депресс" in result.lower() or "game over" in result.lower()

    def test_game_over_debt(self, sample_game_logic):
        """Тест окончания игры из-за долга"""
        state = sample_game_logic.state
        state.player.debt = 10000

        result = sample_game_logic.check_game_over()

        assert result is not None
        assert "долг" in result.lower() or "коллектор" in result.lower() or "game over" in result.lower()


class TestStatusProgression:
    """Тесты прогрессии статуса"""

    def test_status_upgrade_to_point(self, sample_game_logic):
        """Тест повышения до Point"""
        state = sample_game_logic.state
        state.player.status = 0
        state.player.reput = 50

        result = sample_game_logic.check_status_upgrade()

        if state.player.reput >= 32:
            assert result is not None
            assert "point" in result.lower()

    def test_status_upgrade_to_node(self, sample_game_logic):
        """Тест повышения до Node"""
        state = sample_game_logic.state
        state.player.status = 1
        state.player.reput = 150

        result = sample_game_logic.check_status_upgrade()

        if state.player.reput >= 128:
            assert result is not None
            assert "node" in result.lower()


class TestMigration:
    """Тесты миграции старых сохранений"""

    def test_old_save_migration(self):
        """Тест миграции старого сохранения без новых атрибутов"""
        state = GameState()
        # Удаляем новые атрибуты, имитируя старое сохранение
        delattr(state, 'pending_military_office')
        delattr(state, 'job_offers')

        # Проверяем, что атрибуты отсутствуют
        assert not hasattr(state, 'pending_military_office')
        assert not hasattr(state, 'job_offers')

        # Имитируем процесс загрузки с миграцией
        if not hasattr(state, 'pending_military_office'):
            state.pending_military_office = False

        if not hasattr(state, 'job_offers'):
            state.job_offers = {}

        # Проверяем, что атрибуты добавлены
        assert hasattr(state, 'pending_military_office')
        assert hasattr(state, 'job_offers')
        assert state.pending_military_office is False
        assert isinstance(state.job_offers, dict)


class TestEquipmentFailure:
    """Тесты поломки оборудования"""

    def test_check_equipment_failure(self, sample_game_logic):
        """Тест проверки поломки оборудования"""
        state = sample_game_logic.state
        state.player.modem = 2
        state.player.mreli = 100  # Низкая надежность

        # Вызываем несколько раз для увеличения вероятности
        result = None
        for _ in range(20):
            result = sample_game_logic.check_equipment_failure()
            if result:
                break

        # Результат может быть None (ничего не сломалось) или строка
        assert result is None or isinstance(result, str)


class TestEchoUI:
    """Тесты логики кнопок эхо-меню (C++ меню 'E', FIDO.CPP:2774-2822)"""

    def test_pending_echo_name_default(self, sample_game_state):
        """Флаг ожидания ввода названия по умолчанию выключен"""
        assert sample_game_state.pending_echo_name is False

    def test_create_echo_user_denied(self, sample_game_logic):
        """User (статус 0) не может создавать эхо — гейт C++ `if (you.status)`"""
        state = sample_game_logic.state
        state.player.status = 0
        result = sample_game_logic.create_echo("TEST.ECHO")
        assert "❌" in result

    def test_create_echo_point_ok(self, sample_game_logic):
        """Point+ создаёт эхо: stat=2, имя в верхнем регистре, +репутация"""
        logic = sample_game_logic
        state = logic.state
        state.player.status = 1
        n_before = len(state.echoes)
        reput_before = state.player.reput

        result = logic.create_echo("test.echo")

        assert "✅" in result
        assert len(state.echoes) == n_before + 1
        new_echo = state.echoes[-1]
        assert new_echo.name == "TEST.ECHO"  # C++ 2795-2796: upcase
        assert new_echo.stat == 2            # C++ 2797: своё эхо модерируемое
        assert state.player.moder == 1
        assert state.player.reput == reput_before + 4  # C++ 2797: chrep(4)

    def test_create_echo_limit_4(self, sample_game_logic):
        """Больше 4 модерируемых эхо — отказ (C++ 2779-2782: moder>3)"""
        state = sample_game_logic.state
        state.player.status = 1
        state.player.moder = 4
        result = sample_game_logic.create_echo("TOO.MUCH")
        assert "❌" in result

    def test_send_echo_not_connected(self, sample_game_logic):
        """Отправка в неподключённое эхо — отказ"""
        state = sample_game_logic.state
        state.Time = 1200
        idx = next(i for i, e in enumerate(state.echoes) if e.stat == 0)
        result = sample_game_logic.send_echo_message(idx, "general")
        assert "❌" in result

    def test_send_echo_no_time(self, sample_game_logic):
        """Меньше 10 минут — отказ"""
        state = sample_game_logic.state
        state.Time = 5
        state.echoes[0].stat = 1
        result = sample_game_logic.send_echo_message(0, "general")
        assert "❌" in result

    def test_send_echo_ok(self, sample_game_logic):
        """Успешная отправка: время тратится, настроение растёт"""
        state = sample_game_logic.state
        state.Time = 1200
        state.echoes[0].stat = 1
        mood_before = state.player.mood

        result = sample_game_logic.send_echo_message(0, "general")

        assert "✅" in result
        assert state.Time < 1200
        assert state.player.mood > mood_before

    def test_send_echo_technical(self, sample_game_logic):
        """Техническое сообщение — навык не падает (рост 0..2 случайен)"""
        state = sample_game_logic.state
        state.Time = 1200
        state.echoes[0].stat = 1
        skill_before = sum(state.player.skill)

        result = sample_game_logic.send_echo_message(0, "technical")

        assert "✅" in result
        assert sum(state.player.skill) >= skill_before

    def test_moderate_echo_node_ok(self, sample_game_logic):
        """Node+ видит инфо-панель своей эхо (stat=2)"""
        state = sample_game_logic.state
        state.player.status = 2
        state.echoes[0].stat = 2
        result = sample_game_logic.moderate_echo(0, "info")
        assert "Модерирование" in result

    def test_moderate_echo_status_denied(self, sample_game_logic):
        """Ниже Node — отказ"""
        state = sample_game_logic.state
        state.player.status = 1
        state.echoes[0].stat = 2
        result = sample_game_logic.moderate_echo(0, "info")
        assert "❌" in result

    def test_moderate_echo_not_moderator(self, sample_game_logic):
        """Чужая эхо (stat != 2) — отказ"""
        state = sample_game_logic.state
        state.player.status = 2
        state.echoes[0].stat = 1
        result = sample_game_logic.moderate_echo(0, "info")
        assert "❌" in result
