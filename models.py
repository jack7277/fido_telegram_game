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

    # Сравнение дат (в C++ date==date сравнивает упакованное слово;
    # для корректных дат порядок слов == хронологический порядок)
    def __eq__(self, other):
        if isinstance(other, Date):
            return self.days() == other.days()
        return NotImplemented

    def __ne__(self, other):
        if isinstance(other, Date):
            return self.days() != other.days()
        return NotImplemented

    def __lt__(self, other):
        if isinstance(other, Date):
            return self.days() < other.days()
        return NotImplemented

    def __le__(self, other):
        if isinstance(other, Date):
            return self.days() <= other.days()
        return NotImplemented

    def __gt__(self, other):
        if isinstance(other, Date):
            return self.days() > other.days()
        return NotImplemented

    def __ge__(self, other):
        if isinstance(other, Date):
            return self.days() >= other.days()
        return NotImplemented

    def __hash__(self):
        return hash(self.days())

    def clone(self) -> "Date":
        """Независимая копия даты (в C++ присваивание date копирует слово)"""
        result = Date.__new__(Date)
        result.Date = self.Date
        return result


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
        # "Дата не установлена" — ранняя эпоха (в C++ это нулевое слово даты)
        self.wdate = Date(1, 1, 1980)
        self.grad = Date(1, 1, 1980)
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
        self.dl = Date(1, 1, 1980)  # "не установлена" (в C++ — нулевое слово даты)
        self.plus = 0
        self.traf = 20
        self.trafk = 0.4
        self.read = 0
        self.izverg = 1.0  # Враждебность модератора

    def event(self, lg) -> str:
        """Событие при чтении эхо (C++ echo::event, FIDO.CPP:273 — базовый пустой).
        lg — GameLogic (даёт доступ к chrep/chmood/incsoft/состоянию игры).
        Возвращает строку-сообщение ("" — события не было)."""
        return ""


# Специфичные типы эхо.
# Значения конструкторов — точно по C++ (FIDO.CPP:363-450).
# События event() — точный перенос C++ netmail::event (1328-1341),
# local::event (1343-1351), point::event (1353-1365), ruanekdot (1367-1371),
# job (1373-1377), vcool (1379-1405), fecho (1407-1419), exch (1421-1423),
# bllog (1425-1427), hardw (1429-1431), softw (1433-1435).


class NetmailEcho(Echo):
    def __init__(self):
        super().__init__("NETMAIL")
        self.izverg = 0
        self.traf = 0
        self.trafk = 0.7

    def event(self, lg) -> str:
        """C++ netmail::event: трафик зависит от Style; при read-only (Style=0)
        трафик уходит в 0; настроение ~ трафик; флейм может отнять друга,
        активный стиль — иногда добавить; при высоком навыке — рискованное
        предложение (proposal)."""
        st = lg.state
        p = st.player
        self.traf += lg._rnd0(st.Style * 3) - 2
        if self.traf < 0:
            self.traf = 0
        # C++: traf *= Style/float(1.5+_rnd(Style*2)/4.0) — при Style=0 трафик=0
        self.traf = int(self.traf * st.Style / (1.5 + lg._rnd0(st.Style * 2) / 4.0))
        while self.traf > 0 and lg.calculate_echo_time(0) > 24 * 60:
            self.traf //= 2
        lg.chmood(lg._rnd0(self.traf) >> 2)
        if st.Style == 3:
            # флейм: 1/20 потерять друга
            if random.randint(0, 19) == 0:
                p.friends -= 1
                if p.friends < 0:
                    p.friends = 0
        else:
            # C++: friends += (random(Style+1) && !random(16))
            if st.Style > 0 and lg._rnd0(st.Style + 1) and random.randint(0, 15) == 0:
                p.friends += 1
        # рискованные предложения: 1/10 при навыке > 64*2^k
        for i in (1, 2, 3):
            if lg._rnd0(p.skill[i] >> 6) and random.randint(0, 9) == 0:
                return lg.make_proposal(i)
        return ""


class LocalEcho(Echo):
    def __init__(self):
        super().__init__("LOCAL.PVT")
        self.izverg = 0
        self.traf = 10
        self.trafk = 0.5

    def event(self, lg) -> str:
        """C++ local::event: трафик ~ стиль и статус; для Node+ при
        read-only/флейме трафик падает; настроение ~ трафик/8."""
        st = lg.state
        p = st.player
        self.traf += lg._rnd0(st.Style * 2) + lg._rnd0(5) - 2
        if p.status > 1 and (st.Style == 3 or st.Style == 0):
            self.traf = int(self.traf * (5.0 - st.Style + random.randint(0, 4)) / 10)
        if self.traf < 0:
            self.traf = 0
        # (в оригинале echtime(0) — нетмэйл, фактически no-op; используем своё эхо)
        while self.traf > 0 and lg.calculate_echo_time(1) > 24 * 60:
            self.traf //= 2
        lg.chmood(lg._rnd0(self.traf) >> 3)
        return ""


class PointEcho(Echo):
    def __init__(self):
        super().__init__("*POINT")
        self.traf = 15

    def event(self, lg) -> str:
        """C++ point::event: набор поинтов (1/3), репутация за прирост,
        трафик локалки пропорционален поинтам."""
        st = lg.state
        p = st.player
        if p.points < st.maxpnt and random.randint(0, 2) == 0:
            d = p.points
            p.points += random.randint(0, 3)
            if p.points >= st.maxpnt:
                p.points = st.maxpnt
                st.maxpnt = 0
            lg.chrep((p.points - d) * (4 + random.randint(0, 1)))
            local = st.echoes[1]
            if d:
                local.traf = int(local.traf * p.points / d)
            else:
                local.traf += random.randint(0, 4) * p.points
            return (f"📡 Поинты: +{p.points - d} (всего {p.points})")
        return ""


class ExchEcho(Echo):
    def __init__(self):
        super().__init__("PVT.EXCH.COMPUTER")

    def event(self, lg) -> str:
        """C++ exch::event: 1/8 — коммерческий навык +1."""
        if random.randint(0, 7) == 0:
            lg.state.player.skill[3] += 1
            return "📈 +1 к коммерческому навыку"
        return ""


class BllogEcho(Echo):
    def __init__(self):
        super().__init__("PVT.EXCH.BLACK.LOG")

    def event(self, lg) -> str:
        """C++ bllog::event: 1/8 — коммерческий навык +1."""
        if random.randint(0, 7) == 0:
            lg.state.player.skill[3] += 1
            return "📈 +1 к коммерческому навыку"
        return ""


class RuanekdotEcho(Echo):
    def __init__(self):
        super().__init__("RU.ANEKDOT")
        self.izverg = 4.0
        self.traf = 70
        self.trafk = 0.5

    def event(self, lg) -> str:
        """C++ ruanekdot::event: настроение +0..2."""
        lg.chmood(random.randint(0, 2))
        return ""


class JobEcho(Echo):
    def __init__(self):
        super().__init__("*JOB")
        self.izverg = 2.0
        self.traf = 35
        self.trafk = 0.2

    def event(self, lg) -> str:
        """C++ job::event: joffer() в оригинале закомментирован — событие
        ничего видимого не делает (вакансии — через отдельное меню/команду)."""
        return ""


class VcoolEcho(Echo):
    def __init__(self):
        super().__init__("VERY.COOL")
        self.izverg = 2.0
        self.traf = 45
        self.trafk = 0.45

    def event(self, lg) -> str:
        """C++ vcool::event: 1/20 или репутация<0 — ничего; иначе:
        повышение зарплаты (нужна работа), экономия рабочего времени
        или деньги."""
        st = lg.state
        p = st.player
        if random.randint(0, 19) == 0 or p.reput < 0:
            return ""
        case = random.randint(0, 4)
        if case == 0:
            if not p.wprof:
                return ""
            k = (lg._rnd0(p.reput >> 2) // 10) * 10
            if not k:
                k = 5
            p.income += k
            return f"💡 VERY.COOL: начальник оценил — прибавка ${k}/мес!"
        elif case == 1:
            if p.ftime < 5 * 60:
                k = (random.randint(0, 2) + 1) * 10
                if k < p.wtime - 60:
                    p.ftime += k
                    p.wtime -= k
                    return f"💡 VERY.COOL: экономия {k} мин рабочего времени!"
            return ""
        else:
            k = lg._rnd0(p.reput_() >> 3) + 1
            p.money += k
            return f"💡 VERY.COOL: нашли ${k}!"


class HardwEcho(Echo):
    def __init__(self):
        super().__init__("SU.HARDW")
        self.traf = 100
        self.trafk = 0.4

    def event(self, lg) -> str:
        """C++ hardw::event: 1/3 — железячный навык +1."""
        if random.randint(0, 2) == 0:
            lg.state.player.skill[2] += 1
            return "🔧 +1 к железячному навыку"
        return ""


class SoftwEcho(Echo):
    def __init__(self):
        super().__init__("SU.SOFTW")
        self.traf = 100
        self.trafk = 0.4

    def event(self, lg) -> str:
        """C++ softw::event: 1/3 — программерский навык +1."""
        if random.randint(0, 2) == 0:
            lg.state.player.skill[1] += 1
            return "💻 +1 к программерскому навыку"
        return ""


class FechoEcho(Echo):
    def __init__(self):
        super().__init__("File echoes")
        self.izverg = 0
        self.traf = 1024
        self.trafk = 0.01

    def event(self, lg) -> str:
        """C++ fecho::event: 1/5 — приток софта (32..1054K) с шансом вируса
        и 1/5 — нового антивируса."""
        st = lg.state
        p = st.player
        if random.randint(0, 4) != 0:
            return ""
        l = random.randint(32, 1024 + 31)  # C++: random(1024)+32
        l = lg.incsoft(l)
        if l > 0 and random.randrange(l) < (l >> 5):
            p.virus += 1
        if random.randint(0, 4) == 0:
            p.antiv = st.D.clone()
            lg.chmood(1)
            return f"💾 Файлэха: +{l}K софта и новый антивирус!"
        return f"💾 Файлэха: загружено +{l}K софта"


class GameState:
    """Глобальное состояние игры"""
    def __init__(self):
        # Дефолт — маркер эпохи, реальную дату старта ставит new_game()
        # (раньше тут было Date() = реальные «сегодня», что ломало
        #  проверку конца месяца D.day()==SD.day() вне полной игры)
        self.D = Date(1, 1, 1980)
        self.SD = Date(1, 1, 1980)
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
        self.last_vircheck = Date(1, 1, 1980)  # lstscn: дата последней проверки AV
        self.game_over = None  # None — игра идёт; иначе причина конца
        self.pending_exam = None  # экзамен на статус: {"type": ..., данные}
        # Рисковое предложение из NETMAIL (C++ proposal(), FIDO.CPP:1250):
        # {"i": 1-3, "summ": гонорар, "pay": взнос, "d": дней работы}
        self.pending_proposal = None
        # Ожидание ввода названия эхо (кнопка «➕ Создать эхо», C++ меню 'E'
        # case 3, FIDO.CPP:2779-2798): True — следующее текстовое сообщение
        # становится названием конференции
        self.pending_echo_name = False
        self.worked_today = False  # работа уже выполнена сегодня (C++ worktime
        # выполняется автоматически каждый день; кнопка «Работа» — адаптация)
        # Статистика для финального текста (C++ final(), FIDO.CPP:872-889):
        # на геймплей не влияет — только концовки NC-победы и спец-предложений
        self.pluses = 0       # C++ pluses: [+] от модераторов за игру
        self.new_modems = 0   # C++ newm: сменено модемов
        self.new_comps = 0    # C++ newc: сменено компьютеров
        self.new_hds = 0      # C++ newh: сменено HDD (в C++ мёртвый счётчик —
        # только инкремент в buyhd, в текст final() не попадает)
        self.alltime = 0      # C++ alltime: чистое время на почту/BBS/чтение (мин)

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
    {"name": "Nizhny Tagil", "prefix": "NT."},  # C++: {"Нижний Тагил","NT."}
    {"name": "Novokuznetsk", "prefix": "NKZ."},
    {"name": "Novosibirsk", "prefix": "NSK."},
    {"name": "Perm", "prefix": "PERM."},
    {"name": "Pskov", "prefix": "PSKOV."},
    {"name": "Ryazan", "prefix": "RZ."},
    {"name": "Tomsk", "prefix": "TSK."},
    {"name": "Ufa", "prefix": "UFA."},
    {"name": "Kharkov", "prefix": "KHARKOV."},
    {"name": "Chelyabinsk", "prefix": "CHEL."}
]
# 22 города — точно по C++ cities[] (FIDO.CPP:131-173). Поля C++ frnds/fr
# нигде не используются (мёртвые) — не перенесены.


# Банк вопросов экзамена "User -> Point" (C++ qstns[], FIDO.CPP:202-230).
# Формат: (вопрос, [3 варианта], индекс правильного)
POINT_EXAM_QUESTIONS = [
    ("Каково время ZMH зоны 2?",
     ["2:30 - 3:30 UTC", "3:30 - 4:30 UTC", "5:30-6:30 московского времени"], 0),
    ("Что обязан делать нод?",
     ["Набирать поинтов", "Поддерживать ZMH", "Раздавать файлэхи"], 1),
    ("Что означают цифры 5020 в адресе 2:5020/1402?",
     ["Номер зоны", "Номер статьи УК", "Номер сети"], 2),
    ("Вправе ли нод просматривать нетмэйл, идущий\nчерез его узел?",
     ["Да", "Нет", "Не только просматривать, но и изменять"], 0),
    ("Для чего предназначен ZMH?",
     ["Для работы ББС", "Для пересылки нетмэйла", "Для отдыха сисопа"], 1),
    ("Какова плата за подключение к ФИДО?",
     ["$50", "3 бутылки пива", "Подключение бесплатное"], 2),
    ("Кто осуществляет управление сетью?",
     ["Координатор", "Администратор", "Модератор"], 0),
    ("Каким образом получает должность Координатор\nЗоны?",
     ["Жеребьевкой", "Голосованием", "По наследству"], 1),
    ("При возникновении конфликта с другим сисопом\nпервым делом надо:",
     ["Подать жалобу сетевому координатору", "Подать в суд",
      "Попытаться решить конфликт нетмэйлом"], 2),
]

# Чек-лист "требования нода" для экзамена "Point -> Node" (C++ ndreq[],
# FIDO.CPP:237-259). Формат: (пункт, обязательно ли указать).
NODE_CHECKLIST = [
    ("Ваше имя", True),
    ("Возраст", False),
    ("Пол", False),
    ("Семейное положение", False),
    ("Город и страна, где расположена стация", True),
    ("Домашний адрес", False),
    ("Номер голосового телефона", True),
    ("Место работы", False),
    ("Годовой доход", False),
    ("Образование", False),
    ("Номер модемного телефона", True),
    ("Название вашей станции", True),
    ("Ваш компьютер", False),
    ("Ваш модем", True),
    ("Стаж работы с компьютером", False),
    ("Время работы вашей станции", True),
    ("Национальность", False),
    ("Партийная принадлежность", False),
    ("BPS вашего модема", True),
    ("Каким мэйлером пользуетесь", True),
    ("Привлекались ли к уголовной ответственности", False),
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
