"""
Основные модели данных для игры FIDO
Конвертировано из C++ в Python 3
"""
from datetime import datetime
from typing import List, Optional
import random


class Date:
    """Класс даты в стиле DOS с упакованным форматом"""

    MOFS = [0, 31, 31+28, 31+28+31, 31+28+31+30, 31+28+31+30+31,
            31+28+31+30+31+30, 31+28+31+30+31+30+31, 31+28+31+30+31+30+31+31,
            31+28+31+30+31+30+31+31+30, 31+28+31+30+31+30+31+31+30+31,
            31+28+31+30+31+30+31+31+30+31+30]

    def __init__(self, day: int = 0, month: int = 0, year: int = 0):
        if day == 0:
            self.Date = self.getcurdate()
        else:
            self.Date = 0
            self.setdate(day, month, year)

    @staticmethod
    def getcurdate() -> int:
        """Получить текущую дату в формате DOS"""
        now = datetime.now()
        d = now.day
        d |= (now.month << 5)
        d |= ((now.year - 1980) << 9)
        return d

    def year(self) -> int:
        return ((self.Date & 0xFE00) >> 9) + 1980

    def month(self) -> int:
        return (self.Date & 0x01E0) >> 5

    def day(self) -> int:
        return self.Date & 0x001F

    def year_(self) -> int:
        return (self.Date & 0xFE00) >> 9

    def setyear(self, year: int):
        self.Date &= ~0xFE00
        self.Date |= (year - 1980) << 9

    def setmonth(self, month: int):
        if month > 12:
            self.setyear(self.year() + month // 12)
            month = month % 12 + 1
        self.Date &= ~0x01E0
        self.Date |= month << 5

    def setday(self, day: int):
        self.Date &= ~0x001F
        self.Date |= day

    def setdate(self, day: int, month: int, year: int):
        self.setyear(year)
        self.setmonth(month)
        self.setday(day)

    def days(self) -> int:
        """Дни с начала эпохи (1980)"""
        y = self.year_()
        leap = 1 if (y % 4 == 0 and self.month() > 2) else 0
        return self.day() + self.MOFS[self.month() - 1] + y * 365 + ((y + 3) >> 2) + leap

    def weekday(self) -> int:
        """0 = Понедельник, 6 = Воскресенье"""
        return (self.days() + 7) % 7

    def daysinmonth(self) -> int:
        x = self.month()
        return 31 if x == 12 else (self.MOFS[x] - self.MOFS[x - 1])

    @staticmethod
    def dstodate(days: int) -> int:
        """Конвертировать дни в дату"""
        y = int(days / 365.25)
        d = y * 365 + ((y + 3) >> 2)
        while d >= days:
            y -= 1
            d = y * 365 + ((y + 3) >> 2)
        d = days - d

        dt = Date()
        # Обработка високосного года
        if y % 4 == 0:
            if d == Date.MOFS[2] + 1:  # 29 февраля
                dt.setmonth(2)
                dt.setday(29)
                dt.setyear(y + 1980)
                return dt.Date
            elif d > Date.MOFS[2]:
                d -= 1

        # Бинарный поиск месяца
        if d > Date.MOFS[11]:
            k = 11
        else:
            i, j = 0, 11
            while j > i + 1:
                k = (i + j) >> 1
                if d > Date.MOFS[k]:
                    i = k
                else:
                    j = k
            k = i

        dt.setmonth(k + 1)
        dt.setday(d - Date.MOFS[k])
        dt.setyear(y + 1980)
        return dt.Date

    def __iadd__(self, days: int):
        self.Date = self.dstodate(self.days() + days)
        return self

    def __isub__(self, days: int):
        self.Date = self.dstodate(self.days() - days)
        return self

    def __add__(self, days: int):
        result = Date()
        result.Date = self.dstodate(self.days() + days)
        return result

    def __sub__(self, other):
        if isinstance(other, Date):
            return self.days() - other.days()
        return Date.dstodate(self.days() - other)

    def __str__(self):
        return f"{self.day():02d}.{self.month():02d}.{self.year()}"


class Person:
    """Персонаж игрока"""
    def __init__(self):
        self.name = "Player"
        self.status = 0  # 0=User, 1=Point, 2=Node, 3=NC
        self.sysop = 0
        self.modem = 0
        self.comp = 0
        self.hd = 0
        self.mreli = 32767
        self.creli = 32767
        self.hreli = 32767
        self.income = 0
        self.expens = -150
        self.spay = 0  # Оплата за учёбу
        self.money = 300
        self.debt = 0
        self.soft = 0
        self.os = 0
        self.osreq = 0
        self.hdspace = 20 * 1024
        self.virus = 0
        self.ftime = 20 * 60  # Свободное время в минутах
        self.wtime = 0
        self.wdays = 0
        self.sdays = 0
        self.wprof = 0  # Рабочая профессия
        self.sprof = 0  # Профессия обучения
        self.mood = 60
        self.tired = 0
        self.reput = 0
        self.moder = 0
        self.points = 0
        self.friends = 0
        self.antiv = 0  # Нет антивируса по умолчанию (устанавливается при покупке)
        self.wdate = Date()
        self.grad = Date()
        self.tries = 0
        self.army = 2  # 3=призывник, 1=студент, 2=временная_отсрочка, 0=постоянная
        self.intens = 100
        self.mark = 0.0
        self.echo = [0] * 5
        self.skill = [0, 0, 0, 0]  # 0, программирование, железо, торговля

    def reput_(self) -> int:
        """Общая репутация включая навыки"""
        return self.reput + self.skill[1] + self.skill[2] + self.skill[3]


class BBS:
    """Система электронных досок объявлений (BBS)"""
    def __init__(self, name: str = "", bbs_id: int = 0):
        self.name = name
        self.bbs_id = bbs_id  # 0-9 для загрузки .BBS файлов
        self.mxtime = 0  # Макс. время в минутах: -1=twit/забанен, 0=первый раз (будет установлено 20-40мин)
        self.time = 0  # Текущее оставшееся время для этой сессии
        self.U = 0  # Всего загружено KB
        self.D = 0  # Всего скачано KB
        self.soft = 0  # Файлы доступные для скачивания (KB)
        self.modem = 0  # Индекс скорости модема BBS (0-5)
        self.down = 0  # BBS не работает (1) или работает (0)
        self.ech = [0] * 8  # Какие эхо доступны (индексы 2-9 в списке эхо)


class Echo:
    """Базовый класс эхоконференции"""
    def __init__(self, name: str):
        self.name = name
        self.stat = 0  # 0=Не подключено, 1=Подключено, 2=модератор, 80=прочитано с BBS
        self.mark = 0  # 1=авточ��тение, 2=пассивное
        self.msg = 0
        self.newm = 0
        self.new1 = 0
        self.dl = Date()
        self.plus = 0
        self.traf = 20
        self.trafk = 0.4
        self.read = 0
        self.izverg = 1.0  # Враждебность модератора

    def event(self, player: Person) -> str:
        """Обработать события специфичные для эхо"""
        return ""


# Специфичные типы эхо
class NetmailEcho(Echo):
    def __init__(self):
        super().__init__("NETMAIL")
        self.izverg = 0
        self.traf = 0
        self.trafk = 0.7


class LocalEcho(Echo):
    def __init__(self):
        super().__init__("LOCAL.PVT")
        self.izverg = 0
        self.traf = 10
        self.trafk = 0.5


class PointEcho(Echo):
    def __init__(self):
        super().__init__("*POINT")
        self.traf = 15


class ExchEcho(Echo):
    def __init__(self):
        super().__init__("PVT.EXCH.COMPUTER")


class BllogEcho(Echo):
    def __init__(self):
        super().__init__("PVT.EXCH.BLACK.LOG")


class RuanekdotEcho(Echo):
    def __init__(self):
        super().__init__("RU.ANEKDOT")
        self.izverg = 4.0
        self.traf = 70
        self.trafk = 0.5


class JobEcho(Echo):
    def __init__(self):
        super().__init__("*JOB")
        self.izverg = 2.0
        self.traf = 35
        self.trafk = 0.2


class VcoolEcho(Echo):
    def __init__(self):
        super().__init__("VERY.COOL")
        self.izverg = 2.0
        self.traf = 45
        self.trafk = 0.45


class HardwEcho(Echo):
    def __init__(self):
        super().__init__("SU.HARDW")
        self.traf = 100
        self.trafk = 0.4


class SoftwEcho(Echo):
    def __init__(self):
        super().__init__("SU.SOFTW")
        self.traf = 100
        self.trafk = 0.4


class FechoEcho(Echo):
    def __init__(self):
        super().__init__("File echoes")
        self.izverg = 0
        self.traf = 1024
        self.trafk = 0.01


class GameState:
    """Глобальное состояние игры"""
    def __init__(self):
        self.D = Date()  # Текущая дата
        self.SD = Date()  # Дата начала игры
        self.Time = 20 * 60  # Минут в день
        self.Down = 0
        self.City = 0
        self.Style = 0  # 0=только чтение, 1=неактивный, 2=активный, 3=флейм
        self.Stable = 0  # 0=нестабильная, 1=стабильная страна
        self.E = 11  # Количество эхо
        self.maxpnt = 0
        self.auto_ = [0, 0, 0, 0]  # link, долг, ОС, антивирус
        self.player = Person()
        self.echoes: List[Echo] = []
        self.bbses: List[BBS] = []
        self.LastBBS = 0  # Последний вызванный BBS
        self.BBSf = 0  # Флаг "сейчас на BBS"
        self.pending_military_office = False  # Флаг ожидания ответа на повестку
        self.job_offers = {}  # Предложения работы для пользователей

    def init_echoes(self):
        """Инициализировать эхоконференции"""
        # Получаем префикс города
        city_prefix = CITIES[self.City]["prefix"] if self.City < len(CITIES) else "MO."

        self.echoes = [
            NetmailEcho(),
            LocalEcho(),
            PointEcho(),
            ExchEcho(),
            BllogEcho(),
            RuanekdotEcho(),
            JobEcho(),
            VcoolEcho(),
            HardwEcho(),
            SoftwEcho(),
            FechoEcho()
        ]

        # Добавляем префикс города только к эхо со звёздочкой
        # Индексы: 2-*POINT, 6-*JOB
        local_echo_indices = [2, 6]
        for idx in local_echo_indices:
            if idx < len(self.echoes):
                # Убираем * и добавляем префикс города
                base_name = self.echoes[idx].name.lstrip('*')
                self.echoes[idx].name = f"{city_prefix}{base_name}"

    def init_bbses(self):
        """Инициализировать список BBS"""
        names = ["Format complete", "Ctrl-Alt-Del", "Fatal error",
                "Exception 13", "NO CARRIER", "Lamer Hunter",
                "Windows Must Die", "Beer Club", "Mailoman's", "Crazy Gamers"]
        self.bbses = []
        for i, name in enumerate(names):
            bbs = BBS(name, i)
            # Случайное начальное количество софта (в KB)
            bbs.soft = random.randint(5000, 20000)
            # Случайная скорость модема
            bbs.modem = random.randint(0, 5)
            # Шанс 1 из 7 быть отключенным изначально
            bbs.down = 1 if random.randint(0, 6) == 0 else 0
            # Случайные доступные эхо (эхо 2-9, которые являются индексами 2-9 в списке эхо)
            for k in range(8):
                if random.randint(0, 2) != 0:  # Шанс 2 из 3
                    bbs.ech[k] = 1
            self.bbses.append(bbs)


# Constants
STATUS_NAMES = ["User", "Point", "Node", "NC"]
PROF_NAMES = ["---", "Programming", "Hardware", "Trading/Management"]
STYLE_NAMES = ["Read-only", "Inactive", "Active", "Flame"]
MODEM_SPEEDS = [2400, 9600, 14400, 21600, 28800, 33600]
COMPUTERS = ["286", "386DX40", "486DX2/66", "486DX100",
             "Pentium-133", "Pentium-166", "Pentium Pro 200"]
HDD_SIZES = [20, 40, 120, 540, 850, 1200, 2500]
MODEM_PRICES = [5, 50, 100, 180, 240, 350]
COMP_PRICES = [45, 140, 350, 550, 800, 1000, 2300]
HDD_PRICES = [5, 10, 40, 80, 120, 200, 300]
OS_NAMES = ["MSDOS 5.0", "MSDOS+Win'3.11", "Windows 95",
            "Windows NT", "OS/2", "Linux"]
# Информация об ОС: (размер_KB, время_установки_мин, мин_компьютер)
OS_INFO = [
    {"size": 3 * 1024, "itime": 8, "mincomp": 0},
    {"size": 15 * 1024, "itime": 20, "mincomp": 1},
    {"size": 70 * 1024, "itime": 30, "mincomp": 2},
    {"size": 100 * 1024, "itime": 60, "mincomp": 3},
    {"size": 150 * 1024, "itime": 50, "mincomp": 3},
    {"size": 200 * 1024, "itime": 90, "mincomp": 3}
]

CITIES = [
    {"name": "Moscow", "prefix": "MO."},
    {"name": "Saint Petersburg", "prefix": "SPB."},
    {"name": "Vladivostok", "prefix": "VL."},
    {"name": "Dnepropetrovsk", "prefix": "DN."},
    {"name": "Donetsk", "prefix": "DONBASS."},
    {"name": "Yekaterinburg", "prefix": "MU."},
    {"name": "Irkutsk", "prefix": "ESIB."},
    {"name": "Kaluga", "prefix": "KLG."},
    {"name": "Kiev", "prefix": "KIEV."},
    {"name": "Krasnodar", "prefix": "KR."},
    {"name": "Krasnoyarsk", "prefix": "KRS."},
    {"name": "Lugansk", "prefix": "LUG."},
    {"name": "Nizhny Novgorod", "prefix": "NN."},
    {"name": "Novokuznetsk", "prefix": "NKZ."},
    {"name": "Novosibirsk", "prefix": "NSK."},
    {"name": "Perm", "prefix": "PERM."},
    {"name": "Pskov", "prefix": "PSKOV."},
    {"name": "Ryazan", "prefix": "RZ."},
    {"name": "Tomsk", "prefix": "TSK."},
    {"name": "Ufa", "prefix": "UFA."},
    {"name": "Kharkov", "prefix": "KHARKOV."},
    {"name": "Chelyabinsk", "prefix": "CHEL."},
    {"name": "Dzerzhinsk", "prefix": "DZR."}
]


def random_choice(max_val: int) -> int:
    """Случайное число от 0 до max_val-1"""
    return random.randint(0, max_val - 1) if max_val > 0 else 0


def studper(d: Date) -> int:
    """Период обучения: 0=сессия, 1=семестр, 2=каникулы"""
    md = d.month() + d.day() / 100.0
    # Сессия: до 25 января ИЛИ с 1 по 25 июня
    if md < 1.25 or (md >= 6.01 and md < 6.25):
        return 0  # Сессия
    # Семестр: с 1 сентября ИЛИ с 6 февраля до 1 июня
    elif md >= 9.01 or (md >= 2.06 and md < 6.01):
        return 1  # Семестр
    else:
        return 2  # Каникулы
