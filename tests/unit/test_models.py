"""
Юнит-тесты для models.py
"""
import pytest
from models import (
    Date, Person, GameState, BBS, Echo,
    NetmailEcho, LocalEcho, PointEcho, ExchEcho,
    BllogEcho, RuanekdotEcho, JobEcho, VcoolEcho,
    HardwEcho, SoftwEcho, FechoEcho,
    STATUS_NAMES, PROF_NAMES, CITIES
)


class TestDate:
    """Тесты для класса Date"""

    def test_date_creation_with_parameters(self):
        """Тест создания даты с параметрами"""
        d = Date(15, 6, 1997)
        assert d.day() == 15
        assert d.month() == 6
        assert d.year() == 1997

    def test_date_creation_default(self):
        """Тест создания даты по умолчанию (текущая дата)"""
        d = Date()
        assert d.year() >= 1997
        assert 1 <= d.month() <= 12
        assert 1 <= d.day() <= 31

    def test_date_setters(self):
        """Тест установки компонентов даты"""
        d = Date(1, 1, 1997)
        d.setday(25)
        d.setmonth(12)
        d.setyear(1998)
        assert d.day() == 25
        assert d.month() == 12
        assert d.year() == 1998

    def test_date_arithmetic_add(self):
        """Тест сложения дат"""
        d = Date(1, 1, 1997)
        d += 10
        assert d.day() == 11
        assert d.month() == 1
        assert d.year() == 1997

    def test_date_arithmetic_add_month_overflow(self):
        """Тест переполнения месяца при сложении"""
        d = Date(25, 1, 1997)
        d += 10
        assert d.day() == 4
        assert d.month() == 2
        assert d.year() == 1997

    def test_date_arithmetic_add_year_overflow(self):
        """Тест переполнения года при сложении"""
        d = Date(25, 12, 1997)
        d += 10
        assert d.day() == 4
        assert d.month() == 1
        assert d.year() == 1998

    def test_date_arithmetic_sub(self):
        """Тест вычитания дней из даты"""
        d = Date(15, 1, 1997)
        d -= 10
        assert d.day() == 5
        assert d.month() == 1
        assert d.year() == 1997

    def test_date_difference(self):
        """Тест разницы между датами"""
        d1 = Date(1, 1, 1997)
        d2 = Date(11, 1, 1997)
        assert d2 - d1 == 10

    def test_date_weekday(self):
        """Тест определения дня недели"""
        d = Date(1, 1, 1997)  # Среда
        weekday = d.weekday()
        assert 0 <= weekday <= 6

    def test_date_string_representation(self):
        """Тест строкового представления даты"""
        d = Date(5, 3, 1997)
        assert str(d) == "05.03.1997"

    def test_date_leap_year(self):
        """Тест високосного года"""
        d = Date(28, 2, 1996)  # 1996 - високосный
        d += 1
        assert d.day() == 29
        assert d.month() == 2

    def test_date_days_in_month(self):
        """Тест количества дней в месяце"""
        d = Date(1, 1, 1997)
        assert d.daysinmonth() == 31
        d.setmonth(2)
        assert d.daysinmonth() == 28


class TestPerson:
    """Тесты для класса Person"""

    def test_person_creation(self):
        """Тест создания персонажа"""
        p = Person()
        assert p.name == "Player"
        assert p.status == 0
        assert p.money == 300
        assert p.mood == 60
        assert len(p.skill) == 4

    def test_person_reputation_calculation(self):
        """Тест расчета репутации"""
        p = Person()
        p.reput = 100
        p.skill = [0, 10, 20, 30]
        assert p.reput_() == 100 + 10 + 20 + 30

    def test_person_initial_values(self):
        """Тест начальных значений персонажа"""
        p = Person()
        assert p.debt == 0
        assert p.virus == 0
        assert p.ftime == 20 * 60  # 20 часов в минутах
        assert p.army == 2


class TestGameState:
    """Тесты для класса GameState"""

    def test_game_state_creation(self):
        """Тест создания состояния игры"""
        state = GameState()
        assert state.Time == 20 * 60
        assert state.City == 0
        assert state.Style == 0
        assert state.Stable == 0
        assert state.E == 11
        assert state.pending_military_office is False
        assert isinstance(state.job_offers, dict)

    def test_game_state_init_echoes(self):
        """Тест инициализации эхо"""
        state = GameState()
        state.City = 0  # Москва
        state.init_echoes()
        assert len(state.echoes) == 11
        assert isinstance(state.echoes[0], NetmailEcho)
        assert isinstance(state.echoes[1], LocalEcho)
        # Проверяем, что у эхо с префиксом города добавлен префикс
        assert state.echoes[2].name.startswith("MO.")

    def test_game_state_init_bbses(self):
        """Тест инициализации BBS"""
        state = GameState()
        state.init_bbses()
        assert len(state.bbses) == 10
        for bbs in state.bbses:
            assert isinstance(bbs, BBS)
            assert bbs.soft > 0
            assert 0 <= bbs.modem <= 5

    def test_game_state_cities(self):
        """Тест различных городов"""
        state = GameState()
        for city_idx in range(len(CITIES)):
            state.City = city_idx
            state.init_echoes()
            expected_prefix = CITIES[city_idx]["prefix"]
            assert state.echoes[2].name.startswith(expected_prefix)


class TestBBS:
    """Тесты для класса BBS"""

    def test_bbs_creation(self):
        """Тест создания BBS"""
        bbs = BBS("Test BBS", 0)
        assert bbs.name == "Test BBS"
        assert bbs.bbs_id == 0
        assert bbs.mxtime == 0
        assert bbs.time == 0
        assert bbs.U == 0
        assert bbs.D == 0

    def test_bbs_initial_state(self):
        """Тест начального состояния BBS"""
        bbs = BBS("Test", 5)
        assert bbs.down == 0
        assert len(bbs.ech) == 8


class TestEcho:
    """Тесты для классов эхоконференций"""

    def test_echo_creation(self):
        """Тест создания базового эхо"""
        echo = Echo("TEST.ECHO")
        assert echo.name == "TEST.ECHO"
        assert echo.stat == 0
        assert echo.mark == 0
        assert echo.msg == 0
        assert echo.newm == 0

    def test_netmail_echo(self):
        """Тест Netmail эхо"""
        echo = NetmailEcho()
        assert echo.name == "NETMAIL"
        assert echo.izverg == 0
        assert echo.traf == 0

    def test_local_echo(self):
        """Тест Local эхо"""
        echo = LocalEcho()
        assert echo.name == "LOCAL.PVT"
        assert echo.izverg == 0
        assert echo.traf == 10

    def test_ruanekdot_echo(self):
        """Тест RU.ANEKDOT эхо"""
        echo = RuanekdotEcho()
        assert echo.name == "RU.ANEKDOT"
        assert echo.izverg == 4.0
        assert echo.traf == 70

    def test_job_echo(self):
        """Тест *JOB эхо"""
        echo = JobEcho()
        assert echo.name == "*JOB"
        assert echo.izverg == 2.0
        assert echo.traf == 35

    def test_vcool_echo(self):
        """Тест VERY.COOL эхо"""
        echo = VcoolEcho()
        assert echo.name == "VERY.COOL"
        assert echo.izverg == 2.0
        assert echo.traf == 45

    def test_hardw_echo(self):
        """Тест SU.HARDW эхо"""
        echo = HardwEcho()
        assert echo.name == "SU.HARDW"
        assert echo.traf == 100

    def test_softw_echo(self):
        """Тест SU.SOFTW эхо"""
        echo = SoftwEcho()
        assert echo.name == "SU.SOFTW"
        assert echo.traf == 100


class TestConstants:
    """Тесты для констант"""

    def test_status_names(self):
        """Тест названий статусов"""
        assert len(STATUS_NAMES) == 4
        assert STATUS_NAMES[0] == "User"
        assert STATUS_NAMES[3] == "NC"

    def test_prof_names(self):
        """Тест названий профессий"""
        assert len(PROF_NAMES) == 4
        assert PROF_NAMES[1] == "Programming"

    def test_cities(self):
        """Тест списка городов"""
        # Точный паритет с C++ cities[] (FIDO.CPP:131-173): 22 города
        assert len(CITIES) == 22
        assert CITIES[0]["name"] == "Moscow"
        assert CITIES[0]["prefix"] == "MO."
        assert CITIES[1]["name"] == "Saint Petersburg"
        assert CITIES[1]["prefix"] == "SPB."
        # C++: {"Нижний Тагил","NT."} — не Нижний Новгород!
        assert CITIES[12]["name"] == "Nizhny Tagil"
        assert CITIES[12]["prefix"] == "NT."
        assert CITIES[21]["name"] == "Chelyabinsk"
        assert CITIES[21]["prefix"] == "CHEL."
        # Города, которых нет в C++, быть не должно
        assert not any(c["prefix"] == "DZR." for c in CITIES)
        assert not any(c["prefix"] == "NN." for c in CITIES)


class TestEdgeCases:
    """Тесты граничных случаев"""

    def test_date_month_overflow_beyond_12(self):
        """Тест переполнения месяца больше 12"""
        d = Date(1, 12, 1997)
        d.setmonth(13)
        # month 13 = 13 % 12 + 1 = 2 (февраль следующего года)
        assert d.month() == 2
        assert d.year() == 1998

    def test_person_negative_money(self):
        """Тест отрицательных денег"""
        p = Person()
        p.money = -100
        assert p.money < 0

    def test_date_large_addition(self):
        """Тест добавления большого количества дней"""
        d = Date(1, 1, 1997)
        d += 365
        assert d.year() == 1998
        # Должна быть примерно та же дата (с учетом високосного года)
        assert d.month() == 1 or d.month() == 12

    def test_person_max_reputation(self):
        """Тест максимальной репутации"""
        p = Person()
        p.reput = 10000
        p.skill = [0, 255, 255, 255]
        total = p.reput_()
        assert total == 10000 + 255 + 255 + 255
