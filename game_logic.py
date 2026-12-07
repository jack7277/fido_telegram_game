"""
Game logic for FIDO simulator
Converted from C++ to Python 3
"""
import random
from typing import List, Tuple, Optional
from loguru import logger
from models import (Person, GameState, Echo, BBS, Date, STATUS_NAMES,
                    PROF_NAMES, MODEM_SPEEDS, COMPUTERS, HDD_SIZES,
                    MODEM_PRICES, COMP_PRICES, HDD_PRICES, OS_INFO, OS_NAMES,
                    POINT_EXAM_QUESTIONS, NODE_CHECKLIST,
                    studper, random_choice)


class GameLogic:
    """Main game logic controller"""

    def __init__(self, state: GameState):
        self.state = state

    # ------------------------------------------------------------------
    # Базовые механизмы из оригинала (FIDO.CPP)
    # ------------------------------------------------------------------

    @staticmethod
    def _rnd0(x) -> int:
        """C++ _rnd(x) (FIDO.CPP:21): ((dword)rand()*x)/(RAND_MAX+1) —
        0..ceil(x)-1 для x>0, иначе 0."""
        import math
        n = int(math.ceil(x)) if x and x > 0 else 0
        return random.randrange(n) if n > 0 else 0

    @staticmethod
    def lrandom(x: int) -> int:
        """C++ lrandom(x) (FIDO.CPP:22): большое число по модулю x — 0..x-1."""
        return random.randrange(int(x)) if x and x > 0 else 0

    def _signed_rnd(self, x: int) -> int:
        """C++ random_(x) (FIDO.CPP:24): x<0 ? -_rnd(-x) : _rnd(x)."""
        if x < 0:
            return -self._rnd0(-x)
        return self._rnd0(x)

    @staticmethod
    def _plural(n: int, one: str, few: str, many: str) -> str:
        """Русские склонения (аналог C++ end(x, end2))."""
        n = abs(int(n))
        if 11 <= n % 100 <= 14:
            return many
        if n % 10 == 1:
            return one
        if n % 10 in (2, 3, 4):
            return few
        return many

    def _final_stats(self) -> str:
        """Финальная статистика (C++ final(), FIDO.CPP:872-889, текст 875-877):
        «За это время вы потратили на почту %d сут. %d ч. %d мин. чистого
        времени, получили %d плюс(ов) в конференциях, сменили %d модем(ов)
        и %d компьютер(ов).» — показывается только в концовках NC-победы
        и спец-предложений (вызовы final(): 1196/1201/2898)."""
        st = self.state
        days = st.D - st.SD
        at = st.alltime
        return (f"\n\nЗа это время вы потратили\n"
                f"на почту {at // (24 * 60)} сут. {at % (24 * 60) // 60} ч. "
                f"{at % 60} мин. чистого времени, "
                f"получили {st.pluses} "
                f"{self._plural(st.pluses, 'плюс', 'плюса', 'плюсов')} "
                f"в конференциях, сменили {st.new_modems} "
                f"{self._plural(st.new_modems, 'модем', 'модема', 'модемов')} "
                f"и {st.new_comps} "
                f"{self._plural(st.new_comps, 'компьютер', 'компьютера', 'компьютеров')}.")

    def _game_over_message(self) -> str:
        """Сообщение о конце игры по state.game_over."""
        reasons = {
            "depression": "💀 КОНЕЦ ИГРЫ: Депрессия сломила вас...\n"
                          "Вы умерли, не пережив все эти невзгоды.",
            "reput": "💀 КОНЕЦ ИГРЫ: Вы потеряли лицо в сети...\n"
                     "Репутация упала слишком низко, и сеть вас отвергла.",
            "collectors": "💀 КОНЕЦ ИГРЫ: Коллекторы добрались до вас...",
            "ruined": "💀 КОНЕЦ ИГРЫ: Выбили из колеи — и всё...\n"
                      "Продать все/modem не помогло.",
            "army": "🪖 ИГРА ОКОНЧЕНА: Вас забрали в армию.",
            "victory": "🏆 ПОБЕДА! Вы стали NC — Network Coordinator!\n"
                       "Поздравляем, вы прошли путь от юзера до координатора!",
            "special_usa": "🌟 КОНЕЦ ИГРЫ: Вы уехали на работу в знаменитую "
                           "фирму в США ($5000/мес). FIN!",
            "special_shop": "🌟 КОНЕЦ ИГРЫ: Вы открыли собственную фирму "
                            "и стали бизнесменом. FIN!",
        }
        msg = reasons.get(self.state.game_over,
                          f"💀 КОНЕЦ ИГРЫ: {self.state.game_over}")
        # C++ final() со статистикой — только для NC-победы и спец-предложений
        if self.state.game_over in ("victory", "special_usa", "special_shop"):
            msg += self._final_stats()
        return msg

    def chmood(self, dm) -> None:
        """Изменение настроения (C++ chmood(), FIDO.CPP:1057-1067):
        настроение < 0 — конец игры; > 150 — обрезается."""
        p = self.state.player
        p.mood += int(dm)
        if p.mood < 0:
            self.state.game_over = "depression"
            p.mood = 0
        elif p.mood > 150:
            p.mood = 150

    def chrep(self, dr: int, chrp: bool = True) -> None:
        """Изменение репутации с понижением статуса (C++ chrep(), FIDO.CPP:1069-1103):
        потолок 1024; Node < 128 → Point (поинты обнуляются);
        Point < 32 → User (отключение эхо); User < -8 — конец игры."""
        p = self.state.player
        st = self.state
        p.reput += dr
        if p.reput > 1024:
            p.reput = 1024
        elif dr < 0:
            if p.status == 2 and p.reput < 128:
                if chrp:
                    p.status = 1
                    p.points = 0
                    st.maxpnt = 0
                else:
                    p.reput = 128
            elif p.status == 1 and p.reput < 32:
                if chrp:
                    p.status = 0
                    # C++: все эхо отключаются, пользовательские — удаляются
                    for e in st.echoes:
                        e.stat = 0
                    if len(st.echoes) > 11:
                        del st.echoes[11:]
                    p.moder = 0
                else:
                    p.reput = 32
            elif p.status == 0 and p.reput < -8:
                if chrp:
                    st.game_over = "reput"
                else:
                    p.reput = -8

    def incsoft(self, ds: int, chrp: bool = True) -> int:
        """Изменение количества софта с репутацией (C++ incsoft(), FIDO.CPP:1105-1112):
        ограничение hdspace; репутация ~ ds*status/512.
        (В C++ soft — dword (беззнаковый); здесь защитный пол 0.)"""
        p = self.state.player
        os_size = OS_INFO[p.os]["size"] if 0 <= p.os < len(OS_INFO) else 0
        if p.soft + os_size + ds > p.hdspace:
            ds = p.hdspace - p.soft - os_size
        if p.soft + ds < 0:
            ds = -p.soft
        if not ds:
            return 0
        self.chrep(int(self._signed_rnd(ds * p.status // 512) / 2), chrp)
        p.soft += ds
        return ds

    def _replace_equipment(self, kind: str) -> str:
        """Замена сломанной техники (C++ buycomp/buymodem/buyhd, FIDO.CPP:1894-1994).
        Адаптация бота: вместо меню выбора — сразу покупается самая дешёвая
        доступная модель. Цена ~ база * скидка за торговый навык * надёжность
        (формула C++); trade-in сломанной техники = 0."""
        p = self.state.player
        if kind == "computer":
            prices, attr, reli_attr = COMP_PRICES, "comp", "creli"
            names = COMPUTERS
        elif kind == "modem":
            prices, attr, reli_attr = MODEM_PRICES, "modem", "mreli"
            names = [f"{s} bps" for s in MODEM_SPEEDS]
        else:
            prices, attr, reli_attr = HDD_PRICES, "hd", "hreli"
            names = [f"{s}MB" for s in HDD_SIZES]
        disc = 0.8 if p.skill[3] > 640 else (1.2 - p.skill[3] / 1600.0)
        best = None
        for i in range(len(prices)):
            if prices[i] <= p.money:
                reli = 24576 + random.randint(0, 8191)
                price = int(prices[i] * disc * reli / (24576 + random.randint(0, 8191)))
                if price <= p.money and (best is None or price < best[1]):
                    best = (i, price, reli)
        if best is None:
            # Адаптация бота: в C++ меню покупки ПРИНУДИТЕЛЬНО (сломанную
            # технику всегда заменяют). Здесь — если не на что купить,
            # reli сбрасывается к «свежему», чтобы авария не повторялась
            # ежедневно на сломанной технике.
            setattr(p, reli_attr, 32767)
            return "Не на что купить замену — техника остаётся сломанной"
        i, price, reli = best
        p.money -= price
        setattr(p, attr, i)
        setattr(p, reli_attr, reli)
        # C++ 1936/1992/2050: buycomp/buymodem/buyhd инкрементируют счётчики
        # смен техники (статистика для финального текста final())
        st = self.state
        if kind == "computer":
            st.new_comps += 1
        elif kind == "modem":
            st.new_modems += 1
        else:
            st.new_hds += 1
        # C++ buycomp: если ОС не подходит новому компу — сброс на MSDOS
        if kind == "computer" and OS_INFO[p.os]["mincomp"] > p.comp:
            p.os = 0
            if p.osreq:
                p.wdate = self.state.D + 6
        return f"Куплена замена: {names[i]} за ${price}"

    def wear(self, reli_attr: str) -> bool:
        """Проверка износа оборудования (C++ wear(), FIDO.CPP:1678-1682):
        надёжность *= 0.9992; поломка при rand()>reli и редком броске
        (шанс зависит от прочтения SU.HARDW и железячного навыка)."""
        p = self.state.player
        reli = int(getattr(p, reli_attr) * 0.9992)
        setattr(p, reli_attr, reli)
        guard = 4 + (4 if self.state.echoes[8].read else 0) + (p.skill[2] >> 4)
        return (random.randint(0, 32767) > reli and self._rnd0(guard) == 0)

    def readres(self, k: int) -> None:
        """Репутация/настроение за чтение (C++ readres(), FIDO.CPP:1762-1768).
        k = (всего сообщений / 40) % 20 за сеанс чтения."""
        st = self.state
        p = st.player
        if st.Style == 3:
            self.chrep((random.randint(0, 4) - 3) * k)
            self.chmood(random.randint(0, 5) - 1)
        elif st.Style == 2:
            self.chrep(self.lrandom(k + p.moder * 2))
            self.chmood(self._rnd0(k >> 1))
        elif st.Style == 1:
            if k:
                self.chrep(self._rnd0(p.moder + 2))
                self.chmood(self._rnd0(2))

    def newinfo(self, echo_idx: int) -> bool:
        """C++ #define newinfo(i) (FIDO.CPP:1182): read > random(100) —
        «свежие» чтения эхо."""
        return self.state.echoes[echo_idx].read > random.randint(0, 99)

    def chktrf(self, traf: int) -> bool:
        """C++ chktrf (FIDO.CPP:1691-1695): можно ли прочитать такой трафик
        за 30 минут на своём модеме?"""
        p = self.state.player
        bps = MODEM_SPEEDS[p.modem] if 0 <= p.modem < len(MODEM_SPEEDS) else 2400
        return not (traf * 1024 / (bps / 10) / 60 > 30)

    def echtime1(self, echo) -> int:
        """C++ echtime1(i,n) (FIDO.CPP:335-339): время чтения n сообщений
        (n = echo.newm)."""
        return self.echtime1_echo(echo, echo.newm)

    def new_game(self, player_name: str, city_idx: int = 0, stable: bool = True,
                 month: int = 1, prof: int = 0):
        """Start a new game.
        month — стартовый месяц (1-12, C++ меню "Месяц");
        prof — стартовая профессия 1-3 (C++ main: навык=10 + бонус:
        1=программист софт 2048K, 2=железячник компьютер 386DX40, 3=торговец $400)."""
        try:
            logger.info(f"Creating new game for {player_name}, city={city_idx}, stable={stable}")
            self.state.player.name = player_name
            self.state.City = city_idx
            self.state.Stable = 1 if stable else 0
            month = max(1, min(12, month))
            self.state.D = Date(1, month, 1990)
            self.state.SD = Date(1, month, 1990)
            self.state.Time = 20 * 60
            # Стартовые бонусы профессии (C++ FIDO.CPP:2620-2626)
            if prof in (1, 2, 3):
                p = self.state.player
                p.skill[prof] = 10
                if prof == 1:
                    p.soft = 2048
                elif prof == 2:
                    p.comp = 1
                elif prof == 3:
                    p.money = 400
            self.state.init_echoes()
            self.state.init_bbses()
            logger.success(f"New game created for {player_name}")
        except Exception as e:
            logger.exception(f"Error creating new game: {e}")
            raise

    def get_status_info(self) -> str:
        """Получить информацию о статусе игрока"""
        p = self.state.player
        lines = [
            f"👤 Имя: {p.name}",
            f"📅 Дата: {self.state.D}",
            f"⏰ Осталось времени: {self.state.Time // 60}ч {self.state.Time % 60}м",
            f"",
            f"🎖 Статус: {STATUS_NAMES[p.status]}",
            f"💰 Деньги: ${p.money}",
            f"💳 Долг: ${p.debt}" if p.debt > 0 else "",
            f"😊 Настроение: {p.mood}% {'😢' if p.mood < 30 else '😊' if p.mood < 70 else '😁'}",
            f"⭐ Репутация: {p.reput}",
            f"",
            f"💻 Компьютер: {COMPUTERS[p.comp] if 0 <= p.comp < len(COMPUTERS) else 'Сломан'}",
            f"📞 Модем: {MODEM_SPEEDS[p.modem]} bps" if 0 <= p.modem < len(MODEM_SPEEDS) else "Сломан",
            f"💾 HDD: {HDD_SIZES[p.hd]}MB" if 0 <= p.hd < len(HDD_SIZES) else "Нет",
            f"📦 Софт: {p.soft}KB / {p.hdspace}KB",
            f"",
            f"👥 Друзья: {p.friends}",
            f"📍 Поинты: {p.points}" if p.status >= 2 else "",
            f"",
            f"{self.get_study_info()}" if p.sprof else "",
        ]
        return "\n".join([line for line in lines if line])

    def get_work_info(self) -> str:
        """Получить информацию о работе"""
        p = self.state.player
        if p.wprof == 0:
            return "❌ Не работаете"
        return f"💼 Работа: {PROF_NAMES[p.wprof]}\n💵 Доход: ${p.income}/месяц\n📆 Отработано дней: {p.wdays}"

    def get_echo_list(self) -> List[Tuple[str, str, bool]]:
        """Get list of echoes with status"""
        result = []
        for echo in self.state.echoes:
            status_icon = "✅" if echo.stat > 0 else "⭕"
            unread = f" ({echo.newm} new)" if echo.newm > 0 else ""
            result.append((echo.name, f"{status_icon}{unread}", echo.stat > 0))
        return result

    STYLE_NAMES = ["Только чтение", "Пассивный", "Активный", "Флейм"]

    def set_style(self, style: int) -> str:
        """Стиль чтения эхо (C++ меню 'E' case 4, FIDO_decoded:2801-2802):
        0=Только чтение, 1=Пассивный, 2=Активный, 3=Флейм.
         Меню E в C++ доступно со статуса Point — здесь тот же гейт.
        Style влияет на время чтения (echtime1), трафик, [+] и readres."""
        if self.state.game_over:
            return self._game_over_message()
        if self.state.player.status < 1:
            return ("❌ Настройка стиля чтения доступна со статуса Point\n"
                    "(Юзер читает эхо через BBS)")
        style = max(0, min(3, style))
        self.state.Style = style
        return f"✉️ Стиль чтения: {self.STYLE_NAMES[style]}"

    def read_echo(self, echo_idx: int, one: bool = False) -> str:
        """Чтение эхоконференции (C++ echread, FIDO.CPP:1770-1892).
        Time = echtime1(newm) — пропорционально числу сообщений; если времени
        не хватает — частичное чтение (коэффициент rd); после чтения —
        событие эха с вероятностью rd; в конце сеанса — readres(k),
        где k = (всего прочитанных сообщений / 40) % 20.
        one=True — «прочитать 1 сообщение» (C++ клавиша '->', 1862-1869:
        t=echtime1(idx,1); j=1; rd=1/new1).
        Адаптация бота: один вызов = одно эхо (в C++ — сеанс по списку эхо;
        readres при этом считается по суммарному трафику сеанса)."""
        if self.state.game_over:
            return self._game_over_message()
        if echo_idx < 0 or echo_idx >= len(self.state.echoes):
            return "❌ Неверная эхоконференция"

        st = self.state
        echo = st.echoes[echo_idx]
        if echo.stat == 0:
            return f"❌ Вы не подключены к {echo.name}"
        if echo.mark & 2:
            return f"⏭ {echo.name}: пассивное чтение (passthru) — пропускается"
        if echo.newm <= 0:
            return f"📭 {echo.name}: новых сообщений нет"
        if st.Time < 2:
            return "❌ Недостаточно времени"

        if one:
            # C++ 1865-1869: t = echtime1(idx, 1); если t >= Time — ничего;
            # Time -= t; j = 1; rd = 1.0/new1
            t = self.echtime1_echo(echo, 1)
            if t >= st.Time:
                return "❌ Недостаточно времени на одно сообщение"
            st.Time -= t
            st.alltime += t  # C++ 1867: alltime += t
            j = 1
            rd = 1.0 / echo.new1 if echo.new1 else 1.0
        else:
            # C++ rd1 (1826-1831): Time -= echtime1(newm); частичное чтение
            t = self.echtime1(echo)
            if t <= 0:
                return f"📭 {echo.name}: нечего читать"
            st.Time -= t
            if st.Time <= 0:
                rd = (t + st.Time - 1) / t  # C++: rd=(t+Time-1)/t, Time=1
                st.Time = 1
                # C++ 1830: alltime += Time-1 — при частичном чтении Time=1,
                # т.е. в alltime добавляется 0 (особенность оригинала)
            else:
                rd = 1.0
                st.alltime += t  # C++ 1830: alltime += t
            j = int(echo.newm * rd)  # C++: j = newm*rd
            if j <= 0:
                return "❌ Не хватило времени даже на одно сообщение"

        # C++ mesread (FIDO.CPP:1832-1846)
        echo.newm -= j
        if echo.new1 > 0:
            # C++: if ((read += 100.0*j/new1) > 100) read = 100
            echo.read = min(100, int(echo.read + 100.0 * j / echo.new1))
        if echo_idx > 1:
            # C++: traf += int(_rnd(Style*2)+_rnd(5)-2)*rd
            echo.traf += int((self._rnd0(st.Style * 2) + self._rnd0(5) - 2) * rd)
        # C++ 1843: if (random(100) < rd*100 && event()) — сравнение с float
        event_msg = ""
        if random.randint(0, 99) < rd * 100:
            event_msg = echo.event(self)
        # C++ 1844-1846: модерируемое эхо при Style 0/3 — трафик падает
        if echo.stat == 2 and (st.Style == 3 or st.Style == 0):
            echo.traf = int(echo.traf * (5.0 - st.Style + random.randint(0, 4)) / 10)

        # C++ 1884-1887: if (traf) { k = traf/40 % 20; readres(k); }
        # — readres вызывается даже при k=0 (Style2/3 дают эффект и при 0).
        # Адаптация: в боте один вызов = одно эхо, traf сеанса = j.
        if j:
            self.readres((j // 40) % 20)

        result = (f"📖 Читаете {echo.name}...\n"
                  f"⏱ Потрачено времени: {t}мин\n"
                  f"📰 Прочитано сообщений: {j}"
                  + (f" (из {echo.newm + j}, время не позволило дочитать)" if rd < 1.0 else ""))
        if event_msg:
            result += "\n" + event_msg
        return result

    def echtime1_echo(self, echo, n: int) -> int:
        """C++ echtime1(i,n) с явным числом сообщений n (для чтения 1 шт.)."""
        p = self.state.player
        statf = 1 if echo.stat > 2 else echo.stat
        compf = 11.0 - p.comp / 1.5
        osf = 1.0 if p.os > 0 else 1.3
        t = round(n * 2 * echo.trafk * (self.state.Style + 1) *
                  statf * compf * osf / 10.0)
        if not t and n:
            t = 1
        return int(t)

    def calculate_echo_time(self, echo_idx: int) -> int:
        """Calculate time to read echo"""
        echo = self.state.echoes[echo_idx]
        p = self.state.player
        comp_factor = 11.0 - p.comp / 1.5
        os_factor = 1.0 if p.os > 0 else 1.3
        stat_factor = 1 if echo.stat > 2 else echo.stat
        time = (echo.traf * echo.trafk * (self.state.Style + 1) * stat_factor *
                comp_factor * os_factor / 10.0)
        return max(1, round(time))

    def work(self, auto: bool = False) -> str:
        """Работать в течение дня.
        C++ worktime (FIDO.CPP:2108-2145) выполняется АВТОМАТИЧЕСКИ каждый
        день (occup-расписание); в боте есть и кнопка «Работа».
        auto=True — вызов из end_day (без проверки «уже отработано»)."""
        p = self.state.player
        if p.wprof == 0:
            # Получаем префикс города для отображения в сообщении
            from models import CITIES
            city_prefix = CITIES[self.state.City]["prefix"] if self.state.City < len(CITIES) else "MO."
            return f"❌ У вас нет работы. Проверьте эхо {city_prefix}JOB для поиска вакансий."

        if not auto and getattr(self.state, "worked_today", False):
            return (f"💼 Вы уже отработали сегодня.\n"
                    f"📊 Зарплата: ${p.income}/мес, отработано дней: {p.wdays}\n"
                    f"💵 Выплата — в конце месяца")

        if self.state.Time < 60:
            return "❌ Недостаточно времени для работы (минимум 1 час)"

        # Проверка выходного дня.
        # C++ worktime (FIDO.CPP:2113): работает только при D.weekday()<5 (Пн-Пт)
        weekday = self.state.D.weekday()
        if weekday == 6:
            return "😴 Сегодня воскресенье, выходной!"
        if weekday == 5:
            return "😴 Сегодня суббота, выходной!"

        # Работа выполнена (кнопка или авто-вызов из end_day)
        self.state.worked_today = True

        # === C++ worktime (FIDO.CPP:2108-2145), всё под гейтом weekday<5 ===
        # wdays++ выполняется в end_day (каждый день трудоустройства, 2112)
        time_before = self.state.Time  # C++ проверяет "Time>wtime" ДО вычета

        # Рост навыка (C++ 2114-2122):
        # если Time>wtime и _rnd(wtime/90), то
        # d = _rnd(wtime/120) - _rnd(tired>>2)/2 (float); skill += d (усечение);
        # 1/20 — премия/понижение зарплаты _rnd(income/20)+5
        skill_msg = ""
        if (time_before > p.wtime and p.wtime > 0
                and self._rnd0(p.wtime / 90)):
            d = self._rnd0(p.wtime / 120) - self._rnd0(int(p.tired) >> 2) / 2
            if d:
                p.skill[p.wprof] += int(d)
                if random.randint(0, 19) == 0:
                    delta = self._rnd0(p.income / 20) + 5
                    if d > 0:
                        p.income += delta
                        skill_msg = f"\n💰 Начальник оценил — прибавка к зарплате +${delta}!"
                    else:
                        # C++ 2120 в обеих ветках делает income+=d (явная
                        # ошибка оригинала); по смыслу сообщения — понижение
                        p.income = max(0, p.income - delta)
                        skill_msg = f"\n⚠️ Зарплата понижена на ${delta}!"

        # Часы и усталость (C++ 2123-2125):
        # t = min(wtime, Time-1); tired += _rnd(t/30) + (t>8*60 ? t/30-12 : 0);
        # Time -= wtime (МОЖЕТ уйти в минус -> штраф/увольнение)
        t = min(p.wtime, self.state.Time - 1)
        p.tired += self._rnd0(t / 30)
        if t > 8 * 60:
            p.tired += int(t / 30 - 12)
        self.state.Time -= p.wtime

        # Штраф за недоработку (C++ 2126-2142)
        if self.state.Time < 0:
            if self._rnd0(-self.state.Time) > 30:
                # Серьёзное нарушение: d = Time/2/wtime*income (<0)
                penalty = self.state.Time / 2 / p.wtime * p.income
                if penalty < -50 or p.income + penalty < 50:
                    # Увольнение (C++ 2131-2134 -> fire())
                    old_job = PROF_NAMES[p.wprof]
                    self.fire()
                    self.state.Time = 1
                    return (f"🔥 Вы уделили недостаточно внимания работе!"
                            f"  Вы уволены с работы {old_job}!")
                else:
                    # Штраф (C++ 2136-2137: income += d, усечение)
                    p.income += int(penalty)
            self.state.Time = 1

        # Усталость
        fatigue_msg = ""
        if p.tired > 50:
            fatigue_msg = "\n😴 Вы устали, эффективность работы снизилась"

        return (f"💼 Отработано {p.wtime // 60}ч {p.wtime % 60}м\n"
                f"📊 Всего отработано дней: {p.wdays}\n"
                f"💵 Зарплата выплачивается в конце месяца"
                f"{skill_msg}{fatigue_msg}")

    def fire(self) -> str:
        """Увольнение с работы (C++ fire(), FIDO.CPP:1160-1166):
        chrep(-random(10)-5), навык -15, настроение -15-_rnd(income/wtime/8),
        ftime += wtime, сброс работы."""
        p = self.state.player
        if p.wprof == 0:
            return ""
        self.chrep(-random.randint(5, 14))  # chrep(-random(10)-5)
        p.skill[p.wprof] = max(0, p.skill[p.wprof] - 15)
        if p.wtime > 0:
            mood_loss = 15 + self._rnd0(p.income / (p.wtime / 60.0) / 8)
        else:
            mood_loss = 15
        self.chmood(-mood_loss)
        p.ftime += p.wtime
        p.wtime = 0
        p.wdays = 0
        p.income = 0
        p.wprof = 0
        p.osreq = 0
        # C++ fire() НЕ сбрасывает wdate (сбросит newjob при трудоустройстве)
        return f"🔥 Вы уволены. Настроение: -{mood_loss}, репутация потеряна"

    def sleep(self, hours: int) -> str:
        """Спать указанное количество часов"""
        p = self.state.player
        minutes = hours * 60

        if minutes > self.state.Time:
            return "❌ Недостаточно времени"

        self.state.Time -= minutes

        # Снижение усталости
        if hours >= 6:
            p.tired = max(0, p.tired - 20)
            msg = "😴 Вы хорошо выспались! Усталость снижена."
        elif hours >= 4:
            p.tired = max(0, p.tired - 10)
            msg = "😴 Вы немного отдохнули."
        else:
            msg = "😴 Короткий сон..."

        # Улучшение настроения
        if hours >= 6:
            p.mood = min(150, p.mood + 5)

        return msg

    def entertainment(self, position: int = 1) -> str:
        """Развлечение (C++ joytime(), FIDO.CPP:2188-2200).
        C++: деньги тратятся не напрямую, а через рост расходов (expens =
        -150 - 150/i, где i — место развлечения в распорядке, 1..3);
        время t = (_rnd(8)+1)/(i+1)*60 минут; настроение += _rnd(8-i)*r,
        где r — множитель нехватки времени; если развлечение ПОСЛЕДНЕЕ
        в расписании — эффекта ноль.
        Адаптация бота: расписания нет — место задаётся параметром
        (по умолчанию 1: второе из четырёх)."""
        if self.state.game_over:
            return self._game_over_message()
        p = self.state.player
        st = self.state

        idx = max(0, min(3, position))  # 0..3 — место в списке занятий
        if idx == 3:
            return "😕 Развлечение в самом конце распорядка — без толку..."
        i = idx + 1  # 1..3 (C++: i++ после проверки последнего места)

        p.expens = -150 - 150 // i  # C++: expens=-150; expens-=150/i
        t = ((self._rnd0(8) + 1) // (i + 1)) * 60
        if t > st.Time:
            r = st.Time / t if t else 1.0
        else:
            r = 1.0
        mood_gain = int(self._rnd0(8 - i) * r)
        self.chmood(mood_gain)
        st.Time -= min(st.Time - 1, t)

        activities = ["кино", "игры", "музыка", "чтение"]
        activity = random.choice(activities)
        return (f"🎮 Развлечение ({activity}, {t} мин): настроение +{mood_gain}\n"
                f"💸 Расходы выросли до ${-p.expens}/мес")

    def end_day(self) -> str:
        """End current day and start new one"""
        try:
            logger.info(f"Ending day for player {self.state.player.name}, current day: {self.state.D}")
            p = self.state.player
            events = []

            if self.state.game_over:
                return self._game_over_message()

            # Ежедневные расходы (C++ newday, FIDO.CPP:2305: money += round(expens/30))
            daily_cost = round(p.expens / 30.0)
            p.money += daily_cost
            events.append(f"💸 Ежедневные расходы: ${abs(daily_cost)}")

            # Проверка долга (механика Python: money<0 -> в долг;
            # в C++ нехватка денег обрабатывается продажей оборудования
            # в конце месяца — см. блок "конец месяца")
            if p.money < 0:
                p.debt += abs(p.money)
                p.money = 0
                events.append(f"⚠️ Вы в долгах: ${p.debt}")

            # (Study выполняется после смены дня — как C++ studtime в occup[],
            #  FIDO.CPP:2375-2378; см. блок «Сессия и учёба» ниже)

            # 1. Обработка усталости от недосыпа (ПЕРЕД сменой дня).
            # C++ mailtime (FIDO.CPP:2284): tired += (6*60-Time)/60
            if self.state.Time < 6 * 60:
                tiredness_increase = (6 * 60 - self.state.Time) / 60
                p.tired += tiredness_increase

            # Снижение усталости от отдыха (C++ newday, FIDO.CPP:2295-2296:
            # if ((tired -= Time/30*4) <= 0) tired=0; else chmood(-tired%50))
            p.tired -= self.state.Time / 30.0 * 4
            if p.tired <= 0:
                p.tired = 0
            else:
                mood_loss = int(p.tired) % 50
                if mood_loss > 0:
                    self.chmood(-mood_loss)
                    events.append(f"😫 Настроение упало из-за усталости (-{mood_loss})")

            # 2. Переход на новый день
            self.state.D += 1
            self.state.Time = 20 * 60
            self.state.worked_today = False  # новый день — работа ещё не была

            # 3. Проверка пересыпания (если усталость > 32)
            if p.tired > 32:
                # Время сна: от 8 до 11 часов + 10-55 минут
                sleep_time = (8 + random.randint(0, 3)) * 60 + 10 + random.randint(0, 9) * 5
                sleep_hours = sleep_time // 60
                sleep_minutes = sleep_time % 60

                # Вычитаем время сна из доступного времени
                self.state.Time -= sleep_time

                # Снижаем усталость
                p.tired -= sleep_time * 4 / 30.0
                if p.tired < 0:
                    p.tired = 0

                events.append(f"😴 Вы проспали {sleep_hours} часов {sleep_minutes} минут!")

            # === Ежедневные события нового дня (C++ newday) ===

            # Новый год: 1 января — снятие всех TWIT-банов, Down++, +настроение, tries=0
            if self.state.D.month() == 1 and self.state.D.day() == 1:
                for bbs in self.state.bbses:
                    if bbs.mxtime == -1:
                        bbs.mxtime = 0
                self.state.Down += 1
                p.mood += random.randint(0, 9)
                p.tries = 0
                events.append("🎉 С Новым годом! All TWIT-баны на BBS сняты!")

            # Деградация навыка: 1 из 20 дней случайный «чужой» навык теряет 1 пункт
            # (C++ newday, FIDO.CPP:2306-2309)
            if random.randint(0, 19) == 0:
                candidates = [i for i in (1, 2, 3) if i != p.sprof and i != p.wprof]
                if candidates:
                    dec_idx = random.choice(candidates)
                    if p.skill[dec_idx] > 0:
                        p.skill[dec_idx] -= 1

            # Устаревание софта: 1 из 40 дней (C++ newday, FIDO.CPP:2310-2311:
            # incsoft(-_rnd(max(soft>>7, min(soft,500))), 0) — без понижений статуса)
            if random.randint(0, 39) == 0 and p.soft > 0:
                lost_soft = self._rnd0(max(p.soft >> 7, min(p.soft, 500)))
                if lost_soft:
                    self.incsoft(-lost_soft, chrp=False)

            # (Истечение отсрочки army=2 -> 3 обрабатывает check_army_draft(),
            #  FIDO.CPP:2319 — здесь не дублируем)

            # Выпуск из учебного заведения (C++ newday, FIDO.CPP:2324-2332): D == grad
            if p.sprof and p.grad.days() > 1 and self.state.D == p.grad:
                if p.spay < 0:
                    skill_bonus = int(p.mark * 10)
                    p.skill[p.sprof] += skill_bonus
                    p.army = 0  # Диплом = постоянная отсрочка
                    events.append(f"🎓 Вы окончили университет — ДИПЛОМ! "
                                  f"Навык {PROF_NAMES[p.sprof]}: +{skill_bonus}, "
                                  f"постоянная отсрочка от армии")
                else:
                    p.skill[p.sprof] += 10
                    events.append(f"📜 Вы окончили курсы — справка! "
                                  f"Навык {PROF_NAMES[p.sprof]}: +10")
                p.sprof = 0
                p.spay = 0

            # Сисопка в последний вс месяца (C++ newday, FIDO.CPP:2366-2374).
            # Адаптация бота: посещение решается вероятностью (в C++ — yn-вопрос)
            if (self.state.D.weekday() == 6
                    and (self.state.D + 7).month() != self.state.D.month()
                    and p.status):
                if random.random() < 0.5:
                    t = max(0, min(self.state.Time - 1, 4 * 60 + random.randint(0, 8 * 60 - 1)))
                    self.state.Time -= t
                    self.chmood(t // 90 + self._rnd0(p.friends))
                    p.money -= self._rnd0(max(0, t // 60))
                    if self._rnd0(max(0, t // 180)) > 0:
                        p.friends += 1
                    events.append("🎉 Вы ходили на сисопку... "
                                  "общаться можно не только по модему!")

            # Обработка почты и эхоконференций
            mail_events = self.mailtime()
            events.extend(mail_events)

            # Авто-работа (C++ occup worktime, FIDO.CPP:2108-2145: выполняется
            # АВТОМАТИЧЕСКИ каждый день при трудоустройстве; wdays++ учтён
            # ниже; гейт weekday<5 — суббота/воскресенье без времени/усталости).
            # Кнопка «Работа» — адаптация бота (если игрок уже работал кнопкой
            # в этот день, авто-работа пропускается).
            if (p.wtime > 0 and self.state.D.weekday() < 5
                    and not getattr(self.state, "worked_today", False)):
                work_msg = self.work(auto=True)
                if work_msg:
                    events.append(work_msg)

            # Сессия и учёба (C++ studtime, FIDO.CPP:2148-2186: сначала
            # сессия/отчисление, затем сама учёба; sdays++ — счётчиком ниже)
            session_msg = self.check_session()
            if session_msg:
                events.append(session_msg)
            study_msg = self.study_day()
            if study_msg:
                events.append(study_msg)

            # Счётчики дней (C++ worktime: wdays++ каждый день трудоустройства,
            # FIDO.CPP:2112; newday:2380: sdays++ для курсов и университета
            # вне каникул —Study-дни считаются дважды, как в оригинале)
            if p.wtime > 0:
                p.wdays += 1
            # C++ newday:2380: if (spay>0 || spay<0 && studper(D)!=2) sdays++
            # (Study-дни считаются дважды: studtime + newday — как в оригинале)
            if p.spay > 0 or (p.spay < 0 and studper(self.state.D) != 2):
                p.sdays += 1

            # Автопроверка антивирусом (C++ newday, FIDO.CPP:2379, автопилот)
            if (not self.state.Down and self.state.auto_[3]
                    and isinstance(p.antiv, Date) and p.antiv
                    and self.state.D.days() >= self.state.last_vircheck.days()
                    + self.state.auto_[3]):
                vir_res = self.check_viruses()
                if vir_res.get("cured"):
                    events.append(f"🛡 Автопроверка: вылечено вирусов: {vir_res['cured']}")

            # Обработка BBS down/up (C++ newday, FIDO.CPP:2403-2404):
            # 1/20 — переключение состояния; при подъёме — новый модем.
            # (Снятие TWIT — только Новый год, C++ 2315; ежедневного
            #  «снятия TWIT 1/20» в оригинале НЕТ)
            for bbs in self.state.bbses:
                if random.randint(0, 19) == 0:
                    bbs.down = 1 - bbs.down
                    if bbs.down:
                        events.append(f"🔴 {bbs.name} временно не работает")
                    else:
                        bbs.modem = random.randint(0, 5)
                        events.append(f"✅ {bbs.name} снова в сети!")

            # Требования ОС на работе (C++ newday, FIDO.CPP:2390-2401):
            # если дедлайн wdate истёк и требуемая ОС не установлена — увольнение;
            # иначе иногда сисоп требует переустановки ОС (6 дней на установку)
            if (p.wtime > 0 and self.state.D.weekday() < 5
                    and self.state.D >= p.wdate):
                p.wdate = Date(1, 1, 1980)  # C++: wdate = 0 (дедлайн снят)
                if p.osreq and p.os != p.osreq:
                    old_job = PROF_NAMES[p.wprof]
                    req_name = OS_NAMES[p.osreq]
                    self.fire()
                    events.append(f"🔥 Вас уволили с работы ({old_job}): "
                                  f"не установлена требуемая ОС {req_name}!")
                elif p.income > 0:
                    req = random.randint(1, 5)
                    # C++: _rnd(income) > 80 + (random(5)+1)*80 && osreq != os
                    if random.randint(0, p.income - 1) > 80 + req * 80 and req != p.os:
                        p.osreq = req
                        p.wdate = self.state.D + 6
                        events.append(f"💻 Сисоп требует переустановить ОС на {OS_NAMES[req]}!\n"
                                      f"⏰ У вас есть 6 дней, иначе — увольнение!")
                        # C++ 2399: if (auto_[2]==1) instOS(you.osreq)
                        if self.state.auto_[2] == 1:
                            inst_msg = self.install_os(req)
                            if inst_msg:
                                events.append(inst_msg)

            # (Сессия/учёба перенесены к mailtime — выше, порядок C++ occup[])

            # Проверка автоматического призыва
            draft_msg = self.check_army_draft()
            if draft_msg:
                events.append(draft_msg)

            # Проверка вызова в военкомат
            military_result = self.check_military_office()
            if military_result.get("drafted"):
                # Призван в армию (стабильная страна) - конец игры
                return military_result["message"] + "\n\n" + "\n".join(events)
            elif military_result.get("military_office"):
                # Нужно показать меню военкомата - устанавливаем флаг
                self.state.pending_military_office = True
                events.append(military_result["message"])

            # Проверка экономических кризисов
            crisis_events = self.check_economic_crisis()
            events.extend(crisis_events)

            # === Аварии оборудования (C++ newday, FIDO.CPP:2421-2485) ===
            if not self.state.Down and p.comp != -1:
                # Рост вирусов и «погрызанный» софт (C++ 2424-2430)
                p.virus += self._rnd0(p.virus + 1)
                l = 0
                if self._rnd0(p.virus >> 3):
                    l = self._rnd0(p.soft >> 1)
                    if l:
                        coef = 2 - (1.0 + self.lrandom(p.soft >> 9) / (1 + (p.soft >> 8)))
                        events.append(f"😈 Злобные вирусы погрызли {l}K вашего софта!")
                        self.chmood(-int(l / (p.soft + 1) * 50 * coef))
                        self.incsoft(-l)
                # wear(hreli): износ винчестера (C++ 2431-2459)
                if self.wear("hreli"):
                    if random.randint(0, 2):  # C++ random(3): софт «покрылся»
                        l2 = self._rnd0(p.soft)
                        if l2:
                            coef = 2 - (1.0 + self.lrandom(p.soft >> 9) / (1 + (p.soft >> 8)))
                            events.append(f"💾 У вас покрылся винт! К счастью, не насмерть, "
                                          f"но {l2}K софта погибли безвозвратно")
                            self.chmood(-int(l2 / (p.soft + 1) * 50 * coef))
                            self.incsoft(-l2)
                            l = l2
                    else:
                        # Бэд-блоки (C++ 2440-2452)
                        b = self._rnd0(HDD_SIZES[p.hd] << 6)
                        if b > p.hdspace - (3 << 10):
                            b = p.hdspace - (3 << 10)
                        b = (b >> 2) << 2  # блок = 4K
                        if b > 0:
                            l_float = p.soft * b / p.hdspace
                            l = int(l_float)
                            coef = 2 - (1.0 + self.lrandom(p.soft >> 9) / (1 + (p.soft >> 8)))
                            events.append(f"💾 У вас посыпался винт! {b}K ушло в бэд блоки."
                                          + (f"\n{l}K софта погибли безвозвратно." if l_float else ""))
                            p.hdspace -= b
                            self.chmood(-int(l_float / (p.soft + 1) * 50 * coef))
                            self.incsoft(-l)
                    # Порша операционной системы (C++ 2453-2458)
                    if p.hdspace < OS_INFO[p.os]["size"] or l > (p.soft >> 1):
                        events.append("💥 Поршалась операционная система...\n"
                                      f"Грузим с дискетки {OS_NAMES[0]}")
                        self.chmood(-self._rnd0(p.os + 1))
                        p.os = 0
                        self.state.Time -= OS_INFO[0]["itime"]
                        if self.state.Time < 1:
                            self.state.Time = 1
                            self.chmood(-2)
                        if p.osreq:
                            p.wdate = self.state.D + 6
                elif self.wear("creli"):
                    # Поломка/ремонт компьютера (C++ 2460-2477)
                    case = random.randint(0, 4)
                    if case == 0:
                        k = random.randint(1, 7)
                        events.append(f"🖥 Сегодня черный день в вашей жизни! "
                                      f"Скончался ваш компьютер...\n"
                                      f"      Вы в трауре, станция в дауне на {k} дн...")
                        self.chmood(-8 * (p.comp + 1))
                        self.state.Down += k
                        p.comp = -1
                        p.creli = 0
                        self._replace_equipment("computer")
                    elif case in (1, 2, 3):
                        i = self._rnd0(COMP_PRICES[p.comp]) + 1
                        k = random.randint(2, 4)
                        events.append(f"🔧 Вашему компьютеру потребовался ремонт.\n"
                                      f"Это обошлось вам в ${i} и {k} дн. дауна...")
                        self.state.Down += k
                        p.money -= i
                        if p.money < 0:
                            self.chmood(-10)
                        else:
                            self.chmood(-int(i * 50 / (p.money + i)))
                elif self.wear("mreli"):
                    # Поломка модема (C++ 2478-2483)
                    k = random.randint(1, 4)
                    events.append(f"💥 Горе-то какое... Модем у вас сгорел, однако!\n"
                                  f"Ваша станция в дауне на {k} дн...")
                    self.state.Down += k
                    self.chmood(-4 * (p.modem + 1))
                    p.modem = -1
                    p.mreli = 0
                    self._replace_equipment("modem")

            # События в жизни: только займы у друзей (C++ newday, FIDO.CPP:2381-2388).
            # (Премии/штрафы на работе — внутри work() как в C++ worktime;
            #  ежедневные «события с друзьями/поинтами» — изобретение Python,
            #  в оригинале таких ежедневных механик нет — удалены.)
            life_events = self.check_life_events()
            events.extend(life_events)

            # === Конец месяца (C++ newday, FIDO.CPP:2488-2532): D.day()==SD.day() ===
            if self.state.D.day() == self.state.SD.day():
                # Зарплата (C++ 2489-2494): по отработанным дням wdays
                if p.wdays < 30:
                    if p.wdays >= 7:
                        p.money += int(p.income * (p.wdays % 30) / 30)
                else:
                    p.money += p.income

                # Стипендия / плата за курсы (C++: money -= spay; spay<0 — получить)
                if p.sprof and p.sdays >= 0 and p.spay:
                    p.money -= p.spay
                    if p.spay < 0:
                        events.append(f"🎓 Стипендия выплачена: +${-p.spay}")
                    else:
                        events.append(f"📚 Внесена плата за курсы: -${p.spay}")

                # Расчёты по долгам (C++ newday, FIDO.CPP:2496-2512)
                if p.debt < 0:
                    # Должники — вы: друзья возвращают (в C++ debt<0 = вам должны)
                    owed = -p.debt
                    if random.randint(0, max(0, p.reput // 8)) > p.friends:
                        repaid = owed  # вернули всё
                    else:
                        repaid = random.randint(1, owed) if owed > 1 else owed
                        events.append("💰 Друг вернул часть долга...")
                    p.money += repaid
                    p.debt += repaid
                elif p.debt > 0:
                    # Выплата долга. Отклонение от C++ (FIDO.CPP:2502-2512):
                    # здесь НЕТ штрафа репутации/друзей за невозврат — в Python
                    # в долг ежедневно конвертируются недоплаты по расходы
                    # (механики, которой в C++ нет), и повторяющийся штраф
                    # C++ превращает бедность в спираль репутации до -300.
                    # Наказание за бедность уже есть: коллекторы при debt>5000.
                    if p.money < p.debt:
                        paid = max(p.money, 0)
                        p.money -= paid
                        p.debt -= paid
                        events.append(f"💸 Вы вернули ${paid} из ${p.debt + paid} — "
                                      "остаток долга перенесён на следующий месяц")
                    else:
                        p.money -= p.debt
                        events.append(f"💰 Вы полностью погасили долг (-${p.debt})!")
                        p.debt = 0

                # Нехватка денег — продажа оборудования (C++ 2513-2531)
                if p.money < 0:
                    mpr = 3 if p.modem == -1 else int(MODEM_PRICES[p.modem] * 0.8)
                    cpr = 15 if p.comp == -1 else int(COMP_PRICES[p.comp] * 0.8)
                    p.money += mpr
                    p.modem = -1
                    p.mreli = 0
                    sold = "модем"
                    if p.money < 0:
                        p.money += cpr
                        p.comp = -1
                        p.creli = 0
                        sold = "компьютер и модем"
                    events.append(f"💸 Вам пришлось продать {sold}, "
                                  f"чтобы не умереть с голоду...")
                    if p.money < COMP_PRICES[0] + MODEM_PRICES[0]:
                        events.append("...И даже этого вам не хватило! "
                                      "Вот, собственно, и все...")
                        self.state.game_over = "ruined"
                    else:
                        events.append(f"После уплаты долгов у вас осталось ${p.money}")
                        # C++: buymodem(); if (comp==0xFF) buycomp()
                        self._replace_equipment("modem")
                        if p.comp == -1:
                            self._replace_equipment("computer")

            # Счётчик "сеть лежит" уменьшается (C++ newday, FIDO.CPP:2535)
            if self.state.Down:
                self.state.Down -= 1

            # Проверка условий окончания игры.
            # Повышение статуса в end_day НЕТ: в C++ оно только через экзамен
            # (меню U->4, check_status_upgrade), NC — финальная победа.
            if self.state.game_over:
                return self._game_over_message() + "\n\n" + "\n".join(events)

            if p.debt > 5000:
                # Механика Python (в C++ нет): коллекторы за длинные долги
                self.state.game_over = "collectors"
                return self._game_over_message() + "\n\n" + "\n".join(events)

            result = f"📅 Новый день: {self.state.D}\n\n" + "\n".join(events)
            logger.debug(f"Day ended successfully, new day: {self.state.D}")
            return result
        except Exception as e:
            logger.exception(f"Error in end_day: {e}")
            return f"❌ Ошибка при завершении дня: {str(e)}"

    def link_echo(self, echo_idx: int) -> str:
        """Подписка на эхо (C++ echlink, FIDO.CPP:1697-1760):
        только со статуса Point; общий трафик должен читаться за 30 минут
        (chktrf); при подписке dl=D, счётчики msg/newm/new1 = 0."""
        if self.state.game_over:
            return self._game_over_message()
        if echo_idx < 0 or echo_idx >= len(self.state.echoes):
            return "❌ Неверная эхоконференция"

        st = self.state
        echo = st.echoes[echo_idx]
        p = st.player

        if echo.stat > 0:
            return f"⚠️ Уже подключены к {echo.name}"

        # C++ меню 'E' доступно только при you.status (Point+)
        if p.status < 1:
            return ("❌ Подписка на эхо доступна только со статуса Point!\n"
                    "Читайте эхо через BBS и загружайте софт, чтобы заработать репутацию")

        # C++ chktrf: суммарный трафик должен читаться <= 30 минут
        total_traf = sum(e.traf for e in st.echoes if e.stat > 0) + echo.traf
        if not self.chktrf(total_traf):
            return "❌ Слишком большой суммарный трафик — не всё сможете прочесть за 30 минут"

        # C++: stat = sel<=LE ? 1 : 2 (пользовательские эха — модерируемые)
        echo.stat = 2 if echo_idx > 10 else 1
        echo.dl = st.D.clone()
        echo.msg = echo.newm = echo.new1 = 0

        # C++ 1724-1728: при подтверждении AreaFix все НЕподключённые
        # пользовательские эха удаляются (delecho: moder-- + chrep(-4-random(3))).
        # В боте «сиротских» пользовательских эхо возникнуть не может
        # (create_echo подключает, unlink/chrep-понжение удаляют) —
        # перенесённая проверка на всякий случай (старые сейвы).
        removed = []
        i = 11
        while i < len(st.echoes):
            e = st.echoes[i]
            if not e.stat:
                removed.append(e.name)
                p.moder = max(0, p.moder - 1)
                self.chrep(-4 - self.lrandom(3))
                del st.echoes[i]
            else:
                i += 1

        result = f"✅ Подключены к {echo.name}!"
        if removed:
            result += (f"\n🗑 Удалено неподключённых пользовательских эхо: "
                       f"{', '.join(removed)} (репутация потеряна)")
        return result

    def unlink_echo(self, echo_idx: int) -> str:
        """Отписка (C++ echlink, пробел): пользовательское эхо удаляется
        с потерей репутации (C++ 1724-1727: delecho + chrep(-4-random(3)))."""
        if self.state.game_over:
            return self._game_over_message()
        if echo_idx < 0 or echo_idx >= len(self.state.echoes):
            return "❌ Неверная эхоконференция"
        st = self.state
        echo = st.echoes[echo_idx]
        if echo.stat == 0:
            return f"❌ Вы не подключены к {echo.name}"
        if echo_idx > 10:
            # C++: своё эхо при отписке удаляется
            del st.echoes[echo_idx]
            st.player.moder = max(0, st.player.moder - 1)
            self.chrep(-4 - self.lrandom(3))
            return f"🗑 Ваше эхо {echo.name} удалено. Репутация потеряна"
        echo.stat = 0
        return f"📴 Отписались от {echo.name}"

    def create_echo(self, name: str, descr: str = "") -> str:
        """Создание своей эхоконференции (C++ меню 'E' case 3, FIDO.CPP:2779-2798):
        не более 4 модерируемых эхо; своё эхо — stat=2 (модератор), +4 репутации."""
        if self.state.game_over:
            return self._game_over_message()
        p = self.state.player
        if p.status < 1:
            return "❌ Создание эхо доступно только со статуса Point"
        if p.moder > 3:
            return "❌ Вы уже модерируете слишком много эхо!"
        name = (name or "").strip().upper()
        if not name:
            return "❌ Некорректное имя эхо"
        new_echo = Echo(name)
        new_echo.stat = 2  # C++: своё эхо сразу модерируемое
        self.state.echoes.append(new_echo)
        p.moder += 1
        self.chrep(4)
        return (f"✅ Создана эхоконференция {name}! Вы её модератор (+4 репутации)"
                + (f"\n{descr}" if descr else ""))

    def upgrade_equipment(self, equip_type: str) -> str:
        """Покупка техники (C++ buycomp/buymodem/buyhd, FIDO.CPP:1894-2054).
        Цена = база * скидка за торговый навык * отношение надёжности
        (1919/1974/2031); надёжность новой вещи случайна (24576..32767);
        trade-in: комп/модем — 0.9 базы если цела (1907/1962), HDD —
        0.9 базы для целого ИЛИ (база>>1)*hdspace/номинал для «поношенного»
        (BB(), 2019); chmood((i-старое)*(random(3)+1)) при апгрейде
        (1931/1986/2041)."""
        if self.state.game_over:
            return self._game_over_message()
        p = self.state.player
        st = self.state

        if equip_type in ("computer", "modem", "hdd"):
            if equip_type == "computer":
                prices, attr, reli_attr, names = COMP_PRICES, "comp", "creli", COMPUTERS
                cur = p.comp
                max_idx = len(COMPUTERS) - 1
            elif equip_type == "modem":
                prices, attr, reli_attr = MODEM_PRICES, "modem", "mreli"
                names = [f"{s} bps" for s in MODEM_SPEEDS]
                cur = p.modem
                max_idx = len(MODEM_SPEEDS) - 1
            else:
                prices, attr, reli_attr = HDD_PRICES, "hd", "hreli"
                names = [f"{s}MB" for s in HDD_SIZES]
                cur = p.hd
                max_idx = len(HDD_SIZES) - 1

            if cur >= max_idx:
                return f"✅ У вас лучшее оборудование ({equip_type})!"
            new_idx = max(0, cur + 1)  # сломанное (-1) чинится с нулевого
            # C++: скидка за торговый навык
            disc = 0.8 if p.skill[3] > 640 else (1.2 - p.skill[3] / 1600.0)
            reli = 24576 + random.randint(0, 8191)
            price = int(prices[new_idx] * disc * reli / (24576 + random.randint(0, 8191)))

            # Trade-in (C++ cpr/mpr/hpr)
            if cur < 0:
                trade_in = 0  # сломано — зачёт нет (1907/1962)
            elif equip_type == "hdd":
                # C++ 2019 (BB()): hdspace < номинал — «поношенный» диск:
                # (база>>1)*hdspace/номинал; иначе 0.9 базы
                nominal = HDD_SIZES[cur] * 1024
                if p.hdspace < nominal:
                    trade_in = int((prices[cur] >> 1) * p.hdspace / nominal)
                else:
                    trade_in = int(prices[cur] * 0.9)
            else:
                trade_in = int(prices[cur] * 0.9)

            cost = max(0, price - trade_in)
            if p.money < cost:
                return f"❌ Недостаточно денег. Нужно ${cost}"
            p.money -= cost
            # C++ 1931/1986/2041: chmood((i-старое)*(random(3)+1))
            if cur >= 0:
                self.chmood((new_idx - cur) * (random.randint(0, 2) + 1))
            setattr(p, attr, new_idx)
            setattr(p, reli_attr, reli)
            # C++ 1936/1992/2050: newc++/newm++/newh++ (статистика final())
            if equip_type == "computer":
                st.new_comps += 1
            elif equip_type == "modem":
                st.new_modems += 1
            else:
                st.new_hds += 1

            if equip_type == "hdd":
                # C++ 2047-2049: hdspace = размер; ОС не влезает — сброс;
                # софт не влезает — обрезка через incsoft
                p.hdspace = HDD_SIZES[new_idx] * 1024
                os_size = OS_INFO[p.os]["size"] if 0 <= p.os < len(OS_INFO) else 0
                if p.hdspace < os_size:
                    p.os = 0
                    if p.osreq:
                        p.wdate = self.state.D + 6
                    os_size = OS_INFO[0]["size"]
                if p.soft + os_size > p.hdspace:
                    self.incsoft(p.hdspace - p.soft - os_size)
            # C++ buycomp 1933-1935: ОС не подходит компу — сброс
            if equip_type == "computer" and OS_INFO[p.os]["mincomp"] > p.comp:
                p.os = 0
                if p.osreq:
                    p.wdate = self.state.D + 6

            trade_msg = f" (trade-in: -${trade_in})" if trade_in else ""
            return f"💻 Куплено: {names[new_idx]}! Цена: ${cost}{trade_msg}"

        return "❌ Неверный тип оборудования"

    def borrow_money(self) -> str:
        """Занять деньги у друзей (C++ меню 'F' case 2, FIDO.CPP:2764-2771):
        l = (money - debt*3 + reput>>3)/4*friends; если l>0: l = l/2 + lrandom(l/2)"""
        if self.state.game_over:
            return self._game_over_message()
        p = self.state.player

        if p.friends == 0:
            return "❌ У вас нет друзей, у которых можно занять"

        base = (p.money - p.debt * 3 + (p.reput >> 3)) // 4 * p.friends
        loan = base
        if base > 0:
            loan = base // 2 + self.lrandom(max(0, base // 2))
        if loan <= 5:
            return "😔 Ваши друзья не могут помочь сейчас..."

        p.money += loan
        p.debt += loan

        return f"💰 Заняли ${loan} у друзей\n⚠️ Не забудьте вернуть до конца месяца!"

    def spend_time_with_friends(self) -> str:
        """Пообщаться с друзьями (C++ меню 'F' case 1, FIDO.CPP:2759-2763):
        j = _rnd(Time-30)+30 минут; chmood(j/90 + _rnd(friends))."""
        if self.state.game_over:
            return self._game_over_message()
        p = self.state.player
        if not p.friends:
            return "❌ У вас нет друзей"
        if self.state.Time <= 30:
            return "❌ Увы, у вас нет на это времени..."  # C++ 2759
        j = self._rnd0(self.state.Time - 30) + 30
        self.state.Time -= j
        mood_gain = j // 90 + self._rnd0(p.friends)
        self.chmood(mood_gain)
        return (f"💬 Вы пообщались с друзьями ({j} мин)...\n"
                f"😊 Как ни странно, общаться можно не только по модему... "
                f"(настроение +{mood_gain})")

    def save_penalty(self) -> str:
        """Штраф репутации за ЯВНОЕ сохранение (C++ меню 'G' case 1 / 'W'-quit,
        FIDO_decoded:3002-3006 и 3020): если сегодня не воскресенье —
        chrep(-(6-weekday)*10) (Пн — 60, ..., Сб — 10, Вс — 0).
        Адаптация бота: штраф применяется только к явному /save —
        автосохранения в C++ не существуют (это инфраструктура бота)."""
        if self.state.game_over:
            return self._game_over_message()
        wd = self.state.D.weekday()
        if wd == 6:
            return "💾 Saved. (Воскресенье — штрафа нет)"
        k = (6 - wd) * 10
        self.chrep(-k)
        return f"💾 Saved. Reputation -{k} (сегодня не воскресенье!)"

    def vacation_bribe(self, k: int) -> str:
        """Взятка «проспаться» (C++ меню 'T' case 2, FIDO_decoded:2928-2949):
        деньги k (5..min(money,999)); если k>64: дней дауна = (k>>6)+_rnd(k>>5),
        иначе 1 день; Down += дни; в C++ прогоняются дни (в боте — только даун);
        chmood((k>>3)+_rnd(k>>2)+1); если дней>4 и есть работа — увольнение."""
        if self.state.game_over:
            return self._game_over_message()
        p = self.state.player

        if p.money < 5:
            return "❌ С такими финансами не до развлечений..."

        k = max(5, min(k, min(p.money, 999)))
        p.money -= k
        if k > 64:
            days = (k >> 6) + self._rnd0(k >> 5)
        else:
            days = 1
        self.state.Down += days
        self.chmood((k >> 3) + self._rnd0(k >> 2) + 1)
        result = (f"😴 Вы «взятиком» проспали ${k}...\n"
                  f"Станция в дауне на {days} дн...")
        if days > 4 and p.wtime > 0:
            result += ("\n🔥 Развлекаясь, вы совсем забросили работу... "
                       "и потеряли ее!")
            self.fire()
        return result

    def set_autopilot(self, slot: int, value: int) -> str:
        """Настройка автопилота (C++ меню 'T' case 3, FIDO_decoded:2950-2976):
        slot 0..2 — Сисопка/займы/установка ОС (0=Вручную, 1=Да, 2=Нет);
        slot 3 — период авто-антивируса в днях (0 = выключено)."""
        if slot not in (0, 1, 2, 3):
            return "❌ Неверный параметр автопилота"
        if slot == 3:
            self.state.auto_[3] = max(0, min(99, value))
            return (f"✅ Автопроверка антивирусом: каждые "
                    f"{self.state.auto_[3]} дн.")
        value = max(0, min(2, value))
        self.state.auto_[slot] = value
        names = ["Сисопка", "Займы друзей", "Установка ОС"]
        vals = ["Вручную", "Да", "Нет"]
        return f"✅ {names[slot]}: {vals[value]}"

    def get_autopilot(self) -> dict:
        """Текущие настройки автопилота."""
        vals = ["Вручную", "Да", "Нет"]
        names = ["Сисопка", "Займы друзей", "Установка ОС"]
        return {
            "slots": [{"name": names[i], "value": self.state.auto_[i],
                       "value_name": vals[self.state.auto_[i]]} for i in range(3)],
            "antivirus_days": self.state.auto_[3],
        }

    def set_sysop(self, on: bool, bbs_name: str = "Моя BBS") -> str:
        """Создать/прибить свою BBS (C++ меню 'B' case 2, FIDO_decoded:2661-2675):
        k = min(modem + soft>>12, 20); создание: sysop=1, chrep(+k);
        ликвидация: sysop=0, chrep(-k), chmood(-_rnd(k>>1)-3).
        Адаптация бота: полноценная своя BBS не заводится — механика репутации
        перенесена, имя BBS — декоративное."""
        if self.state.game_over:
            return self._game_over_message()
        p = self.state.player
        k = min(p.modem + (p.soft >> 12), 20)
        if k < 0:
            k = 0
        if not on:
            if not p.sysop:
                return "❌ У вас нет своей BBS"
            p.sysop = 0
            self.chrep(-k)
            self.chmood(-self._rnd0(k >> 1) - 3)
            return (f"💀 {bbs_name} BBS ликвидирована.\n"
                    f"Но вас еще долго будут доставать модемными звонками, "
                    f"и это портит вам настроение. (репутация -{k})")
        if p.sysop:
            return "❌ У вас уже есть своя BBS"
        p.sysop = 1
        self.chrep(k)
        return f"✅ Создана {bbs_name}! Вы её сисоп. (репутация +{k})"

    def set_soft_percent(self, percent: int) -> str:
        """Удалить часть софта (C++ меню 'S' case 4, FIDO_decoded:2685-2691):
        сколько % софта оставить: soft *= k/100."""
        if self.state.game_over:
            return self._game_over_message()
        p = self.state.player
        percent = max(0, min(100, percent))
        old = p.soft
        p.soft = int(old * percent / 100.0)
        return f"💾 Софт: {old}K -> {p.soft}K (оставлено {percent}%)"

    def get_bbs_list(self) -> List[Tuple[int, str, str]]:
        """Get list of BBSes with status"""
        result = []
        for i, bbs in enumerate(self.state.bbses):
            if bbs.down:
                status = "🔴 DOWN"
            elif bbs.mxtime == -1:
                status = "🚫 TWIT"
            elif bbs.mxtime == 0:
                status = "✅ NEW"
            else:
                status = f"✅ {bbs.time}/{bbs.mxtime}min"

            modem = f"📞 {MODEM_SPEEDS[bbs.modem]}bps" if 0 <= bbs.modem < len(MODEM_SPEEDS) else "📞 ???"
            ratio = f"↑{bbs.U}K ↓{bbs.D}K"
            result.append((i, bbs.name, f"{status} {modem} {ratio}"))
        return result

    def call_bbs(self, bbs_idx: int) -> dict:
        """Позвонить и подключиться к BBS. Возвращает информацию о подключении или ошибку"""
        if bbs_idx >= len(self.state.bbses):
            return {"error": "❌ Неверный BBS"}

        bbs = self.state.bbses[bbs_idx]
        p = self.state.player

        # Проверка модема игрока
        if p.modem < 0 or p.modem >= len(MODEM_SPEEDS):
            return {"error": "❌ У вас нет рабочего модема! Купите или почините модем."}

        # Проверка, работает ли BBS (C++ 1500-1503)
        if bbs.down:
            return {"error": "🔴 BBS temporary down... Sorry"}

        # Симуляция набора: C++ 1495/1505-1513 — k=random(50) «BUSY»-минут,
        # каждая тратит минуту Time; если Time кончился — не дозвонились
        busy_time = random.randint(0, 49)  # C++: k=random(50)
        if busy_time >= self.state.Time:
            return {"error": "❌ Линия была занята — не дозвонились"}
        self.state.Time -= busy_time
        # C++ 1635: alltime += t0-Time — время, потраченное на звонок
        self.state.alltime += busy_time

        # Проверка, забанен ли пользователь (twit) — C++ 1532-1536
        # (после набора, как в оригинале)
        if bbs.mxtime == -1:
            return {"error": "🚫 баня!!! Сисоп забанил вас (TWIT)!"}

        # Первое подключение - сисоп приветствует (C++ 1537-1540)
        if bbs.mxtime == 0:
            bbs.time = bbs.mxtime = 20 + self._rnd0(5) * 5  # 20-40 минут

        # Установка времени сессии
        session_time = min(self.state.Time, bbs.time)

        # Calculate connection speed (minimum of user and BBS modem)
        # Гарантируем что индексы валидны
        user_modem_speed = MODEM_SPEEDS[p.modem] if 0 <= p.modem < len(MODEM_SPEEDS) else 2400
        bbs_modem_speed = MODEM_SPEEDS[bbs.modem] if 0 <= bbs.modem < len(MODEM_SPEEDS) else 2400
        con_speed = min(user_modem_speed, bbs_modem_speed)
        cps = con_speed // (10 + random.randint(0, 9))  # Characters per second

        # Load BBS welcome screen
        bbs_art = self.load_bbs_art(bbs_idx)

        self.state.LastBBS = bbs_idx
        self.state.BBSf = 1

        return {
            "success": True,
            "bbs_name": bbs.name,
            "connection_speed": con_speed,
            "cps": cps,
            "session_time": session_time,
            "bbs_art": bbs_art,
            "busy_time": busy_time
        }

    def load_bbs_art(self, bbs_idx: int) -> str:
        """Load BBS ASCII art welcome screen"""
        import os
        try:
            bbs_file = f"{bbs_idx + 1}.BBS"
            if os.path.exists(bbs_file):
                try:
                    with open(bbs_file, 'r', encoding='cp866', errors='ignore') as f:
                        art = f.read()
                    logger.debug(f"Loaded BBS art from {bbs_file}")
                    return art
                except Exception as e:
                    logger.warning(f"Error reading BBS art file {bbs_file}: {e}")
            else:
                logger.debug(f"BBS art file {bbs_file} not found, using default")
        except Exception as e:
            logger.exception(f"Error in load_bbs_art for BBS {bbs_idx}: {e}")

        return f"═══════════════════════════════\n   {self.state.bbses[bbs_idx].name} BBS\n═══════════════════════════════"

    def _transfer_session(self, k1: int, cps: int, con: int):
        """Симуляция передачи (C++ session(), FIDO.CPP:1466-1479).
        Каждая минута: шанс 1/(50+modem*10) — «плохая» минута (cps /= 2,
        итерция повторяется); если cps <= con/100 — передача срывается
        (возвращается прогресс p < 100). Тратит state.Time.
        Возвращает (p, минут_использовано)."""
        p = 100
        bad = 0
        i = 1
        while i <= k1 and self.state.Time:
            if k1:
                p = i * 100 // k1
            self.state.Time -= 1
            cps >>= bad
            i -= bad
            if cps <= con // 100:
                break  # C++: "Cancelled"
            if self._rnd0(50 + self.state.player.modem * 10) == 0:
                bad = 1
            i += 1  # C++ for(...; i++) — инкремент после тела
        return p, max(0, i - 1)

    def _con_speed(self, bbs) -> int:
        """C++ con=min(bps[you.modem], bps[bbs.modem]) (FIDO.CPP:1515)."""
        p = self.state.player
        user = MODEM_SPEEDS[p.modem] if 0 <= p.modem < len(MODEM_SPEEDS) else 2400
        bbs_m = MODEM_SPEEDS[bbs.modem] if 0 <= bbs.modem < len(MODEM_SPEEDS) else 2400
        return min(user, bbs_m)

    def bbs_upload(self, bbs_idx: int, session_time: int, cps: int) -> dict:
        """Загрузка на BBS (C++ callBBS case 'U', FIDO.CPP:1558-1578 + 1603-1605):
        u = min(cps*k*60>>10, soft - bbs.D - bbs.U); session(); bbs.U += u;
        вирус: random(virus+1)==0 -> TWIT-бан (chmood/chrep);
        репутация: chrep(u >> (9+(reput>>5)))."""
        if bbs_idx < 0 or bbs_idx >= len(self.state.bbses):
            return {"error": "❌ Неверный BBS"}

        bbs = self.state.bbses[bbs_idx]
        p = self.state.player

        # C++ 1558: u = min(cps*k*60>>10, u1=soft - bbs.D - bbs.U)
        u1 = p.soft - bbs.D - bbs.U
        max_time_kb = (cps * session_time * 60) >> 10
        u = min(max_time_kb, u1)

        if u <= 0:
            return {"error": "📊 0K send — нечего загружать "
                             "(лимит соотношения Upload/Download)"}

        # C++ 1563: k1 = u==u1 ? (u<<10)/(cps*60) : k
        k1 = (u << 10) // (cps * 60) if u == u1 else session_time

        # C++ 1564-1565: session(); при обрыве u масштабируется
        con = self._con_speed(bbs)
        pct, _minutes = self._transfer_session(k1, cps, con)
        if pct != 100:
            u = max(0, int(u * pct / 100.0))

        # C++ 1566-1567: bbs.time -= k1; bbs.U += u (ДО проверки вируса!)
        bbs.time -= k1
        bbs.U += u
        self.state.alltime += k1  # C++ 1635: время передачи

        # C++ 1570-1576: if (random(virus+1)) -> бан; при virus=0 бросок
        # всегда 0 -> бана НЕТ; шанс бана = virus/(virus+1)
        if p.virus > 0 and random.randrange(p.virus + 1) != 0:
            bbs.mxtime = -1
            self.chmood(-(9 - (p.status << 1)))
            self.chrep(-5)
            return {
                "error": "💀 Вы загрузили на BBS зараженный файл, и сисоп "
                         "сразу сделал вас twit!\n"
                         "🚫 Сисоп забанил вас на этом BBS!",
                "time_taken": k1,
                "uploaded_kb": u,
            }

        # C++ 1577: chrep(u >> (9+(reput>>5)))
        shift = 9 + (p.reput >> 5)
        rep_gain = u >> shift if shift >= 0 else u << (-shift)
        self.chrep(rep_gain)

        # C++ 1603-1605: mxtime += 5*random_(U-(D>>2)>>8), клип 5..180
        ratio = (bbs.U - (bbs.D >> 2)) >> 8
        bbs.mxtime += 5 * self._signed_rnd(ratio)
        bbs.mxtime = max(5, min(180, bbs.mxtime))

        return {
            "success": True,
            "uploaded_kb": u,
            "time_taken": k1,
            "cps_actual": cps,
            "rep_gain": rep_gain,
            "new_time_limit": bbs.mxtime
        }

    def bbs_download(self, bbs_idx: int, session_time: int, cps: int) -> dict:
        """Скачивание с BBS (C++ callBBS case 'D', FIDO.CPP:1579-1599 + 1603-1605):
        u = min(cps*k*60>>10, bbs.soft, hdspace-soft-ossize); session();
        bbs.soft-=u; bbs.D+=u; u=incsoft(u); chmood(u>>11);
        1/10 — антивирус; lrandom(u)<(u>>5) — вирус."""
        if bbs_idx < 0 or bbs_idx >= len(self.state.bbses):
            return {"error": "❌ Неверный BBS"}

        bbs = self.state.bbses[bbs_idx]
        p = self.state.player

        # C++ 1579-1580
        os_size = OS_INFO[p.os]["size"] if 0 <= p.os < len(OS_INFO) else 0
        free_space = p.hdspace - p.soft - os_size
        max_time_kb = (cps * session_time * 60) >> 10
        u = min(bbs.soft, free_space, max_time_kb)

        if u <= 0:
            # (В оригинале при hdspace < soft+osize u мог стать отрицательным
            #  и «зачислить» софт в минус — явная ошибка C++; здесь защита)
            return {"error": "📭 0K receive — нет файлов или нет места на HDD"}

        # C++ 1581-1583
        k1 = ((u << 10) // (cps * 60)
              if (u == bbs.soft or u == free_space) else session_time)

        # C++ 1584-1585: session(); при обрыве u масштабируется
        con = self._con_speed(bbs)
        pct, _minutes = self._transfer_session(k1, cps, con)
        if pct != 100:
            u = max(0, int(u * pct / 100.0))

        # C++ 1586-1587
        bbs.time -= k1
        bbs.soft -= u
        bbs.D += u
        self.state.alltime += k1  # C++ 1635: время передачи
        u = self.incsoft(u)

        if not u:
            return {"success": True, "downloaded_kb": 0, "time_taken": k1,
                    "cps_actual": cps, "mood_gain": 0,
                    "got_antivirus": False, "got_virus": False,
                    "new_time_limit": bbs.mxtime}

        # C++ 1592-1598
        self.chmood(u >> 11)
        got_antivirus = False
        if random.randint(0, 9) == 0:
            p.antiv = self.state.D.clone()
            got_antivirus = True
            self.chmood(1)
        got_virus = False
        if u > 0 and self.lrandom(u) < (u >> 5):
            p.virus += 1
            got_virus = True

        # C++ 1603-1605
        ratio = (bbs.U - (bbs.D >> 2)) >> 8
        bbs.mxtime += 5 * self._signed_rnd(ratio)
        bbs.mxtime = max(5, min(180, bbs.mxtime))

        return {
            "success": True,
            "downloaded_kb": u,
            "time_taken": k1,
            "cps_actual": cps,
            "mood_gain": u >> 11,
            "got_antivirus": got_antivirus,
            "got_virus": got_virus,
            "new_time_limit": bbs.mxtime
        }

    def bbs_read_echo(self, bbs_idx: int, echo_idx: int, session_time: int) -> dict:
        """Читать эхо с BBS (C++ callBBS case 'M', FIDO.CPP:1607-1626):
        j = traf*trafk; если времени меньше — частичное чтение
        (read = k/j*100, усечение); k, Time, bbs.time тратятся;
        событие эха с вероятностью read; ТОЛЬКО для неподключённых эхо."""
        if bbs_idx < 0 or bbs_idx >= len(self.state.bbses):
            return {"error": "❌ Неверный BBS"}
        if echo_idx < 2 or echo_idx >= len(self.state.echoes):
            return {"error": "❌ Неверная эхоконференция"}

        bbs = self.state.bbses[bbs_idx]
        echo = self.state.echoes[echo_idx]

        # C++ 1608-1612: на BBS доступны эхо 2..LE-1 из bbs.ech[]
        ech_idx = echo_idx - 2
        if ech_idx < 0 or ech_idx >= len(bbs.ech) or not bbs.ech[ech_idx]:
            return {"error": "❌ Эхо недоступно на этом BBS"}

        if echo.stat:
            return {"info": "ℹ️ Вы уже подключены к этому эхо локально "
                            "(читайте его командой чтения эхо)"}

        # C++ 1615-1617: j = traf*trafk (float)
        j = echo.traf * echo.trafk
        if session_time < j:
            read_percent = int(session_time / j * 100) if j else 0  # C++ int-усечение
            k1 = session_time
        else:
            read_percent = 100
            k1 = int(j)

        # C++ 1618: k-=k1; Time-=k1; bbs.time-=k1
        self.state.Time -= k1
        bbs.time -= k1
        self.state.alltime += k1  # C++ 1635: время чтения через BBS
        echo.read = read_percent  # C++ 1616-1617: read = процент

        # C++ 1619: событие с вероятностью read
        event_msg = ""
        if random.randint(0, 99) < read_percent:
            event_msg = echo.event(self)

        return {
            "success": True,
            "echo_name": echo.name,
            "read_percent": read_percent,
            "time_taken": k1,
            "event": event_msg
        }

    def bbs_disconnect(self, bbs_idx: int) -> str:
        """Отключиться от BBS"""
        self.state.BBSf = 0
        return "📞 NO CARRIER - Отключено"

    def get_bbs_echoes(self, bbs_idx: int) -> List[Tuple[int, str]]:
        """Get list of echoes available on this BBS"""
        if bbs_idx >= len(self.state.bbses):
            return []

        bbs = self.state.bbses[bbs_idx]
        result = []

        # Echoes 2-9 (PointEcho through SoftwEcho)
        for i in range(8):
            if bbs.ech[i]:
                echo_idx = i + 2
                if echo_idx < len(self.state.echoes):
                    echo = self.state.echoes[echo_idx]
                    status = "📗" if echo.stat else "📕"
                    result.append((echo_idx, f"{status} {echo.name}"))

        return result

    def enroll_university(self, prof_idx: int) -> str:
        """Поступление в университет (C++ меню 'L' case 1, FIDO_decoded:2703-2717):
        только июнь; tries>3 — отказ; бросок _rnd(навык)<30 — провал (tries++);
        успех: sdays=-1, sprof=k, отсрочка army=1, выпуск 20.05 через 4 года.
        C++ после поступления гоняет newday() — в боте день не прогоняется
        (документированная адаптация)."""
        p = self.state.player

        # Проверка месяца (только июнь)
        if self.state.D.month() != 6:
            return "❌ Вступительные экзамены будут в июне!"

        # Проверка количества попыток
        if p.tries > 3:
            return "❌ Попытайте счастья через год!"

        # C++: if (_rnd(you.skill[k])<30) — бросок 0..навык-1
        skill_check = self._rnd0(p.skill[prof_idx])
        if skill_check < 30:
            p.tries += 1
            return f"❌ Вы не набрали проходной балл\n📊 Попытка {p.tries}"

        # Успешное поступление (C++ 2710-2713: spay НЕ трогается —
        # стипендия $30 установится 1 сентября; mark не инициализируется)
        p.sdays = -1  # Ожидание 1 сентября
        p.sprof = prof_idx
        if p.army:
            p.army = 1  # Отсрочка от армии

        # Дата выпуска через 4 года
        p.grad = Date(20, 5, self.state.D.year() + 4)

        return (f"🎓 Ну вот вы и студент!\n\n"
                f"📚 Специальность: {PROF_NAMES[prof_idx]}\n"
                f"📅 Учеба начнётся 1 сентября и закончится в мае {p.grad.year()}.\n"
                f"         Если вас не выгонят раньше, разумеется.\n"
                f"🎖 Отсрочка от армии получена")

    def enroll_courses(self, prof_idx: int) -> str:
        """Поступление на курсы (C++ меню 'L' case 2, FIDO_decoded:2718-2724):
        $100 первый взнос; spay=100 (платёж ЕЖЕМЕСЯЧНО); sdays=1;
        graduation через 3 месяца; army==1 -> 3; mark НЕ инициализируется."""
        p = self.state.player

        # Проверка денег
        if p.money < 100:
            return "❌ У вас нет даже $100 на первый взнос"

        # Оплата
        p.money -= 100
        p.spay = 100  # Плата за курсы — списывается в конце месяца
        p.sdays = 1  # Учеба начинается сразу
        p.sprof = prof_idx

        # Дата окончания через 3 месяца
        p.grad = Date(self.state.D.day(), self.state.D.month() + 3,
                      self.state.D.year())

        if p.army == 1:
            p.army = 3  # Теряем отсрочку

        return (f"📖 Вы записались на курсы!\n\n"
                f"📚 Специальность: {PROF_NAMES[prof_idx]}\n"
                f"💵 Оплачено: $100 (далее $100/мес)\n"
                f"📅 Окончание учебы через 3 месяца: {p.grad}")

    def set_study_intensity(self, intensity: int) -> str:
        """Установить интенсивность занятий"""
        p = self.state.player

        if intensity < 10:
            intensity = 10
        elif intensity > 200:
            intensity = 200

        p.intens = intensity
        return f"📊 Интенсивность занятий установлена: {intensity}%"

    def quit_study(self) -> str:
        """Бросить учёбу (C++ меню 'L' case 4, FIDO_decoded:2730-2731):
        spay=0, sdays=0, grad=0, sprof=0; army==1 -> 3.
        потери настроения в оригинале НЕТ."""
        p = self.state.player

        if not p.sprof:
            return "❌ Вы не учитесь"

        # Сброс параметров
        old_prof = PROF_NAMES[p.sprof]
        p.spay = 0
        p.sdays = 0
        p.grad = Date(1, 1, 1980)  # "дата окончания не установлена" (C++: grad=0)
        p.sprof = 0

        # Потеря отсрочки от армии
        if p.army == 1:
            p.army = 3

        return f"📕 Вы бросили учёбу ({old_prof})"

    def study_day(self) -> str:
        """Учёба в течение дня (вызывается автоматически)"""
        p = self.state.player

        # Проверка, учится ли игрок
        if not p.sprof or p.sdays < 0:
            return ""

        # Обработка сессий (25.01/25.06, 2.01/1.06) выполняется в check_session(),
        # который end_day вызывает после смены даты — как C++ studtime в newday.
        # Здесь она дублироваться не должна (иначе двойное начисление стипендии/настроения).

        # Проверка воскресенья (C++ studtime, FIDO.CPP:2152):
        # в воскресенье не учатся на курсах (spay>0) и в университете
        # вне сессии (studper != 0)
        if self.state.D.weekday() == 6:
            if p.spay > 0 or (p.spay < 0 and studper(self.state.D) != 0):
                return ""

        # Проверка каникул для университета
        if p.spay < 0 and studper(self.state.D) == 2:
            return ""

        # Расчёт времени учёбы
        effectiveness = 1.0
        if p.spay < 0:  # Университет
            study_time = int(6 * 60 * (effectiveness * p.intens / 100.0))
        else:  # Курсы
            study_time = 2 * 60

        # Проверка наличия времени
        if self.state.Time < study_time:
            effectiveness *= self.state.Time / study_time
            study_time = max(1, self.state.Time - 1)
            warning = "⚠️ Вы уделили учёбе недостаточно времени!\n"
        else:
            warning = ""

        self.state.Time -= study_time

        # Учёт усталости (C++ 2180: d/=(1+_rnd(tired>>2)/8.0))
        effectiveness /= (1 + self._rnd0(int(p.tired) >> 2) / 8.0)

        # Рост навыков (C++ 2181: skill[sprof] += d*random(4); БЕЗ капа 255)
        skill_gain = effectiveness * random.randint(0, 3)
        p.skill[p.sprof] += int(skill_gain)

        # Обновление средней оценки (C++ 2182-2183)
        new_mark = 4.75 * effectiveness
        p.mark = (p.mark * p.sdays + new_mark) / (p.sdays + 1)
        p.sdays += 1

        # Ограничения оценки
        if p.mark > 5.0:
            p.mark = 5.0
        elif p.mark < 2.0:
            p.mark = 2.0

        # Усталость (C++ 2184: tired += _rnd(t/30) + (t>6*60 ? t/30-12 : 0))
        p.tired += self._rnd0(study_time / 30)
        if study_time > 6 * 60:
            p.tired += int(study_time / 30 - 12)

        # Настроение (C++ 2185: chmood(-_rnd(tired>>2)/2))
        self.chmood(-int(self._rnd0(int(p.tired) >> 2) / 2))

        result = f"📚 Учёба: {study_time // 60}ч {study_time % 60}м\n"
        result += f"📊 Средний балл: {p.mark:.2f}\n"
        if skill_gain > 0:
            result += f"📈 Навык {PROF_NAMES[p.sprof]}: +{int(skill_gain)}\n"

        return warning + result

    def check_session(self) -> str:
        """Проверка сессии (C++ studtime 2153-2174, перенесена из studtime
        в end_day — архитектурная адаптация бота).
        Вызывается в end_day после смены даты."""
        p = self.state.player

        # Только для университета (C++: if (you.spay<0))
        if p.spay >= 0 or not p.sprof:
            return ""

        events = []

        # C++ 2320-2323 (newday): начало учёбы 1 сентября
        if p.sdays == -1 and self.state.D.day() == 1 and self.state.D.month() == 9:
            p.sdays = 1
            p.spay = -30
            events.append("🎓 Ну вот вы и студент! Учеба пошла.\n"
                          "✏️ Вы не успели учиться в этом году.\n"
                          "💵 Стипендия: $30/мес")
            # C++: sdays==-1 больше не студент-«ожидатель» — сессии ниже
            # недоступны до 1 сентября
            return "\n".join(events)

        # C++ 2151: if (sdays<0) return — до 1 сентября сессий нет
        if p.sdays < 0:
            return ""

        # Конец сессии (C++ 2154-2169: D==25.01 || D==25.06)
        if (self.state.D.day() == 25 and self.state.D.month() == 1) or \
           (self.state.D.day() == 25 and self.state.D.month() == 6):

            if p.mark < 3.0:
                # Отчисление (C++ 2155-2157)
                events.append(self.expel_student("❌ Вы не сдали сессию и отчислены из университета!"))
                return "\n".join(events)
            elif p.mark < 4.5:
                events.append("📖 Вы сдали сессию...\n💵 Стипендия: $30")
                p.spay = -30
                self.chmood(5)
            elif p.mark < 5.0:
                events.append("📖 Вы сдали сессию хорошо и получили повышенную стипендию!\n💵 Стипендия: $40")
                p.spay = -40
                self.chmood(10)
            else:
                events.append("🎓 Вы сдали сессию отлично и получили максимальную стипендию!\n💵 Стипендия: $50")
                p.spay = -50
                self.chmood(15)

        # C++ 2170: if (studper(D)==2) return — каникулы
        if studper(self.state.D) == 2:
            return "\n".join(events)

        # Начало сессии (C++ 2171-2174: D==2.01 || D==1.06, mark<2.5 — отчисление)
        if (self.state.D.day() == 2 and self.state.D.month() == 1) or \
           (self.state.D.day() == 1 and self.state.D.month() == 6):

            if p.mark < 2.5:
                events.append(self.expel_student("❌ Вы не смогли сдать зачёты!\n"
                                                 "  Вы, наверное, не учитесь."))

        # Стипендия/плата за курсы выплачиваются РАЗ В МЕСЯЦ в конце месяца
        # (end_day, C++ newday: money -= spay), а не ежедневно

        return "\n".join(events)

    def expel_student(self, message: str = "") -> str:
        """Отчисление студента (C++ expel(), FIDO.CPP:1168-1173):
        навык -10 (пол 0), chmood(-10-random(8)), сброс учёбы,
        army==1 -> 3. mark НЕ сбрасывается (как в оригинале)."""
        p = self.state.player

        # Потеря навыка (C++: if ((skill-=10)<0) skill=0)
        p.skill[p.sprof] -= 10
        if p.skill[p.sprof] < 0:
            p.skill[p.sprof] = 0

        # Потеря настроения (C++: chmood(-10-random(8)))
        mood_loss = 10 + random.randint(0, 7)
        self.chmood(-mood_loss)

        # Сброс параметров
        old_prof = PROF_NAMES[p.sprof]
        p.spay = 0
        p.sdays = 0
        p.grad = Date(1, 1, 1980)  # "дата выпуска не установлена" (C++: grad=0)
        p.sprof = 0

        # Потеря отсрочки от армии
        if p.army == 1:
            p.army = 3

        if not message:
            message = f"📕 Вы отчислены из университета ({old_prof})"

        return (f"{message}\n"
                f"😢 Настроение: -{mood_loss}\n"
                f"📉 Навык {old_prof}: -10")

    def get_study_info(self) -> str:
        """Получить информацию об учёбе"""
        p = self.state.player

        if not p.sprof:
            return "📕 Не учитесь"

        # Определение типа учёбы
        if p.spay < 0:
            study_type = "Университет"
        else:
            study_type = "Курсы"

        # Период обучения
        period = studper(self.state.D)
        period_names = ["Сессия", "Семестр", "Каникулы"]

        info = (f"📚 {study_type}: {PROF_NAMES[p.sprof]}\n"
                f"📊 Средний балл: {p.mark:.2f}\n"
                f"📅 Дней учёбы: {max(0, p.sdays)}\n"
                f"📅 Окончание: {p.grad}\n")

        if p.spay < 0:
            info += f"📖 Период: {period_names[period]}\n"
            info += f"💵 Стипендия: ${abs(p.spay)}/месяц\n"
        else:
            info += f"💵 Оплачено: ${p.spay}\n"

        info += f"⚡ Интенсивность: {p.intens}%"

        return info

    def install_os(self, os_idx: int) -> str:
        """Установить операционную систему"""
        p = self.state.player

        # Проверка времени установки
        install_time = OS_INFO[os_idx]["itime"]
        if install_time > self.state.Time:
            return "❌ Недостаточно времени для установки ОС!"

        # Проверка требований к компьютеру
        min_comp = OS_INFO[os_idx]["mincomp"]
        if min_comp > p.comp:
            return "❌ У вас слишком слабый компьютер для этой ОС!"

        # Проверка места на HDD
        os_size = OS_INFO[os_idx]["size"]
        if p.soft + os_size > p.hdspace:
            return "❌ Не хватает места на диске!"

        # Установка поминутно, как C++ instOS (FIDO.CPP:1143-1150):
        # каждая минута: _rnd(400/(skill+1)) != 0 && _rnd(10) == 0 -> ошибка.
        # Новичок (skill=0): ~10% ошибки/минута; эксперт (skill>=399): 0%.
        err_range = int(400 / (p.skill[1] + 1)) if os_idx > 0 else 0
        for minute in range(install_time):
            self.state.Time -= 1
            if (err_range >= 2 and random.randrange(err_range) != 0
                    and random.randint(0, 9) == 0):
                return ("❌ ОЙ!!! Пришлось переустанавливать систему...\n"
                        f"⏱ Времени затрачено: {minute + 1}мин, "
                        "но установка не удалась.")

        # Успешная установка (время уже списано поминутно)
        p.os = os_idx

        # Если была установка для работы
        if p.osreq:
            p.wdate = self.state.D + 6

        return (f"✅ Установлена ОС: {OS_NAMES[os_idx]}!\n"
                f"⏱ Времени затрачено: {install_time}мин\n"
                f"💾 Занято места: {os_size // 1024}MB")

    def check_viruses(self) -> dict:
        """Проверить систему на вирусы (C++ vircheck, FIDO.CPP:1650-1676).
        Время: t = soft/(1024+comp*2048) минут (цикл t+1 раз);
        вылечено: virus / (_rnd(возраст_AV>>3) + 1); lstscn = D."""
        p = self.state.player

        # Проверка наличия антивируса (C++: if (!you.antiv.date))
        if not p.antiv or not isinstance(p.antiv, Date) or not p.antiv.Date:
            return {"error": "❌ У вас нет антивируса!"}

        # Расчёт времени проверки (C++ 1654)
        check_time = p.soft // (1024 + p.comp * 2048)
        if check_time >= self.state.Time:
            return {"error": "❌ Недостаточно времени для проверки..."}

        # C++ 1659-1664: цикл i=0..t — Time-- выполняется t+1 раз
        self.state.Time -= check_time + 1

        # C++ 1665: lstscn = D
        self.state.last_vircheck = self.state.D.clone()

        # C++ 1666: i = virus / (_rnd((D-antiv)>>3) + 1)
        antivirus_age = max(0, self.state.D - p.antiv)
        cured = p.virus // (self._rnd0(antivirus_age >> 3) + 1)

        if cured > 0:
            p.virus -= cured

        # C++ 1671: D-antiv > 16 — предупреждение о старом AV
        old_warning = antivirus_age > 16

        return {
            "success": True,
            "check_time": check_time + 1,
            "cured": cured,
            "old_warning": old_warning,
            "antivirus_age": antivirus_age
        }

    def get_job_offers(self) -> dict:
        """Предложения работы (C++ joffer, FIDO.CPP:1184-1233).
        Гейт: «свежая» эха *JOB (newinfo(6): read > random(100));
        n = random(6)+1 вакансий; профессия random(3)+1;
        время = 2*60 + random(Stable?12:20)*30;
        зарплата = время/60 * (30 + random_(навык-64)/64*5 + (комп-3)*5)."""
        p = self.state.player

        # C++: if (newinfo(6)) — прочитанная «свежо» *JOB
        if not self.newinfo(6):
            return {"error": f"❌ Свежей эхи {self.state.echoes[6].name} нет — "
                             "сначала прочитайте её"}

        job_echo = self.state.echoes[6]

        # C++ 1192-1203: специальные предложения при навыке >= 4096 (1/5)
        if max(p.skill[1], p.skill[3]) >= 4096 and random.randint(0, 4) == 0:
            if p.skill[1] > p.skill[3] or (p.skill[1] > 4096 and p.money < 1000):
                return {
                    "special": "usa",
                    "message": ("🌟 СПЕЦИАЛЬНОЕ ПРЕДЛОЖЕНИЕ!\n\n"
                                "Известная фирма!\n"
                                "Вы можете переехать на постоянную работу в США.\n"
                                "Начальная зарплата - $5000 в месяц.\n\n"
                                "⚠️ Согласие завершит игру!")
                }
            elif p.money > 1000:
                return {
                    "special": "shop",
                    "message": ("🌟 СПЕЦИАЛЬНОЕ ПРЕДЛОЖЕНИЕ!\n\n"
                                "Известная фирма!\n"
                                "Вы можете открыть собственную торговую фирму.\n\n"
                                "⚠️ Согласие завершит игру!")
                }

        # C++ 1205-1217: генерация вакансий
        num_offers = random.randint(1, 6)  # C++: random(6)+1
        offers = []

        for _ in range(num_offers):
            prof = random.randint(1, 3)  # C++: random(3)+1
            # C++: vars[k][1]=2*60+random(Stable?12:20)*30
            work_time = 2 * 60 + random.randint(0, (12 if self.state.Stable else 20) - 1) * 30

            # C++: vars[k][0]=время/60*(30+random_(навык-64)/64*5+(комп-3)*5)
            # random_ сохраняет знак (навык может быть < 64)
            skill_factor = self._signed_rnd(p.skill[prof] - 64) / 64.0 * 5
            comp_factor = (p.comp - 3) * 5
            salary = int(work_time / 60.0 * (30 + skill_factor + comp_factor))

            offers.append({
                "profession": prof,
                "salary": salary,
                "work_time": work_time
            })

        # C++ 1206: после просмотра — эха «съедена»
        job_echo.read = 0

        return {
            "success": True,
            "offers": offers
        }

    def accept_job(self, offer: dict) -> str:
        """Принять предложение работы (C++ joffer 1220-1224 + newjob 1175-1180).
        Собеседование: если income + random(80) + навык/8 + random_(навык/4)
        + _rnd(комп*10) < зарплата — отказ.
        Отклонение: в C++ принятие требует дня (Down=1, newday()) — в боте
        день НЕ прогоняется (документированная адаптация модели действий)."""
        p = self.state.player

        # C++ 1222: проверка «уговоров» на собеседовании
        interview_score = (p.income + random.randint(0, 79) +
                           p.skill[offer["profession"]] // 8 +
                           self._signed_rnd(p.skill[offer["profession"]] // 4) +
                           self._rnd0(p.comp * 10))

        if interview_score < offer["salary"]:
            return "❌ Вы не слишком уговорились"

        # C++ newjob: расчёт за отработанные дни старой работы (wdays>7)
        if p.wdays > 7:
            final_pay = int(p.income * float(p.wdays % 30) / 30)
            p.money += final_pay
            payout_msg = f"\n💵 Выплата за отработанные дни: ${final_pay}"
        else:
            payout_msg = ""

        # C++ newjob: ftime+=wtime; wtime=новое; ftime-=wtime; сбросы
        old_job = PROF_NAMES[p.wprof] if p.wprof else "нет"
        p.ftime += p.wtime
        p.wtime = offer["work_time"]
        p.ftime -= p.wtime
        p.wprof = offer["profession"]
        p.income = offer["salary"]
        p.wdays = 0
        p.osreq = 0
        p.wdate = Date(1, 1, 1980)  # "дедлайн не установлен" (C++: wdate=0)

        return (f"✅ Вы приняты на работу!\n\n"
                f"📋 Старая работа: {old_job}\n"
                f"📋 Новая работа: {PROF_NAMES[p.wprof]}\n"
                f"💵 Зарплата: ${p.income}/месяц\n"
                f"⏰ Рабочее время: {p.wtime // 60}ч {p.wtime % 60}м/день"
                f"{payout_msg}")
    def accept_special_offer(self, offer_type: str) -> dict:
        """Принять специальное предложение работы (C++ joffer 1192-1202:
        final() — конец игры). Бот-адаптация: статус конца сохраняется
        в state.game_over."""
        p = self.state.player
        self.state.game_over = f"special_{offer_type}"

        if offer_type == "usa":
            # Переезд в США
            return {
                "game_over": True,
                "ending": "usa",
                "message": (
                    "🎉 ПОЗДРАВЛЯЕМ! 🎉\n\n"
                    "🇺🇸 Вы переехали на работу в США!\n\n"
                    "Ваша карьера программиста увенчалась успехом. "
                    "Теперь вы работаете в американской IT-компании "
                    f"с зарплатой $5000 в месяц!\n\n"
                    f"📊 Ваши достижения:\n"
                    f"• Статус: {STATUS_NAMES[p.status]}\n"
                    f"• Репутация: {p.reput}\n"
                    f"• Навык программирования: {p.skill[1]}\n"
                    f"• Деньги: ${p.money}\n\n"
                    "Игра окончена! Вы достигли одной из лучших концовок!"
                    + self._final_stats()  # C++ 1196: final()
                )
            }
        elif offer_type == "shop":
            # Открытие магазина
            return {
                "game_over": True,
                "ending": "shop",
                "message": (
                    "🎉 ПОЗДРАВЛЯЕМ! 🎉\n\n"
                    "🏪 Вы открыли собственную торговую фирму!\n\n"
                    "Ваши навыки торговли позволили вам стать бизнесменом. "
                    "Теперь вы владелец успешной компании!\n\n"
                    f"📊 Ваши достижения:\n"
                    f"• Статус: {STATUS_NAMES[p.status]}\n"
                    f"• Репутация: {p.reput}\n"
                    f"• Навык торговли: {p.skill[3]}\n"
                    f"• Стартовый капитал: ${p.money}\n\n"
                    "Игра окончена! Вы достигли одной из лучших концовок!"
                    + self._final_stats()  # C++ 1201: final()
                )
            }
        else:
            return {"error": "❌ Неизвестный тип предложения"}

    def quit_job(self) -> str:
        """Уволиться по собственному (C++ меню 'J' case 2 -> newjob(0,0,0),
        FIDO.CPP:2697): расчёт за отработанные дни (wdays>7), сброс работы.
        Штрафов репутации/навыка/настроения в оригинале НЕТ."""
        p = self.state.player

        if p.wprof == 0:
            return "❌ Вы не работаете"

        old_job = PROF_NAMES[p.wprof]

        # C++ newjob(0,0,0): расчёт, если wdays>7
        payout_msg = ""
        if p.wdays > 7:
            final_pay = int(p.income * float(p.wdays % 30) / 30)
            p.money += final_pay
            payout_msg = f"\n💵 Выплата за отработанные дни: ${final_pay}"

        # C++ newjob: ftime+=wtime; wtime=0; ftime-=0; сбросы
        p.ftime += p.wtime
        p.wtime = 0
        p.wprof = 0
        p.income = 0
        p.wdays = 0
        p.osreq = 0
        p.wdate = Date(1, 1, 1980)  # C++: wdate=0

        return f"📕 Вы уволились с работы: {old_job}{payout_msg}"

    def _rndn(self, x: int) -> int:
        """C++ random(x) = 0..x-1; x<=0 -> 0 (защита для прямых вызовов)."""
        return random.randint(0, x - 1) if x > 0 else 0

    def make_proposal(self, i: int) -> str:
        """Рисковое деловое предложение (C++ proposal(), FIDO.CPP:1250-1310).
        Триггер — netmail::event (1339): _rnd(skill[i]>>6) && !random(10).
        case 1 «взлом»: gонорар random(skill[1]*5)+100, d=random(5)+2 дней;
        case 2 «железо»: gонорар random(4)*10+20, d=1;
        case 3 «бизнес»: взнос random(skill[3])*5+50, возврат взнос*(2+random(4)),
        d=random(4)+2.
        Адаптация бота: yn() в C++ — двухфазно: здесь предложение показывается
        (state.pending_proposal), ответ — answer_proposal(accept)."""
        p = self.state.player
        st = self.state
        frm = ["Don Carleone", "Vasya Pupkin", "Sergey Mavrodi"][i - 1]
        pay = 0
        if i == 1:
            summ = self._rndn(p.skill[1] * 5) + 100  # C++: random(skill[1]*5)+100
            d = self._rndn(5) + 2                    # C++: random(5)+2
            text = (f"Есть деловое предложение для крутого хакера.\n"
                    f"Надо взломать кой-какую защиту. Плачу ${summ}.")
        elif i == 2:
            summ = self._rndn(4) * 10 + 20  # C++: random(4)*10+20
            d = 1
            text = f"Я слышал, вы можете компьютер наладить. За ${summ} возьметесь?"
        else:
            pay = self._rndn(p.skill[3]) * 5 + 50   # C++: random(skill[3])*5+50
            summ = pay * (2 + self._rndn(4))        # C++: pay*(2+random(4))
            d = self._rndn(4) + 2                   # C++: random(4)+2
            text = (f"Предлагаю выгодный совместный бизнес.\n"
                    f"Вложив всего ${pay}, вы получите ${summ}!")
        st.pending_proposal = {"i": i, "summ": summ, "pay": pay, "d": d}
        return (f"💼 {frm} пишет:\n\n{text}\n\n"
                f"Вы принимаете предложение? (да/нет)")

    def answer_proposal(self, accept: bool) -> str:
        """Ответ на предложение (C++ proposal(): yn + исход, FIDO.CPP:1270-1310).
        Отказ: C++ продолжает цикл i в netmail::event (1339: if (proposal(i))
        break — при return 0 цикл идёт дальше) — верный перенос: после отказа
        «крутится» следующее сработавшее предложение (i+1..3).
        Согласие: Down+=d; money-=pay (1272-1273); «Напряженный труд занял
        d дней»; while (d) {newday(); d--;} (1276-1278) — в боте d вызовов
        end_day (каждый уменьшает Down, как C++ newday, FIDO.CPP:2535);
        затем исход:
        case 1: random(summ)>skill[1]*2 — провал (гонорара НЕТ, skill-5..0);
          !_rnd(skill[1]>>7) — «неприятности» (гонорар отрицательный, skill-10..0);
          иначе успех (skill+0..4) и money+=summ;
        case 2: !_rnd(skill[2]>>7) — провал (без оплаты); иначе успех
          (skill+0..4, money+=summ);
        case 3: random(pay)>skill[3]*2 — «плакали денежки» (взнос потерян);
          !_rnd(skill[3]>>7) — «честный бизнес...» (summ отрицательный);
          иначе успех; money+=summ (кроме провала)."""
        st = self.state
        pend = st.pending_proposal
        if not pend:
            return "❌ Нет активного предложения"
        p = st.player
        i = pend["i"]

        if not accept:
            st.pending_proposal = None
            frm = ["Don Carleone", "Vasya Pupkin", "Sergey Mavrodi"][i - 1]
            # C++ 1339: после отказа цикл продолжается по следующим навыкам
            for j in range(i + 1, 4):
                if (self._rnd0(p.skill[j] >> 6)
                        and random.randint(0, 9) == 0):
                    return (f"🚪 Вы отказались от предложения {frm}.\n\n"
                            + self.make_proposal(j))
            return f"🚪 Вы отказались от предложения {frm}."

        st.pending_proposal = None
        summ, pay, d = pend["summ"], pend["pay"], pend["d"]
        result = []

        # C++ 1272-1273: Down+=d; you.money-=pay
        st.Down += d
        p.money -= pay
        # C++ 1274-1275: «Напряженный труд занял %d дней...»
        result.append(f"😓 Напряженный труд занял "
                      f"{d} {self._plural(d, 'день', 'дня', 'дней')}...")

        # C++ 1276-1278: newdayf=1; while (d) {newday(); d--;}
        for _ in range(d):
            if st.game_over:
                break
            self.end_day()
        if st.game_over:
            return self._game_over_message()

        # Исход (C++ 1281-1305)
        if i == 1:
            if self._rndn(summ) > p.skill[1] * 2:
                # провал: C++ break — гонорар не платят
                p.skill[1] -= random.randint(0, 4)  # random(5)
                result.append("🔴 Ничего не вышло. Защита оказалась слишком "
                              "сложной для вас.\nЭто не пойдет на пользу "
                              "вашей профессиональной репутации.")
            else:
                if not self._rnd0(p.skill[1] >> 7):
                    result.append(f"🔴 У вас крупные неприятности. Те, чью "
                                  f"защиту вы ломали, пожелали узнать, кто "
                                  f"это такой умный, и им это удалось. "
                                  f"Придется вам заплатить им ${summ}, и "
                                  f"считайте, что дешево отделались!")
                    summ = -summ
                    p.skill[1] -= random.randint(0, 9)  # random(10)
                else:
                    p.skill[1] += random.randint(0, 4)  # random(5)
                    result.append("🟢 Нет такой защиты, которую нельзя "
                                  "было бы сломать!")
                p.money += summ
        elif i == 2:
            if not self._rnd0(p.skill[2] >> 7):
                p.skill[2] -= random.randint(0, 4)  # random(5)
                result.append("🔴 Вам не удалось совладать с железом "
                              "заказчика.\nЭто не пойдет на пользу вашей "
                              "профессиональной репутации.")
            else:
                p.skill[2] += random.randint(0, 4)  # random(5)
                result.append("🟢 Не так страшно кривое железо, как кривые "
                              "руки...\nК счастью, вы этим не страдаете!")
                p.money += summ
        else:  # i == 3
            if self._rndn(pay) > p.skill[3] * 2:
                # провал: C++ break — возврат потерян
                p.skill[3] -= random.randint(0, 4)  # random(5)
                result.append("🔴 Плакали ваши денежки...")
            else:
                if not self._rnd0(p.skill[3] >> 7):
                    result.append(f"🔴 Пора бы знать, что честный бизнес "
                                  f"таких прибылей не приносит. Те, кого вы "
                                  f"пытались кинуть, оказались не лохами, и "
                                  f"теперь вам придется заплатить им "
                                  f"${summ}!")
                    summ = -summ
                    p.skill[3] -= random.randint(0, 9)  # random(10)
                else:
                    p.skill[3] += random.randint(0, 4)  # random(5)
                    result.append("🟢 Дело было рискованным, но риск себя "
                                  "оправдал.")
                p.money += summ

        result.append(f"💰 Деньги: ${p.money}")
        return "\n".join(result)

    def check_army_draft(self) -> str:
        """Проверка автоматического призыва в январе/июне"""
        p = self.state.player
        month = self.state.D.month()
        days_from_start = self.state.D - self.state.SD

        # Если временная отсрочка, прошло >2 месяцев, и январь или июнь
        if (month == 1 or month == 6) and p.army == 2 and days_from_start > 60:
            p.army = 3  # Становимся призывником
            return "⚠️ Ваша отсрочка от армии истекла. Теперь вы призывник!"

        return ""

    def check_military_office(self) -> dict:
        """Проверка вызова в военкомат в апреле/октябре"""
        p = self.state.player
        month = self.state.D.month()

        # Проверка: призывник, апрель или октябрь, шанс 1 из 7
        if p.army == 3 and (month == 4 or month == 10) and random.randint(0, 6) == 0:
            # Если стабильная страна - сразу армия
            if self.state.Stable:
                return {
                    "drafted": True,
                    "message": "🪖 *Пришла повестка на бумажку!!!*\n\nСобирай свои вещи - нужно в военкомат идти...\n\n❌ Тебя забрали в армию.\n\n*ИГРА ОКОНЧЕНА*"
                }
            else:
                # Нестабильная страна - можно попытаться откосить
                return {
                    "drafted": False,
                    "military_office": True,
                    "message": "🪖 *Пришла повестка на бумажку!!!*\n\nСобирай свои вещи - нужно в военкомат идти...\n\nВыберите действие:"
                }

        return {"drafted": False, "military_office": False}

    def military_office_bribe(self, amount: int) -> dict:
        """Взятка в военкомате (C++ FIDO.CPP:2338-2353):
        деньги берутся сотнями (k = amount/100, money -= k*100);
        ДВА независимых броска: _rnd(k)>=20 — полное освобождение (army=0);
        иначе _rnd(k)>5 — отсрочка (army=2); иначе — конец игры."""
        p = self.state.player

        # Проверка денег
        if p.money < amount:
            return {"error": "❌ Недостаточно денег!"}

        # Списываем деньги (C++: k — в сотнях, money -= k*100)
        k = amount // 100
        p.money -= k * 100

        if k <= 0:
            # C++: _rnd(0)=0 — обе проверки провалены
            self.state.game_over = "army"
            return {
                "success": False,
                "message": "❌ Попытка не удалась! Ты не смог договориться...\n\n"
                           "🪖 *Тебя забрали в армию.*\n\n*ИГРА ОКОНЧЕНА*"
            }

        # C++: if (_rnd(k)>=20) army=0; else if (_rnd(k)>5) army=2; else oblom
        if self._rnd0(k) >= 20:
            p.army = 0
            return {
                "success": True,
                "freed": True,
                "message": "✅ Отстань, не приставай ко мне и нас нисколько!\n\n"
                           "🎉 *Вы полностью освобождены от армии!*"
            }
        elif self._rnd0(k) > 5:
            p.army = 2
            return {
                "success": True,
                "freed": False,
                "message": "⏳ Ладно, тебя оставим на следующий призыв.\n\n"
                           "⚠️ Вы получили временную отсрочку."
            }
        else:
            # Провал - армия (C++: goto oblom -> quit(2))
            self.state.game_over = "army"
            return {
                "success": False,
                "message": "❌ Попытка не удалась! Ты не смог договориться, "
                           "и вот итог твой...\n\n🪖 *Тебя забрали в армию.*\n\n"
                           "*ИГРА ОКОНЧЕНА*"
            }

    def military_office_friends(self) -> dict:
        """Помощь друзей в военкомате (C++ FIDO.CPP:2354-2357):
        if (_rnd(friends)) — «на сей раз отстанешь» (army НЕ меняется,
        в следующем апреле/октябре повестка может прийти снова);
        иначе — конец игры."""
        p = self.state.player

        # C++: if (_rnd(you.friends)) {отсрочка-болтовня; break;} else oblom
        if self._rnd0(p.friends):
            return {
                "success": True,
                "message": "✅ На сей раз ты не досидишься, но позже тебе "
                           "позвонят снова потом...\n\n"
                           "⚠️ Повестка может прийти снова (армия не списана)."
            }
        else:
            self.state.game_over = "army"
            return {
                "success": False,
                "message": "❌ Нет, никто не смог тебя спасти...\n\n"
                           "🪖 *Тебя забрали в армию.*\n\n*ИГРА ОКОНЧЕНА*"
            }

    def mailtime(self) -> list:
        """Обработка почты и эхоконференций (C++ mailtime, FIDO.CPP:2202-2285).
        Вызывается ежедневно из end_day."""
        p = self.state.player
        st = self.state
        events = []
        lost = 0

        # 1. Сброс времени и приток софта на BBS (C++ 2206-2207)
        for bbs in st.bbses:
            bbs.time = bbs.mxtime
            bbs.soft += random.randint(0, 150 * (bbs.modem + 1))

        # 2. Обработка эхоконференций (C++ 2208-2262)
        for i, echo in enumerate(st.echoes):
            # Сброс [+] раз в месяц: модератор «прощает» (C++ 2209-2213)
            if (st.D.day() == st.SD.day() and echo.stat != 2
                    and echo.izverg and random.randint(0, 3) == 0):
                echo.plus = 0
                events.append(f"✅ Модератор {echo.name} простил вам старые [+]")

            # Снижение счётчика read на 25 (C++ 2214)
            echo.read = max(0, echo.read - 25)

            if echo.stat:  # Активное эхо
                if not st.Down:
                    if echo.stat == 2:
                        # Модерируемое эхо (C++ 2218-2225)
                        if not echo.read:
                            # Не читали — трафик падает (C++ 2219, int-усечение)
                            echo.traf = int(echo.traf *
                                            (5.0 - st.Style + random.randint(0, 4)) / 10)
                        if echo.traf <= 2:
                            # Эхо закрылось: delecho(i); chmood(-10);
                            # chrep(-4-Style) (C++ 2220-2223)
                            events.append(f"❌ Модерируемая эхо {echo.name} "
                                          f"закрылась! Траффик упал до 0.")
                            if i > 10:
                                # C++ delecho: своё эхо — moder--
                                p.moder = max(0, p.moder - 1)
                            st.echoes.pop(i)
                            self.chmood(-10)
                            self.chrep(-4 - st.Style)
                            break
                    else:
                        # Обычные эхо (C++ 2226-2231)
                        if i:
                            echo.traf += random.randint(-3, 2)
                            if echo.traf <= 2:
                                echo.traf = random.randint(5, 9)
                        # C++ 2228-2230: (mark<2 || points) && _rnd(new1)+1>newm
                        # -> moderatorial()
                        if ((echo.mark < 2 or p.points)
                                and self._rnd0(echo.new1) + 1 > echo.newm):
                            ev = self._moderatorial(echo)
                            if ev:
                                events.append(ev)

                    # Сообщение в NETMAIL от прочитанного (C++ 2232-2233)
                    if (i and self._rnd0(echo.new1) + 1 > echo.newm
                            and self._rnd0(st.Style)):
                        st.echoes[0].msg += 1
                        st.echoes[0].newm += 1
                        st.echoes[0].new1 += 1

                    # Ограничение трафика (C++ 2234-2235: echodescr[i]!=NULL
                    # — только для 11 встроенных эхо)
                    if i <= 10 and echo.traf // 2 >= 1000:
                        echo.traf = 1800

                    # Новые сообщения (C++ 2236-2237)
                    echo.newm += echo.traf // 2
                    echo.msg += echo.traf // 2

                    # Лимиты сообщений (C++ 2238-2243)
                    lim = (echo.traf // 200 + 1) * 100
                    if echo.msg > lim:
                        echo.msg = lim
                    if echo.newm > lim:
                        if echo.mark < 2:
                            lost += echo.newm - lim
                        echo.newm = lim

                    echo.new1 = echo.newm
            else:
                # Неактивное эхо (C++ 2247-2261)
                if echo.dl == st.D:
                    echo.plus = 0

                # Поинты просят подписки (C++ 2249-2259)
                if (self._rnd0(p.points) > self._rnd0(16) and echo.plus < 3
                        and not st.Down and i > 1):
                    events.append(f"📡 Поинты просят подписаться на {echo.name}")
                    # C++ auto_[0]: 0=меню (в боте — только уведомление),
                    # 1=авто-подписка, 2=нет
                    if st.auto_[0] == 1:
                        self.link_echo(i)
                    if not echo.stat and st.auto_[0] == 1:
                        # Отказ/неудача — поинты уходит (C++ 2256-2259):
                        # points *= (8-_rnd(7))/10; local.traf масштабируется;
                        # chrep(-потеря*(5+random(2)))
                        d = p.points
                        p.points = int(d * (8 - self._rnd0(7)) / 10.0)
                        if d:
                            st.echoes[1].traf = int(st.echoes[1].traf * p.points / d)
                        lost_pts = d - p.points
                        if lost_pts:
                            self.chrep(-lost_pts * (5 + random.randint(0, 1)))
                        events.append(f"😞 Поинты вас покинули: {d} -> {p.points}")

        # C++ 2263: if (Down) goto all — пропускаем всё до строки 2284
        if not st.Down:
            # 3. Потерянные сообщения (C++ 2264-2267)
            if lost:
                mood_loss = (self._rnd0(lost) >> 1) % 30
                self.chmood(-mood_loss)
                events.append(f"😢 Вы не успели прочесть все письма, "
                              f"и это портит ваше настроение (-{mood_loss})")

            # (C++ 2268: chktrf(traf) — мёртвый код: traf всегда 0)

            # 4. Уведомление о непрочитанных (C++ 2269-2270: status && !Down
            #    -> echread(0) — в оригинале это ОТКРЫТИЕ интерфейса читалки
            #    (au=0: поиск эха с newm && mark<2, затем интерактивный выбор);
            #    игрок читает вручную. Бот-адаптация: уведомление.)
            if p.status:
                unread = [e.name for e in st.echoes
                          if e.stat and e.newm and not (e.mark & 2)]
                if unread:
                    shown = ", ".join(unread[:5])
                    more = "..." if len(unread) > 5 else ""
                    events.append(f"📬 Непрочитанные эха: {shown}{more}")

            # 5. Настроение от поинтов (C++ 2271: chmood(_rnd(points>>3)))
            self.chmood(self._rnd0(p.points >> 3))

            # 6. Софт для своих BBS (C++ 2272-2282: incsoft + вирус + время)
            if p.sysop:
                soft_kb = random.randint(0, 150 * (p.modem + 1))
                soft_kb = self.incsoft(soft_kb)
                if soft_kb > 0 and random.randrange(soft_kb) < (soft_kb >> 3):
                    p.virus += 1
                spent = int(soft_kb * 0.1 + random.randint(0, 19))
                st.Time -= spent
                if st.Time < 0:
                    mood_loss = (self._rnd0(-st.Time) >> 1) % 30
                    self.chmood(-mood_loss)
                    events.append(f"😢 Вы не успели следить за своим BBS, "
                                  f"и это портит настроение (-{mood_loss})")
                    st.Time = 1

        # C++ 2284: if (Time<6*60) tired += (6*60-Time)/60
        if st.Time < 6 * 60:
            p.tired += (6 * 60 - st.Time) / 60.0

        return events

    def _moderatorial(self, echo) -> str:
        """C++ echo::moderatorial (FIDO.CPP:1304-1326): шанс
        prob[Style]*izverg*(1+_rnd(points)/32); plus++; chrep(-2),
        при plus==3 — отключение на 92 дня и chrep(-7); chmood(-(2<<plus)).
        prob[]={0,1,4,8} по Style."""
        st = self.state
        p = st.player
        PROB = [0, 1, 4, 8]
        chance = PROB[st.Style] * echo.izverg * (1 + self._rnd0(p.points) / 32.0)
        if random.randint(0, 99) < chance:
            echo.plus += 1
            st.pluses += 1  # C++ 1310: pluses++ (статистика для final())
            d = -2
            if echo.plus == 3:
                echo.stat = 0
                echo.dl = st.D + 92
                d -= 5
                msg = (f"🔴 [!!!] Модератор {echo.name} отключил вас "
                       f"до {echo.dl.day()}.{echo.dl.month()}.{echo.dl.year()}!")
            elif echo.plus == 1:
                msg = f"⚠️ [+] от модератора {echo.name}!"
            else:
                msg = f"⚠️ [++] от модератора {echo.name}! Будьте осторожнее!"
            self.chrep(d)
            self.chmood(-(2 << echo.plus))
            return msg
        return ""

    def check_economic_crisis(self) -> list:
        """Экономические кризисы (C++ newday, FIDO.CPP:2406-2420) — только
        в нестабильной стране (!Stable):
        финансы 1/60 (money>300): l=lrandom(money>>1)+50,
          chmood(-l/money*32) — по СТАРЫМ деньгам, затем money-=l;
        работа 1/50: wdays=0, chmood(-10), newjob(0,0,0) — wdays обнулён ДО
          newjob, поэтому расчёт за дни НЕ начисляется;
        иначе (else-if) урезание зарплаты 1/40: k=random(50)+1,
          chmood(-(k>>2)), income*=1-k/100."""
        p = self.state.player
        st = self.state
        events = []

        # Кризисы только в нестабильной стране (C++ 2406)
        if st.Stable:
            return events

        # 1. Финансовый кризис (C++ 2407-2410)
        if random.randint(0, 59) == 0 and p.money > 300:
            loss = self.lrandom(p.money >> 1) + 50  # C++: lrandom(money>>1)+50
            # C++ 2409: chmood(-l/you.money*32.0) — ДО money-=l (старые деньги)
            mood_loss = int(loss / p.money * 32.0)
            self.chmood(-mood_loss)
            p.money -= loss
            events.append(f"💥 *Финансовый кризис!*\n\n"
                          f"Из-за финансового кризиса вы потеряли ${loss}\n"
                          f"😢 Настроение: -{mood_loss}")

        # 2/3. Кризисы на работе (C++ 2411-2419: вложенные if/else-if)
        if p.wprof:
            if random.randint(0, 49) == 0:
                # Увольнение (C++ 2412-2415): wdays=0; chmood(-10); newjob(0,0,0)
                old_job = PROF_NAMES[p.wprof]
                p.wdays = 0  # C++ 2414: обнуляется ДО newjob — расчёта нет
                self.chmood(-10)
                self.quit_job()  # = newjob(0,0,0): ftime+=wtime, сбросы
                events.append(f"💥 *Экономический кризис!*\n\n"
                              f"Из-за экономического кризиса ваша фирма закрылась,\n"
                              f"и вы потеряли работу ({old_job})!\n"
                              f"😢 Настроение: -10")
            elif random.randint(0, 39) == 0:
                # Урезание зарплаты (C++ 2416-2418)
                percent = random.randint(1, 50)  # C++: random(50)+1
                old_income = p.income
                p.income = int(p.income * (1 - percent / 100.0))  # C++: income*=1-k/100.0
                mood_loss = percent >> 2  # C++: k>>2
                self.chmood(-mood_loss)
                events.append(f"💥 *Экономический кризис!*\n\n"
                              f"Из-за экономического кризиса ваша зарплата уменьшена на {percent}%\n"
                              f"💰 Было: ${old_income}/мес → Стало: ${p.income}/мес\n"
                              f"😢 Настроение: -{mood_loss}")

        return events

    def check_work_events(self) -> str:
        """Случайные события на работе (премии и штрафы)"""
        p = self.state.player

        # Только если работаем
        if not p.wprof:
            return ""

        # Шанс 1 из 20
        if random.randint(0, 19) != 0:
            return ""

        # Проверка работал ли сегодня (упрощенно - если есть рабочее время)
        if self.state.Time > p.wtime:
            # Случайное событие. Зарплата не может быть отрицательной:
            # верхняя граница диапазона и результат подстраховываются
            hi = max(5, p.income // 20 + 5)
            if random.randint(0, 1) == 0:
                # Премия
                bonus = random.randint(5, hi)
                p.income += bonus
                return (f"💼 *Работа*\n\n"
                       f"✅ Из-за вашей квалификации вас наградили повышением -\n"
                       f"вам подняли зарплату на ${bonus}!\n"
                       f"💰 Новая зарплата: ${p.income}/мес")
            else:
                # Штраф
                penalty = random.randint(5, hi)
                p.income = max(0, p.income - penalty)
                return (f"💼 *Работа*\n\n"
                       f"⚠️ Остальные стали ругаться на вашей работе.\n"
                       f"Вам зарплату уменьшили на ${penalty}!\n"
                       f"💰 Новая зарплата: ${p.income}/мес")

        return ""

    def buy_software(self, soft_type: int) -> dict:
        """
        Покупка софта (C++ buysoft(), FIDO.CPP:2056-2106)
        soft_type: 0=Антивирус ($10), 1=Софт для работы, 2=Игрушки
        C++: Time -= 2 часа (осмотр); n = random(5)+1 предложений;
        объём = 5 + random(200/i) МБ; цена (Stable) =
        объём*(5-2i+random(3))/i/2 + random(5)+1, иначе random(10)+10.
        """
        p = self.state.player

        # Проверка времени (C++ 2064: Time < 2*60+5 — «Сегодня не успеем...»)
        if self.state.Time < 2 * 60 + 5:
            return {"error": "❌ Сегодня не успеем..."}

        # Списываем базовое время (C++ 2065)
        self.state.Time -= 2 * 60

        # Генерация предложений
        if soft_type == 0:
            # Антивирус — фиксированная цена $10 (C++ 2072)
            offers = [{"price": 10, "volume": 0, "name": "Антивирус"}]
        else:
            # C++ 2074: n = random(5)+1
            num_offers = random.randint(1, 5)
            offers = []
            for _ in range(num_offers):
                # C++ 2077: vars[k][1] = 5 + random(200/i), i = 1 или 2
                volume = 5 + random.randint(0, 200 // soft_type - 1)

                # C++ 2078: Stable — цена от объёма; иначе random(10)+10
                if self.state.Stable:
                    price = int(volume * (5 - soft_type * 2 + random.randint(0, 2))
                                / soft_type / 2.0 + random.randint(0, 4) + 1)
                else:
                    price = random.randint(10, 19)

                soft_name = "Софт для работы" if soft_type == 1 else "Игрушки"
                offers.append({"price": price, "volume": volume, "name": soft_name})

        return {"offers": offers, "type": soft_type}

    def purchase_software(self, soft_type: int, offer_idx: int, price: int, volume: int) -> str:
        """Покупка конкретного софта (C++ buysoft 2087-2099):
        decmoney + soft += объём*1024 + Time -= 3+random(3);
        антивирус: antiv=D; рабсофт: навык += (объём>>4)*random(3);
        игрушки: chmood((объём>>5)*(random(3)+4))."""
        p = self.state.player

        # Проверка денег (C++ 2088)
        if p.money < price:
            return "❌ У вас не хватает денег"

        # Проверка места на диске (C++ 2090-2091)
        volume_kb = volume * 1024
        from models import OS_INFO
        os_size = OS_INFO[p.os]["size"] if p.os < len(OS_INFO) else 0
        if p.soft + os_size + volume_kb > p.hdspace:
            return "❌ У вас не хватает места на винте"

        # Списываем деньги (C++ 2092: decmoney)
        p.money -= price

        # Устанавливаем софт (C++ 2092)
        p.soft += volume_kb

        # Time -= 3+random(3) — для всех видов (C++ 2093)
        time_spent = 3 + random.randint(0, 2)
        self.state.Time -= time_spent

        if soft_type == 0:
            # Антивирус (C++ 2095: antiv=D) — копия даты, не ссылка!
            p.antiv = self.state.D.clone()
            return (f"✅ *Антивирус куплен!*\n\n💰 Потрачено: ${price}\n"
                    f"⏱ Времени затрачено: {time_spent}мин\n"
                    f"🛡 Антивирус обновлён до текущей даты")
        elif soft_type == 1:
            # Софт для работы (C++ 2096: skill[k] += (объём>>4)*random(3))
            prof = p.wprof if p.wprof else 1
            skill_gain = (volume >> 4) * random.randint(0, 2)
            p.skill[prof] += skill_gain

            result = (f"✅ *Софт для работы куплен!*\n\n"
                      f"💰 Потрачено: ${price}\n"
                      f"💾 Установлено: {volume}MB\n"
                      f"⏱ Времени затрачено: {time_spent}мин")
            if skill_gain > 0:
                result += f"\n📈 Навык {PROF_NAMES[prof]}: +{skill_gain}"
            return result
        else:
            # Игрушки (C++ 2098: chmood((объём>>5)*(random(3)+4)))
            mood_gain = (volume >> 5) * (random.randint(0, 2) + 4)
            self.chmood(mood_gain)

            return (f"✅ *Игрушки куплены!*\n\n"
                    f"💰 Потрачено: ${price}\n"
                    f"💾 Установлено: {volume}MB\n"
                    f"⏱ Времени затрачено: {time_spent}мин\n"
                    f"😊 Настроение: +{mood_gain}")

    def check_friends_change(self) -> str:
        """Изменение количества друзей в зависимости от стиля общения"""
        p = self.state.player

        if self.state.Style == 3:
            # Флейм - теряем друзей
            if random.randint(0, 19) == 0 and p.friends > 0:
                p.friends -= 1
                return "😢 Из-за вашего агрессивного стиля общения вы потеряли друга!"
        else:
            # Нормальное общение - заводим друзей
            if random.randint(0, self.state.Style) != 0 and random.randint(0, 15) == 0:
                p.friends += 1
                return "😊 Вы завели нового друга в эхоконференции!"

        return ""

    def check_life_events(self) -> list:
        """Случайные события в жизни.
        В C++ newday из ежедневных «жизненных» событий есть ТОЛЬКО просьба
        друга одолжить денег (FIDO.CPP:2381-2388). Кражи/находки — изобретение
        Python-адаптации, в оригинале их нет — удалены ради 100% паритета."""
        p = self.state.player
        events = []

        # 1. Друг просит занять денег У ВАС (C++ newday, FIDO.CPP:2381-2388):
        # день < 20, random(10) < _rnd(friends), денег > 100;
        # согласие (yn, авто-решение через автопилот auto_[1]): money -= l,
        # debt -= l (девят уходит в минус: вам должны), +chrep(random(3)+1);
        # отказ: lrandom(money/l) > 8 — друг обижается (friends--)
        if (self.state.D.day() < 20 and p.money > 100
                and random.randint(0, 9) < self._rnd0(p.friends)):
            loan = self.lrandom(p.money >> 3) + 5  # C++: lrandom(money>>3)+5
            auto = self.state.auto_[1]
            if auto == 1:
                answer = True   # автопилот «Да»
            elif auto == 2:
                answer = False  # автопилот «Нет»
            else:
                # Адаптация бота: yn-вопрос заменяется вероятностным решением
                answer = random.random() < 0.7
            if answer:
                p.money -= loan
                p.debt -= loan
                self.chrep(random.randint(1, 3))  # C++: chrep(random(3)+1)
                events.append(f"🤝 *Друзья*\n\nДруг занял у вас ${loan} до конца месяца")
            else:
                events.append("😒 *Друзья*\n\nВы отказали другу одолжить денег...\n"
                              "Друг обиделся...")
                # C++: if (lrandom(money/l) > 8) friends--
                ratio = p.money // loan if loan else 0
                if ratio > 0 and self.lrandom(ratio) > 8:
                    p.friends -= 1
                    events.append("💔 Вы потеряли друга из-за отказа!")

        # (Кражи и находки — НЕ из оригинала C++; ежедневных механик там нет)

        return events

    def send_echo_message(self, echo_idx: int, message_type: str) -> str:
        """Отправка сообщения в эхоконференцию"""
        p = self.state.player

        if echo_idx < 0 or echo_idx >= len(self.state.echoes):
            return "❌ Неверный индекс эхо!"

        echo = self.state.echoes[echo_idx]

        # Проверка подключения к эхо
        if echo.stat == 0:
            return f"❌ Вы не подключены к эхо {echo.name}!"

        # Проверка времени (минимум 10 минут)
        if self.state.Time < 10:
            return "❌ Недостаточно времени! (нужно минимум 10 минут)"

        # Списываем время
        time_spent = random.randint(10, 30)
        self.state.Time -= time_spent

        # Увеличиваем счетчик прочитанных сообщений
        echo.read += 1

        # Случайно увеличиваем навык
        if message_type == "technical":
            prof = random.randint(1, 3)
            skill_gain = random.randint(0, 2)
            p.skill[prof] += skill_gain
            skill_msg = f"\n📈 Навык {PROF_NAMES[prof]}: +{skill_gain}" if skill_gain > 0 else ""
        else:
            skill_msg = ""

        # Увеличиваем настроение
        mood_gain = random.randint(1, 5)
        p.mood += mood_gain

        return (f"✅ *Сообщение отправлено в {echo.name}!*\n\n"
               f"⏱ Времени затрачено: {time_spent}мин\n"
               f"😊 Настроение: +{mood_gain}"
               f"{skill_msg}")

    def moderate_echo(self, echo_idx: int, action: str) -> str:
        """Модерирование эхоконференции (для статуса >= 2)"""
        p = self.state.player

        # Проверка статуса
        if p.status < 2:
            return "❌ Модерирование доступно только для Node и выше!"

        if echo_idx < 0 or echo_idx >= len(self.state.echoes):
            return "❌ Неверный индекс эхо!"

        echo = self.state.echoes[echo_idx]

        # Проверка что мы модератор этой эхо
        if echo.stat != 2:
            return f"❌ Вы не модератор эхо {echo.name}!"

        if action == "info":
            # Информация о модерировании
            return (f"📋 *Модерирование {echo.name}*\n\n"
                   f"📊 Сообщений: {echo.msg}\n"
                   f"📈 Новых: {echo.newm}\n"
                   f"📡 Траффик: {echo.traf}KB\n"
                   f"⚖️ Враждебность: {echo.izverg}\n\n"
                   f"Как модератор вы можете управлять эхоконференцией.")

        return "❌ Неизвестное действие!"

    def check_game_over(self) -> Optional[str]:
        """Проверка условий окончания игры"""
        p = self.state.player

        # Проверка критического долга
        if p.debt > 5000:
            return (f"💀 *GAME OVER*\n\n"
                   f"Ваш долг достиг критического уровня: ${p.debt}\n"
                   f"Коллекторы пришли за вами...\n\n"
                   f"Игра окончена.")

        # Проверка критического настроения (депрессия)
        if p.mood <= 0:
            return (f"💀 *GAME OVER*\n\n"
                   f"Ваше настроение упало до критического уровня.\n"
                   f"Депрессия победила...\n\n"
                   f"Игра окончена.")

        return None

    def check_status_upgrade(self, answers=None) -> Optional[str]:
        """Повышение статуса (C++ меню 'U' case 4, FIDO.CPP:2828-2901):
        User->Point: «свежие» чтения *POINT (newinfo(2)), reput>32, тест из 3
        вопросов; Point->Node: reput>128, чек-лист 21 пункта;
        Node->NC: только в мае, reput>1000 — финальная победа.
        Адаптация бота: экзамен в два шага — первый вызов (answers=None)
        возвращает вопросы, второй (answers=...) проверяет ответы."""
        p = self.state.player
        st = self.state

        if st.game_over:
            return self._game_over_message()

        if p.status == 0:
            # ---- User -> Point ----
            if not self.newinfo(2):
                return (f"❌ Свежих чтений {st.echoes[2].name} нет!\n"
                        "Сначала прочитайте эту эхо (локально или через BBS)")
            if p.reput <= 32:
                return "❌ У вас мало репутации для этого статуса"
            if answers is None:
                qidx = random.sample(range(len(POINT_EXAM_QUESTIONS)), 3)
                st.pending_exam = {"type": "point", "qidx": qidx}
                parts = []
                for n, qi in enumerate(qidx, 1):
                    q, ans_list, _ = POINT_EXAM_QUESTIONS[qi]
                    options = "\n".join(f"   {k + 1}) {a}" for k, a in enumerate(ans_list))
                    parts.append(f"{n}) {q}\n{options}")
                return ("📝 Экзамен на статус Point — три вопроса:\n\n"
                        + "\n\n".join(parts)
                        + "\n\nОтветьте номерами (например, '2 1 3')")
            exam = st.pending_exam
            if not exam or exam.get("type") != "point":
                return "❌ Экзамен не начинается"
            st.pending_exam = None
            try:
                given = [int(a) for a in answers]
            except (TypeError, ValueError):
                return "❌ Неверный формат ответов"
            if len(given) != 3 or not all(1 <= g <= 3 for g in given):
                return "❌ Нужно ровно три ответа (номера 1-3)"
            qidx = exam["qidx"]
            if not all(given[n] == POINT_EXAM_QUESTIONS[qidx[n]][2] + 1
                       for n in range(3)):
                return "❌ Вы не сдали экзамен! Попробуйте ещё раз."
            p.status = 1
            self.chmood(2)  # C++: chmood(++status*2)
            # C++ 2842-2843: все эхо кроме нетмэйла/локалки — отключаются
            for e in st.echoes[2:]:
                e.stat = 0
            if len(st.echoes) >= 2:
                st.echoes[0].stat = 1
                st.echoes[1].stat = 1
            return ("🎉 Поздравляем! Вы стали POINT!\n"
                    "Открыта подписка на эхо и управление поинтами.\n"
                    "NETMAIL и LOCAL.PVT остаются подключены.")

        elif p.status == 1:
            # ---- Point -> Node ----
            if p.reput <= 128:
                return "❌ У вас мало репутации для этого статуса"
            if answers is None:
                st.pending_exam = {"type": "node"}
                items = "\n".join(f"{n + 1}) {s}"
                                  for n, (s, _) in enumerate(NODE_CHECKLIST, 1))
                return ("📋 Экзамен на статус Node — чек-лист данных станции.\n"
                        "Отметьте ВСЕ пункты, которые нод ОБЯЗАН указать:\n"
                        + items
                        + "\n\nПришлите номера обязательных пунктов "
                          "(например, '1 5 7 11 12 14 16 19 20')")
            exam = st.pending_exam
            if not exam or exam.get("type") != "node":
                return "❌ Экзамен не начинается"
            st.pending_exam = None
            try:
                given = {int(a) for a in answers}
            except (TypeError, ValueError):
                return "❌ Неверный формат ответов"
            correct = {n + 1 for n, (_, c) in enumerate(NODE_CHECKLIST) if c}
            if given != correct:
                return ("❌ Неверный чек-лист — вы не разбираетесь в основах "
                        "нодовской работы.")
            p.status = 2
            self.chmood(4)  # C++: chmood(++status*2)
            st.echoes[1].traf = 0
            st.echoes[1].stat = 1
            return ("🎉 Поздравляем! Вы стали NODE!\n"
                    "Открыто управление поинтами; трафик локалки сброшен.")

        elif p.status == 2:
            # ---- Node -> NC: только в мае, финальная победа ----
            if st.D.month() != 5:
                return "❌ Wahl NC: Выборы NC будут в мае"  # C++ 2895
            if p.reput <= 1000:
                return "❌ Недостаточно репутации для статуса NC"
            p.status = 3
            self.chmood(6)
            st.game_over = "victory"
            return self._game_over_message()

        return None

    def check_equipment_failure(self) -> Optional[str]:
        """Проверка поломки оборудования"""
        p = self.state.player
        failures = []

        # Проверка модема (если надёжность низкая)
        if p.modem >= 0 and p.mreli < 1000:
            if random.randint(1, 100) <= 5:  # 5% шанс поломки
                old_modem = p.modem
                p.modem = -1  # Сломался
                p.mreli = 32767  # Сброс надёжности
                failures.append(f"💥 Модем {MODEM_SPEEDS[old_modem]} bps сломался!")

        # Проверка компьютера
        if p.comp >= 0 and p.creli < 1000:
            if random.randint(1, 100) <= 5:
                old_comp = p.comp
                p.comp = -1
                p.creli = 32767
                failures.append(f"💥 Компьютер {COMPUTERS[old_comp]} вышел из строя!")

        # Проверка жёсткого диска
        if p.hd >= 0 and p.hreli < 1000:
            if random.randint(1, 100) <= 5:
                old_hd = p.hd
                p.hd = -1
                p.hreli = 32767
                failures.append(f"💥 Жёсткий диск {HDD_SIZES[old_hd]}MB сломался!")

        return "\n".join(failures) if failures else None

    def check_points_event(self) -> dict:
        """УСТАРЕЛО: ежедневных «событий с поинтами» в C++ нет.
        Пассивный набор поинтов реализован в PointEcho.event (точное эхо
        *POINT, C++ point::event); управление — set_max_points/disconnect_points
        (меню 'P', C++ FIDO.CPP:2734-2754)."""
        return {"available": False, "connected": 0,
                "reputation_gain": 0, "traffic_increase": 0}

    def get_points_info(self) -> dict:
        """Информация о поинтах (меню 'P'). C++: доступ с статуса Node (status>1)."""
        p = self.state.player

        if p.status < 2:
            return {"error": "❌ Управление поинтами доступно только со статуса Node!"}

        return {
            "current_points": p.points,
            "max_points": self.state.maxpnt if self.state.maxpnt > 0 else "не установлен",
            "can_set_max": self.state.echoes[2].stat != 0,
            "can_disconnect": p.points > 0
        }

    def set_max_points(self, max_points: int) -> str:
        """Лимит набираемых поинтов (C++ меню 'P' case 1, FIDO.CPP:2737-2744):
        нужна подключённая *POINT; nmbrscrl(&maxpnt, ..., 64, points) —
        значение в диапазоне [points, 64]."""
        p = self.state.player

        if p.status < 2:
            return "❌ Управление поинтами доступно только со статуса Node!"

        if not self.state.echoes[2].stat:
            return f"❌ Подпишитесь на эху {self.state.echoes[2].name}"

        if max_points < 0 or max_points > 64:
            return "❌ Лимит должен быть от 0 до 64 поинтов"

        if max_points <= p.points:
            return f"❌ Лимит ({max_points}) должен быть больше текущего количества поинтов ({p.points})"

        self.state.maxpnt = max_points

        return (f"✅ Установлен лимит подключения: {max_points} поинтов\n\n"
                f"📊 Текущее количество: {p.points}\n"
                f"📈 Ожидается подключение: {max_points - p.points} поинтов\n\n"
                f"💡 Новые поинты будут подключаться, читая *POINT (1/3 за чтение)")

    def disconnect_points(self, count: int) -> str:
        """Отключить поинты (C++ меню 'P' case 2, FIDO.CPP:2745-2752):
        k=старое; chrep((новое-старое)*(4+random(3))); local.traf*=новое/старое;
        maxpnt=0."""
        p = self.state.player

        if p.status < 2:
            return "❌ Управление поинтами доступно только со статуса Node!"

        if count <= 0:
            return "❌ Количество должно быть больше 0"

        if count > p.points:
            return f"❌ У вас всего {p.points} поинтов, нельзя отключить {count}"

        k = p.points  # C++ k = you.points (старое значение)
        new_points = p.points - count
        self.chrep((new_points - k) * (4 + random.randint(0, 2)))
        p.points = new_points

        if k:
            self.state.echoes[1].traf = int(self.state.echoes[1].traf * new_points / k)
        self.state.maxpnt = 0

        return (f"📉 Отключено поинтов: {count}\n"
                f"📊 Осталось: {p.points}\n"
                f"📧 Траффик в LOCAL.PVT уменьшен")
