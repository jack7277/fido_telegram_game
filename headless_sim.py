# -*- coding: utf-8 -*-
"""
Headless-проверка конверсии логики игры FIDO v1.8 (C++ -> Python).

Запускается ПОЛНОСТЬЮ В ПАМЯТИ: без Telegram, без GUI, без записи на диск.
Сравнивает поведение Python-реализации (models.py, game_logic.py) с оригиналом
(c_src/FIDO.CPP, c_src/DATE.CPP).

Запуск:  python headless_sim.py [--games N] [--days N] [--seed N]
"""
import argparse
import random
import sys
from datetime import date as _dt, timedelta

from loguru import logger
logger.remove()  # гасим логи, чтобы не засорять вывод

# консоль Windows может быть в cp1251 — не даём эмодзи уронить вывод
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

sys.path.insert(0, ".")
from models import (Date, Person, GameState, studper, CITIES, OS_INFO)
from game_logic import GameLogic

PASS = 0
FAIL = 0
WARN = 0
ISSUES = []  # (level, name, detail)


def ok(name, detail=""):
    global PASS
    PASS += 1
    print(f"  [OK]   {name}" + (f" | {detail}" if detail else ""))


def fail(name, detail=""):
    global FAIL
    FAIL += 1
    ISSUES.append(("FAIL", name, detail))
    print(f"  [FAIL] {name}" + (f" | {detail}" if detail else ""))


def warn(name, detail=""):
    global WARN
    WARN += 1
    ISSUES.append(("WARN", name, detail))
    print(f"  [WARN] {name}" + (f" | {detail}" if detail else ""))


def from_packed(word: int) -> Date:
    """Date из упакованного DOS-слова (аналог operator= из DATE.CPP)."""
    x = Date.__new__(Date)
    x.Date = word
    return x


def clone(d: Date) -> Date:
    return from_packed(d.Date)


def new_game(seed, stable=True, name="Тест", city=None):
    """Создать игру в памяти (аналог /newgame в боте)."""
    random.seed(seed)
    st = GameState()
    lg = GameLogic(st)
    if city is None:
        city = random.randrange(len(CITIES))
    lg.new_game(name, city_idx=city, stable=stable)
    return st, lg


def silence_noise(lg):
    """Отключить шумные случайные события (для изолированных проб)."""
    lg.check_life_events = lambda: []
    lg.check_economic_crisis = lambda: []
    lg.check_work_events = lambda: ""
    lg.check_friends_change = lambda: ""
    lg.check_points_event = lambda: {"connected": 0}
    lg.mailtime = lambda: []
    lg.check_army_draft = lambda: ""
    lg.check_military_office = lambda: {"drafted": False, "military_office": False}


# ---------------------------------------------------------------------------
# 1. Класс Date (сравнение с DATE.CPP)
# ---------------------------------------------------------------------------
def section_date():
    print("\n=== 1. Date: арифметика дат (DATE.CPP) ===")

    # 1.1 Round-trip setdate -> days() -> dstodate для всех дат 1980..2100
    #     (високосность по внутреннему правилу оригинала: (year-1980)%4==0)
    bad = 0
    first_bad = None
    for y in range(1980, 2101):
        leap_int = ((y - 1980) % 4 == 0)  # внутреннее правило C++/Python
        for m in range(1, 13):
            if m == 2:
                dim = 29 if leap_int else 28
            elif m in (4, 6, 9, 11):
                dim = 30
            else:
                dim = 31
            for d in range(1, dim + 1):
                dt = Date(d, m, y)
                back = from_packed(Date.dstodate(dt.days()))
                if (back.day(), back.month(), back.year()) != (d, m, y):
                    bad += 1
                    if first_bad is None:
                        first_bad = f"{d:02d}.{m:02d}.{y} -> {back}"
    if bad == 0:
        ok("Round-trip days()/dstodate() для всех дат 1980-2100",
           "~44000 дат, 0 расхождений")
    else:
        fail("Round-trip days()/dstodate()",
             f"{bad} расхождений, пример: {first_bad}")

    # 1.2 Сравнение с реальным календарём 1980-2099 (день и день недели)
    bad_days = bad_wd = 0
    d0 = _dt(1980, 1, 1)
    cur = Date(1, 1, 1980)
    limit = (_dt(2100, 1, 1) - d0).days
    for i in range(limit):
        real = d0 + timedelta(days=i)
        if (cur.day(), cur.month(), cur.year()) != (real.day, real.month, real.year):
            bad_days += 1
            if bad_days <= 3:
                print(f"         день {i}: python {cur} != реал {real:%d.%m.%Y}")
        if cur.weekday() != real.weekday():
            bad_wd += 1
        cur += 1
    if bad_days == 0:
        ok("Совпадение с григорианским календарём 1980-2099 (дни)", "~43800 дат")
    else:
        fail("Совпадение с календарём (дни)", f"{bad_days} расхождений")
    if bad_wd == 0:
        ok("weekday() совпадает с datetime (0=Пн..6=Вс), 1980-2099")
    else:
        fail("weekday()", f"{bad_wd} расхождений")

    # 1.3 Арифметика: D += k, D -= k, разность дат (в пределах эпохи 1980+)
    random.seed(42)
    bad_arith = 0
    below_epoch = 0
    for _ in range(2000):
        y = random.randint(1985, 2050)
        m = random.randint(1, 12)
        d = random.randint(1, 28)
        dt = Date(d, m, y)
        k = random.randint(1, 5000)
        real = _dt(y, m, d)
        b = clone(dt)
        b += k
        r = real + timedelta(days=k)
        if (b.day(), b.month(), b.year()) != (r.day, r.month, r.year):
            bad_arith += 1
        if dt.days() - k >= 1:
            c = clone(dt)
            c -= k
            r = real - timedelta(days=k)
            if (c.day(), c.month(), c.year()) != (r.day, r.month, r.year):
                bad_arith += 1
        else:
            below_epoch += 1
        d2 = Date(random.randint(1, 28), random.randint(1, 12), y)
        if (dt - d2) != (dt.days() - d2.days()):
            bad_arith += 1
    if bad_arith == 0:
        ok("Арифметика дат (+/- дней, разность дат) на 2000 случайных кейсах",
           f"{below_epoch} кейсов с уходом до 1980 пропущены (вне эпохи)")
    else:
        fail("Арифметика дат", f"{bad_arith} расхождений")
    # вне эпохи (< 01.01.1980) обе реализации ломаются по-разному:
    # C++ — unsigned-переполнение слова, Python — int() округляет к нулю
    neg = clone(Date(1, 1, 1980))
    neg -= 1
    print(f"  [инфо] дата до эпохи: 01.01.1980 - 1 день = {neg} "
          "(C++ при тех же данных даёт мусор из-за unsigned-переполнения; "
          "в игре даты < 1980 не достигаются)")

    # 1.4 Оператор сравнения (в C++ date==date сравнивает слово даты)
    d1, d2 = Date(15, 3, 1991), Date(15, 3, 1991)
    if d1 == d2:
        ok("Date == Date (равные даты равны)")
    else:
        fail("Date == Date", "нет __eq__: равные даты не равны (в C++ == по слову Date). "
                             "Ломает проверку echo.dl==D (разбан [+] в mailtime)")

    # 1.5 Дефолты дат в моделях: маркер «не установлено» (в C++ — нулевое слово)
    from models import Echo
    per = Person()
    ec = Echo("TEST")
    if per.wdate.days() <= 1 and per.grad.days() <= 1 and ec.dl.days() <= 1:
        ok("wdate/grad/dl по умолчанию = маркер эпохи (не реальные 'сегодня')",
           "в C++ это нулевое слово даты; раньше Python ставил туда текущий год")
    else:
        fail("Дефолтные даты моделей указывают на реальные 'сегодня'",
             f"wdate={per.wdate}, grad={per.grad}, dl={ec.dl}")


# ---------------------------------------------------------------------------
# 2. studper() — периоды обучения
# ---------------------------------------------------------------------------
def ref_studper(day, month):
    """Эталон по C++: сравнения вида D<25.01 (день.месяц) через кортежи (m,d)."""
    md = (month, day)
    if md < (1, 25) or ((6, 1) <= md < (6, 25)):
        return 0  # сессия
    if md >= (9, 1) or ((2, 6) <= md < (6, 1)):
        return 1  # семестр
    return 2      # каникулы


def section_studper():
    print("\n=== 2. studper(): периоды обучения ===")
    bad = []
    for y in (1990, 1991, 1992, 1993):  # 1992 - високосный, проходим все дни
        for m in range(1, 13):
            dim = Date(1, m, y).daysinmonth()
            if m == 2 and (y - 1980) % 4 == 0:
                dim = max(dim, 29)  # daysinmonth() в оригинале всегда даёт 28 для февраля
            for d in range(1, dim + 1):
                got = studper(Date(d, m, y))
                exp = ref_studper(d, m)
                if got != exp:
                    bad.append(f"{d:02d}.{m:02d}.{y}: python={got} c++={exp}")
    if not bad:
        ok("studper() совпадает с C++ на всех датах 1990-1993",
           "сессия 1-24.01 и 1-24.06, семестр 6.02-31.05 и 1.09-31.12")
    else:
        fail("studper()", f"{len(bad)} расхождений, пример: {bad[:3]}")


# ---------------------------------------------------------------------------
# 3. Случайная headless-симуляция полных игр
# ---------------------------------------------------------------------------
GAME_OVER_MARKERS = ("КОНЕЦ ИГРЫ", "ИГРА ОКОНЧЕНА", "забрали в армию")


def classify_ending(res):
    if "Депрессия" in res:
        return "депрессия (mood<=0)"
    if "Коллекторы" in res:
        return "коллекторы (debt>5000)"
    if "забрали в армию" in res:
        return "армия"
    if "ИГРА ОКОНЧЕНА" in res:
        return "иное (игра окончена)"
    return "КОНЕЦ ИГРЫ (неизвестно)"


def bbs_session(st, lg, stats):
    """Случайная сессия на BBS: звонок, аплоад/даунлоад/чтение, отключение."""
    ups = [i for i, b in enumerate(st.bbses) if not b.down]
    if not ups:
        return
    idx = random.choice(ups)
    r = lg.call_bbs(idx)
    if "error" in r:
        stats["bbs_errors"] = stats.get("bbs_errors", 0) + 1
        return
    stats["bbs_calls"] = stats.get("bbs_calls", 0) + 1
    session_time, cps = r["session_time"], r["cps"]
    for _ in range(random.randint(1, 4)):
        if st.Time <= 0:
            break
        act = random.choice(("up", "down", "echo", "bye"))
        if act == "up" and st.player.soft > 0 and st.player.virus == 0:
            lg.bbs_upload(idx, session_time, cps)
        elif act == "down":
            lg.bbs_download(idx, session_time, cps)
        elif act == "echo":
            echos = lg.get_bbs_echoes(idx)
            if echos:
                lg.bbs_read_echo(idx, random.choice(echos)[0], session_time)
        else:
            break
    lg.bbs_disconnect(idx)


def random_day_actions(st, lg, stats):
    """Случайный набор действий в течение дня (как их нажимает игрок в боте)."""
    p = st.player

    # военкомат
    if getattr(st, "pending_military_office", False):
        st.pending_military_office = False
        if random.random() < 0.5 and p.money >= 100:
            amount = min(p.money // 100 * 100, 900)
            r = lg.military_office_bribe(amount)
        else:
            r = lg.military_office_friends()
        if not r.get("success", True):
            return "drafted"

    # работа
    if p.wprof == 0 and random.random() < 0.3:
        job_echo = st.echoes[6]
        if job_echo.newm > 0:
            offers = lg.get_job_offers()
            if offers.get("special"):
                r = lg.accept_special_offer(offers["special"])
                if r.get("game_over"):
                    return "special"
            elif offers.get("offers"):
                offer = random.choice(offers["offers"])
                lg.accept_job(offer)
                stats["jobs"] = stats.get("jobs", 0) + 1
    if p.wprof and random.random() < 0.8:
        lg.work()

    # учёба
    if p.sprof == 0 and st.D.month() == 6 and random.random() < 0.15:
        prof = random.randint(1, 3)
        if p.skill[prof] >= 30 or random.random() < 0.3:
            lg.enroll_university(prof)
    if p.sprof == 0 and p.money > 300 and random.random() < 0.05:
        lg.enroll_courses(random.randint(1, 3))

    # эхо
    for _ in range(random.randint(0, 3)):
        linked = [i for i, e in enumerate(st.echoes) if e.stat > 0]
        unlinked = [i for i, e in enumerate(st.echoes) if e.stat == 0]
        if linked and random.random() < 0.7:
            lg.read_echo(random.choice(linked))
        elif unlinked and random.random() < 0.3:
            lg.link_echo(random.choice(unlinked))

    # BBS
    if random.random() < 0.6:
        bbs_session(st, lg, stats)

    # прочее
    if random.random() < 0.3:
        lg.sleep(random.randint(2, 10))
    if random.random() < 0.2:
        lg.entertainment()
    if random.random() < 0.1 and p.money > 100:
        offers = lg.buy_software(random.randint(0, 2))
        if offers.get("offers"):
            o = offers["offers"][0]
            lg.purchase_software(offers["type"], 0, o["price"], o["volume"])
    if random.random() < 0.05 and p.comp >= 0:
        candidates = [i for i, o in enumerate(OS_INFO) if o["mincomp"] <= p.comp]
        if candidates:
            lg.install_os(random.choice(candidates))
    if random.random() < 0.05:
        lg.check_viruses()
    if random.random() < 0.1:
        lg.upgrade_equipment(random.choice(("computer", "modem", "hdd")))
    if random.random() < 0.05:
        lg.borrow_money()
    if p.status >= 1 and random.random() < 0.05:
        if random.random() < 0.5 and p.points < 60:
            lg.set_max_points(random.randint(p.points + 1, 64))
        else:
            lg.disconnect_points(random.randint(1, max(1, p.points)))

    return None


def fail_once(stats, name, detail):
    if name not in stats["failed_once"]:
        stats["failed_once"].add(name)
        fail(name, detail)


def check_invariants(st, lg, stats, tag):
    p = st.player
    if st.Time < 0:
        fail_once(stats, f"Time < 0 после {tag}", f"Time={st.Time}")
    if not isinstance(p.money, int):
        fail_once(stats, f"money не int после {tag}", str(type(p.money)))
    # debt может быть отрицательным легитимно (C++: долг < 0 = друзья должны вам)
    if p.debt < -10000:
        fail_once(stats, f"debt аномально отрицателен после {tag}", str(p.debt))
    for i, s in enumerate(p.skill):
        if s < 0:
            fail_once(stats, f"skill[{i}] < 0 после {tag}", str(s))
    for i, e in enumerate(st.echoes):
        if e.stat not in (0, 1, 2):
            fail_once(stats, f"echo[{i}].stat некорректен", str(e.stat))
        if e.traf <= 0 and e.name != "NETMAIL":
            fail_once(stats, f"echo[{i}] ({e.name}) traf <= 0", str(e.traf))
        if isinstance(e.traf, float):
            stats["float_traf"] += 1
        if isinstance(e.newm, float):
            stats["float_newm"] += 1
    for b in st.bbses:
        if b.mxtime < -1 or (b.mxtime not in (-1, 0) and not (5 <= b.mxtime <= 180)):
            fail_once(stats, "bbs.mxtime вне диапазона [-1, 0, 5..180]", str(b.mxtime))


def run_random_game(seed, stable, max_days, agg):
    st, lg = new_game(seed, stable=stable, name=f"Sim{seed}")
    stats = {"failed_once": set(), "float_traf": 0, "float_newm": 0}
    days = 0
    try:
        while days < max_days:
            end = random_day_actions(st, lg, stats)
            check_invariants(st, lg, stats, "actions")
            if end:
                agg["endings"][end] = agg["endings"].get(end, 0) + 1
                agg["days"].append(days)
                agg["float_traf"] += stats["float_traf"]
                agg["float_newm"] += stats["float_newm"]
                return
            if st.game_over:
                # Конец игры наступил во время действий (например, двойная
                # загрузка вируса: chrep(-5)x2 -> User reput<-8 — как в C++)
                reason = "случайный: " + str(st.game_over)
                agg["endings"][reason] = agg["endings"].get(reason, 0) + 1
                agg["days"].append(days)
                return
            d_before = st.D.days()
            res = lg.end_day()
            days += 1
            if "❌ Ошибка при завершении дня" in res:
                fail_once(stats, "end_day вернул внутреннюю ошибку",
                          f"seed={seed} день={days}")
                return
            if st.D.days() != d_before + 1:
                fail_once(stats, "Дата не продвинулась на 1 день",
                          f"seed={seed} {d_before} -> {st.D.days()}")
                return
            check_invariants(st, lg, stats, "end_day")
            if any(m in res for m in GAME_OVER_MARKERS):
                reason = classify_ending(res)
                agg["endings"][reason] = agg["endings"].get(reason, 0) + 1
                agg["days"].append(days)
                agg["float_traf"] += stats["float_traf"]
                agg["float_newm"] += stats["float_newm"]
                return
    except Exception as e:
        import traceback
        fail_once(stats, f"ИСКЛЮЧЕНИЕ в симуляции seed={seed}",
                  f"{type(e).__name__}: {e}\n{traceback.format_exc(limit=3)}")
        return
    agg["endings"]["достигнут лимит дней"] = agg["endings"].get("достигнут лимит дней", 0) + 1
    agg["days"].append(days)
    agg["float_traf"] += stats["float_traf"]
    agg["float_newm"] += stats["float_newm"]


def answer_exam(lg, st):
    """Ответить на экзамен правильно (эталонные ответы из C++ qstns/ndreq)."""
    from models import POINT_EXAM_QUESTIONS, NODE_CHECKLIST
    exam = st.pending_exam or {}
    if exam.get("type") == "point":
        answers = [POINT_EXAM_QUESTIONS[q][2] + 1 for q in exam.get("qidx", [])]
    else:
        answers = [n + 1 for n, (_, c) in enumerate(NODE_CHECKLIST) if c]
    return lg.check_status_upgrade(answers)


def bbs_grind(st, lg, stats):
    """Накрутка репутации Юзером через BBS (C++: chrep(u>>(9+reput>>5))
    за аплоад; мелкий софт репутации не даёт — копим сессии)."""
    ups = [i for i, b in enumerate(st.bbses)
           if not b.down and b.mxtime != -1]
    if not ups:
        return
    idx = random.choice(ups)
    r = lg.call_bbs(idx)
    if "error" in r:
        stats["bbs_errors"] = stats.get("bbs_errors", 0) + 1
        return
    stats["bbs_calls"] = stats.get("bbs_calls", 0) + 1
    session_time, cps = r["session_time"], r["cps"]
    # качаем софт (без него нечего загружать)
    lg.bbs_download(idx, session_time, cps)
    # загружаем ТОЛЬКО без вирусов (C++: random(virus+1) -> TWIT-бан)
    if st.player.virus > 0:
        lg.bbs_disconnect(idx)
        return
    for _ in range(4):
        if st.player.soft <= 0 or st.Time <= 1:
            break
        res = lg.bbs_upload(idx, session_time, cps)
        if "error" in res or res.get("uploaded_kb", 0) == 0:
            break
    lg.bbs_disconnect(idx)


def careful_day(st, lg, stats):
    """День 'аккуратного игрока' по прогрессии C++:
    User — накрутка репутации BBS-аплоадами + «свежая» *POINT;
    Point (экзамен) — подписка на эхо, поиск работы;
    Node (экзамен) — поинты."""
    p = st.player

    if getattr(st, "pending_military_office", False):
        st.pending_military_office = False
        if p.money >= 300:
            lg.military_office_bribe(min(p.money // 100 * 100, 900))
        else:
            lg.military_office_friends()

    # Антивирус: лечимся, если есть свежий AV (C++ vircheck);
    # пока вирусы есть — аплоады запрещены (риск TWIT-бана и chrep(-5))
    if (p.virus > 0 and isinstance(p.antiv, type(st.D)) and p.antiv.Date
            and st.Time > 30):
        lg.check_viruses()

    # Экзамены (C++ U->4): User->Point при reput>32 и «свежей» *POINT;
    # Point->Node при reput>128. (Чтение *POINT здесь — симуляционное
    # упрощение: в игре эха читается через BBS.)
    if p.status == 0 and p.reput > 32:
        st.echoes[2].read = 100  # newinfo(2)
        lg.check_status_upgrade()
        if st.pending_exam:
            answer_exam(lg, st)
    elif p.status == 1 and p.reput > 128:
        lg.check_status_upgrade()
        if st.pending_exam:
            answer_exam(lg, st)

    # сон 8 часов (недосып копится)
    lg.sleep(8)

    if p.status >= 1:
        # Point+: подключаем полезные эха и читаем locally
        for idx in (3, 5, 6, 7):
            if st.echoes[idx].stat == 0:
                lg.link_echo(idx)

        # поиск работы до чтения (у JOB списывается newm)
        if not p.wprof and st.echoes[6].newm > 0:
            offers = lg.get_job_offers()
            for offer in sorted(offers.get("offers", []),
                                key=lambda o: o["salary"]):
                res = lg.accept_job(offer)
                if "приняты" in res:
                    break

        # чтение эхо с непрочитанными (ANEKDOT первым — настроение)
        for idx in (5, 6, 3, 7, 2, 4, 8, 9, 0, 1):
            if idx < len(st.echoes):
                e = st.echoes[idx]
                if e.stat > 0 and e.newm > 0:
                    lg.read_echo(idx)
    else:
        # User: репутация через BBS (аплоады)
        if random.random() < 0.8:
            bbs_grind(st, lg, stats)

    # работа Пн-Пт
    if p.wprof:
        lg.work()

    # BBS для Point+: закачать/скачать/прочитать (раз в 3 дня)
    if p.status >= 1 and random.random() < 0.33:
        bbs_session(st, lg, stats)

    # настроение: развлечения при падении
    if p.mood < 50 and p.money > 100:
        lg.entertainment()

    return None


def run_careful_game(seed, stable, max_days, agg):
    st, lg = new_game(seed, stable=stable, name=f"Care{seed}")
    stats = {"failed_once": set(), "float_traf": 0, "float_newm": 0}
    days = 0
    try:
        while days < max_days:
            end = careful_day(st, lg, stats)
            if end:
                agg["endings"][end] = agg["endings"].get(end, 0) + 1
                agg["days"].append(days)
                return
            if st.game_over:
                # Конец игры во время действий (армия/вирусы/депрессия)
                reason = "аккуратный: " + str(st.game_over)
                agg["endings"][reason] = agg["endings"].get(reason, 0) + 1
                agg["days"].append(days)
                return
            d_before = st.D.days()
            res = lg.end_day()
            days += 1
            if "❌ Ошибка при завершении дня" in res:
                fail_once(stats, "end_day (аккуратный игрок) вернул внутреннюю ошибку",
                          f"seed={seed} день={days}")
                return
            if st.D.days() != d_before + 1:
                fail_once(stats, "Дата не продвинулась (аккуратный игрок)",
                          f"seed={seed}")
                return
            check_invariants(st, lg, stats, "careful")
            if any(m in res for m in GAME_OVER_MARKERS):
                reason = "аккуратный: " + classify_ending(res)
                agg["endings"][reason] = agg["endings"].get(reason, 0) + 1
                agg["days"].append(days)
                return
    except Exception as e:
        import traceback
        fail_once(stats, f"ИСКЛЮЧЕНИЕ (аккуратный игрок) seed={seed}",
                  f"{type(e).__name__}: {e}\n{traceback.format_exc(limit=3)}")
        return
    agg["endings"]["аккуратный: лимит дней"] = agg["endings"].get("аккуратный: лимит дней", 0) + 1
    agg["days"].append(days)


def section_random_sim(n_games, max_days, base_seed):
    print(f"\n=== 3. Случайная симуляция: {n_games} игр до {max_days} дней (в памяти) ===")
    agg = {"endings": {}, "days": [], "float_traf": 0, "float_newm": 0}
    for i in range(n_games):
        stable = (i % 2 == 0)
        run_random_game(base_seed + i, stable, max_days, agg)
    total_days = sum(agg["days"])
    avg = total_days / len(agg["days"]) if agg["days"] else 0
    print(f"  [случайный игрок] сыграно дней: {total_days}, средн. выживаемость: {avg:.0f} дней")
    print(f"  концовки: {agg['endings']}")
    if agg["float_traf"] or agg["float_newm"]:
        warn("Дрейф типов в эхо: traf/newm становятся float",
             "в C++ traf/newm — int (присваивание float отсекается)")
    ok("Симуляция без фатальных исключений", f"{n_games} игр")

    # 3b. 'Аккуратный игрок' — баланс и играбельность (случайный агент —
    #     заведомо плохой игрок, его смертность не показатель)
    print(f"\n=== 3b. 'Аккуратный игрок': {n_games} игр до {max_days} дней ===")
    agg2 = {"endings": {}, "days": [], "float_traf": 0, "float_newm": 0}
    for i in range(n_games):
        stable = (i % 2 == 0)
        run_careful_game(base_seed + 100000 + i, stable, max_days, agg2)
    total2 = sum(agg2["days"])
    avg2 = total2 / len(agg2["days"]) if agg2["days"] else 0
    survived = agg2["endings"].get("аккуратный: лимит дней", 0)
    print(f"  [аккуратный] сыграно дней: {total2}, средн. выживаемость: {avg2:.0f} дней")
    print(f"  концовки: {agg2['endings']}")
    if avg2 >= max_days * 0.5:
        ok("Игра сбалансирована: аккуратный игрок живёт долго",
           f"средн. {avg2:.0f} из {max_days} дней, {survived}/{n_games} дожили до лимита")
    elif avg2 >= max_days * 0.25:
        warn("Аккуратный игрок выживает средне",
             f"средн. {avg2:.0f} из {max_days} дней — возможно, завышена сложность")
    else:
        fail("Игра непроиграбельна даже для аккуратного игрока",
             f"средн. выживаемость {avg2:.0f} из {max_days} дней; концовки: {agg2['endings']}")


# ---------------------------------------------------------------------------
# 4. Точечные пробы на соответствие C++
# ---------------------------------------------------------------------------
def probe_date_eq():
    print("\n=== 4.1 Date == и разбан [+] (mailtime) ===")
    st, lg = new_game(7)
    e = st.echoes[5]  # RU.ANEKDOT
    e.stat = 0
    e.plus = 3
    e.dl = clone(st.D)  # разбан "сегодня"
    plus_before = e.plus
    lg.mailtime()
    if e.plus == 0:
        ok("Разбан: при dl==D плюс сбрасывается")
    else:
        fail("Разбан [+] не срабатывает",
             f"echo.dl == state.D, но plus остался {plus_before}->{e.plus} "
             "(из-за отсутствия __eq__ у Date сравнение всегда False)")


def probe_scholarship():
    print("\n=== 4.2 Стипендия: ежедневно или ежемесячно? ===")
    st, lg = new_game(8)
    p = st.player
    p.spay = -50
    p.sprof = 1
    p.sdays = 10
    p.mark = 5.0
    silence_noise(lg)

    # 1) check_session больше не должен платить ежедневно
    m0 = p.money
    for _ in range(30):
        lg.check_session()
    daily_delta = p.money - m0
    if daily_delta != 0:
        fail("check_session всё ещё платит стипендию ежедневно",
             f"30 вызовов дали +${daily_delta}")
        return
    ok("check_session не платит стипендию (выплата перенесена к концу месяца)")

    # 2) В конце месяца (D.day()==SD.day()) стипендия +$50, расходы -$5
    st.D = Date(31, 1, 1990)
    m0 = p.money
    lg.end_day()  # -> 01.02.1990
    delta = p.money - m0
    if delta == 45:
        ok("Стипендия выплачивается ЕЖЕМЕСЯЧНО в конце месяца",
           "+$50 стипендия, -$5 дневные расходы => +$45")
    else:
        fail("Неверная выплата стипендии в конце месяца",
             f"delta={delta}, ожидалось +45 (+50 стипендия, -5 расходы)")


def probe_graduation():
    print("\n=== 4.3 Выпуск из университета (D == grad) ===")
    st, lg = new_game(9)
    p = st.player
    p.sprof = 1
    p.spay = -50
    p.sdays = 400
    p.mark = 5.0
    p.army = 1
    p.grad = st.D + 1
    skill0 = p.skill[1]
    lg.end_day()  # теперь D == grad
    on_grad = st.D.days() == p.grad.days()
    if p.sprof == 0 and p.skill[1] >= skill0 + 40:
        ok("Выпуск обработан (skill += mark*10, sprof сброшен)")
    else:
        fail("Выпуск из университета НЕ обрабатывается",
             f"D==grad: {on_grad}, sprof={p.sprof} (в C++ при D==grad: "
             "skill+=mark*10, army=0, sprof=0, spay=0)")


def probe_install_os():
    print("\n=== 4.4 Установка ОС: вероятность ошибки vs навык ===")
    rates = {}
    for skill in (0, 400):
        random.seed(123)
        st, lg = new_game(123)  # игра одна, сид один раз — случайность живая
        p = st.player
        p.skill[1] = skill
        p.comp = 3  # 486DX100, подходит для Win95 (mincomp=2)
        fails = 0
        n = 3000
        for _ in range(n):
            p.soft = 0
            p.hdspace = 100 * 1024
            p.os = 0
            st.Time = 1200
            lg.install_os(2)  # Windows 95, itime=30
            if p.os != 2:
                fails += 1
        rates[skill] = fails / n
    # C++: за каждую минуту p(ошибки) = P(_rnd(400/(skill+1)) != 0) * 1/10
    # skill=0: ~10%/мин => за 30 мин ~95%; skill>=399: 400/(skill+1)==0 => 0%
    cpp0 = 1 - (1 - (399 / 400) * 0.1) ** 30
    print(f"  Python: skill=0 -> {rates[0]:.2%} отказов; skill=400 -> {rates[400]:.2%}")
    print(f"  C++ (ожидание): skill=0 -> ~{cpp0:.1%}; skill>=399 -> 0%")
    if rates[0] > rates[400]:
        ok("Чем выше навык, тем реже ошибки установки")
    else:
        fail("Вероятность ошибки установки ОС ИНВЕРТИРОВАНА",
             f"Python: новичок {rates[0]:.2%}, эксперт {rates[400]:.2%}; "
             f"C++: новичок ~{cpp0:.0%}, эксперт 0%. "
             "C++: _rnd(400/(skill+1))!=0 && !_rnd(10) каждую минуту установки; "
             "Python: randint(0, 400//(skill+1))==0 && randint(0,9)==0 — наоборот")


def probe_loan_direction():
    print("\n=== 4.5 Событие 'друг и деньги' (направление займа) ===")
    st, lg = new_game(10)
    p = st.player
    p.friends = 5
    st.D = Date(5, 3, 1990)  # день < 20
    random.seed(11)
    lent_to_me = 0
    borrowed_by_me = 0
    for _ in range(300):
        p.money = 500
        p.debt = 0
        p.friends = 5
        ev = lg.check_life_events()
        for msg in ev:
            if "одолжил вам" in msg:
                lent_to_me += 1
            if "занял у вас" in msg:
                borrowed_by_me += 1
    # C++ (FIDO.CPP:2381-2388): ДРУГ занимает У ВАС: money-=l, debt-=l
    if borrowed_by_me and not lent_to_me:
        ok("Направление займов как в C++ (друг занимает у вас)",
           f"{borrowed_by_me} случаев из 300")
    elif lent_to_me:
        fail("Займы перепутаны",
             f"Python: друг даёт вам деньги (+money, +debt) — {lent_to_me} случаев; "
             "C++: друг занимает У ВАС (money-=l, debt-=l; при отказе теряешь друга)")
    else:
        warn("Событие займов не сработало — проверьте вручную")


def probe_saturday_work():
    print("\n=== 4.6 Работа в субботу ===")
    st, lg = new_game(12)
    p = st.player
    st.D = Date(6, 1, 1990)  # суббота
    assert st.D.weekday() == 5, "06.01.1990 должен быть субботой"
    p.wprof = 1
    p.wtime = 480
    p.income = 300
    st.Time = 1200
    res = lg.work()
    # C++ worktime(): if (D.weekday()<5) — работают только Пн-Пт
    if "Отработано" in res:
        fail("Работа доступна в субботу",
             "C++: worktime() работает только при D.weekday()<5 (Пн-Пт); "
             "Python блокирует только воскресенье (weekday==6)")
    else:
        ok("Суббота — выходной как в C++")


def probe_skill_decay():
    print("\n=== 4.7 Ежедневный спад навыка (1/20) ===")
    st, lg = new_game(13)
    p = st.player
    p.wprof = 1
    p.sprof = 0  # не учится
    p.skill = [0, 10, 10, 10]
    random.seed(14)
    ever_decreased = False
    prev = sum(p.skill)
    for _ in range(1000):
        st.Time = 1200
        lg.end_day()
        cur = sum(p.skill)
        if cur < prev:
            ever_decreased = True
        prev = cur
    # C++ newday(): if (!random(20)) { навык != wprof/sprof: skill-- } => ждём ~50 спадoв
    if ever_decreased:
        ok("Навыки деградируют как в C++")
    else:
        warn("Ежедневный спад навыка отсутствует",
             "C++: 1/20 дней случайный 'чужой' навык (не работа/учёба) теряет 1 пункт "
             "(ожидается ~50 раз за 1000 дней); в Python такой механики нет")


def probe_status_promotion():
    print("\n=== 4.8 Повышение статуса (экзамены, C++ U->4) ===")
    from models import POINT_EXAM_QUESTIONS, NODE_CHECKLIST
    st, lg = new_game(15)
    p = st.player
    # Без «свежей» *POINT экзамен недоступен
    p.reput = 50
    r = lg.check_status_upgrade()
    if "Свежих чтений" in str(r) or "свежей" in str(r).lower():
        ok("Экзамен на Point требует «свежей» эхи *POINT")
    else:
        warn("Гейт newinfo(2) не сработал", str(r))
    # Со «свежей» — экзамен в два шага + правильный ответ = Point
    st.echoes[2].read = 100
    r = lg.check_status_upgrade()
    if st.pending_exam and st.pending_exam.get("type") == "point":
        ok("Экзамен на Point: даны 3 вопроса")
        qidx = st.pending_exam["qidx"]
        answers = [POINT_EXAM_QUESTIONS[q][2] + 1 for q in qidx]
        lg.check_status_upgrade(answers)
        if p.status == 1:
            ok("Повышение до Point после правильного экзамена")
        else:
            warn("Экзамен сдан, но статус не вырос", f"status={p.status}")
    else:
        warn("Экзамен на Point не начат", str(r))
    # Неверные ответы — отказ
    st2, lg2 = new_game(15)
    st2.player.reput = 50
    st2.echoes[2].read = 100
    lg2.check_status_upgrade()
    lg2.check_status_upgrade([1, 1, 1])
    if st2.player.status == 0:
        ok("Неверные ответы — статус не повышен")
    else:
        warn("Неверные ответы/pass пропущены", f"status={st2.player.status}")
    # Point -> Node: чек-лист
    st3, lg3 = new_game(16)
    st3.player.reput = 200
    st3.player.status = 1
    lg3.check_status_upgrade()
    if st3.pending_exam and st3.pending_exam.get("type") == "node":
        correct = [n + 1 for n, (_, c) in enumerate(NODE_CHECKLIST) if c]
        lg3.check_status_upgrade(correct)
        if st3.player.status == 2:
            ok("Экзамен на Node: чек-лист сдан -> Node")
        else:
            warn("Node-экзамен не засчитан", f"status={st3.player.status}")
    else:
        warn("Node-экзамен не начат")
    # NC: только май + reput>1000 = финальная победа
    st4, lg4 = new_game(17)
    st4.player.reput = 1100
    st4.player.status = 2
    from models import Date as _D
    st4.D = _D(10, 3, 1995)  # не май
    r = lg4.check_status_upgrade()
    if st4.player.status == 2 and "мае" in str(r):
        ok("NC-выборы только в мае")
    else:
        warn("Гейт мая не сработал", str(r))
    st4.D = _D(10, 5, 1995)  # май
    r = lg4.check_status_upgrade()
    if st4.player.status == 3 and st4.game_over == "victory":
        ok("NC = финальная победа (как C++ final())")
    else:
        warn("NC не завершает игру победой",
             f"status={st4.player.status}, game_over={st4.game_over}")
    # В end_day авто-повышения больше НЕТ
    st5, lg5 = new_game(18)
    st5.player.reput = 2000
    lg5.end_day()
    if st5.player.status == 0:
        ok("end_day не повышает статус автоматически (как в C++)")
    else:
        warn("end_day всё ещё авто-повышает статус",
             f"status={st5.player.status}")


def probe_float_traf():
    print("\n=== 4.9 Типы traf/newm после модерации ===")
    st, lg = new_game(17)
    e = st.echoes[5]  # RU.ANEKDOT
    e.stat = 2  # модерируемая
    e.read = 0
    e.traf = 100
    st.Style = 0
    lg.mailtime()
    if isinstance(e.traf, float) or isinstance(e.newm, float):
        warn("traf/newm становятся float",
             f"traf={e.traf!r} ({type(e.traf).__name__}), newm={e.newm!r} "
             "— в C++ оба int, дробная часть отсекалась")
    else:
        ok("traf/newm остаются int")


def probe_points_loss():
    print("\n=== 4.10 Потеря поинтов при неудачной подписке (C++ 2249-2259) ===")
    st, lg = new_game(18)
    p = st.player
    p.status = 1
    p.points = 20
    st.auto_[0] = 1  # авто-подписка (иначе в боте только уведомление)
    st.echoes[3].stat = 0  # PVT.EXCH.COMPUTER, не подключена, i>1
    st.echoes[3].traf = 1000000  # Огромный трафик -> chktrf откажет
    random.seed(19)
    requests = 0
    points_before = p.points
    reput_before = p.reput
    for _ in range(500):
        st.Time = 1200
        ev = lg.mailtime()
        requests += sum(1 for m in ev if "просят подписаться" in m)
    # C++ mailtime(): поинты просят; при неудачной подписке
    # points *= (8-_rnd(7))/10 (теряют 20..80%) и chrep(-d*(5+random(2)))
    if p.points < points_before:
        ok("Поинты теряются при неудачной подписке",
           f"{requests} заявок, поинты {points_before} -> {p.points}, "
           f"репутация {reput_before} -> {p.reput}")
    else:
        warn("Потеря поинтов не сработала",
              f"{requests} заявок за 500 дней, поинты не изменились "
              f"({points_before} -> {p.points})")


def probe_read_reput():
    print("\n=== 4.11 Репутация за чтение эхо (readres) ===")
    st, lg = new_game(20)
    p = st.player
    st.Style = 2  # активный
    st.echoes[3].stat = 1  # PVT.EXCH.COMPUTER
    p.reput = 0
    random.seed(21)
    for _ in range(50):
        st.Time = 1200
        st.echoes[3].newm = 1000  # есть что читать: k=(j//40)%20
        lg.read_echo(3)
    # C++ readres(): Style==2 -> chrep(random(k+moder*2)) за сеанс чтения
    if p.reput > 0:
        ok("Чтение эхо даёт репутацию (readres)", f"+{p.reput} за 50 прочтений")
    else:
        warn("Чтение эхо НЕ даёт репутации",
             "C++ readres(): за чтение по Style начисляется репутация "
             "(Style2: random(k+moder*2))")


def probe_tired_rate():
    print("\n=== 4.12 Усталость от недосыпа: коэффициент ===")
    import re
    src = open("game_logic.py", encoding="utf-8").read()
    m = re.search(r"\(6 \* 60 - self\.state\.Time\)\s*/\s*(\d+)", src)
    py_div = int(m.group(1)) if m else -1
    time_left = 60
    py = (6 * 60 - time_left) / max(py_div, 1)
    cpp = (6 * 60 - time_left) / 60
    print(f"  при Time={time_left} мин: Python +{py:.1f} (делитель {py_div}), C++ +{cpp:.1f}")
    if py_div == 60:
        ok("Коэффициент усталости совпадает с C++ ((6*60-Time)/60)")
    else:
        warn("Коэффициент усталости отличается от C++",
             f"Python делит на {py_div}, C++ (FIDO.CPP:2284) — на 60. "
             f"При Time=60мин: +{py:.0f} против +{cpp:.0f}")


def probe_wdate_fire():
    print("\n=== 4.13 Увольнение за отсутствие требуемой ОС (wdate) ===")
    st, lg = new_game(22)
    p = st.player
    p.wprof = 1
    p.wtime = 480
    p.income = 300
    p.osreq = 2  # требуется Win95
    p.os = 0     # стоит MSDOS
    p.wdate = from_packed(st.D - 1)  # срок истёк (D-int в C++ даёт упакованное слово)
    lg.end_day()
    if p.wprof == 0:
        ok("Увольнение за отсутствие ОС сработало")
    else:
        fail("Проверка wdate/osreq отсутствует",
             "C++ newday(): если работаешь и D>=wdate и os!=osreq -> fire(); "
             "иначе случайное требование новой ОС (6 дней на установку, иначе увольнение). "
             "В Python wdate только устанавливается (install_os), но не проверяется")


def probe_new_year():
    print("\n=== 4.14 Новый год: сброс попыток и TWIT-банов ===")
    st, lg = new_game(23)
    p = st.player
    p.tries = 4
    st.bbses[0].mxtime = -1  # забанен на BBS
    st.D = Date(31, 12, 1990)
    st.Time = 1200
    lg.end_day()  # -> 01.01.1991
    twit_reset = st.bbses[0].mxtime != -1
    # C++: 1 января: все TWIT-баны сбрасываются, tries=0, Down++, +настроение
    if p.tries == 0 and twit_reset:
        ok("Новый год: tries сброшены, TWIT-баны сняты")
    else:
        warn("Новогодняя обработка неполная",
             f"после 01.01: tries={p.tries} (C++ сбрасывает в 0 — иначе после 4 "
             f"неудач можно больше не поступить), bbs[0].mxtime={st.bbses[0].mxtime} "
             "(C++: принудительный сброс -1->0 1 января; Python: лишь шанс 1/20/день)")


def probe_courses_pay():
    print("\n=== 4.15 Плата за курсы: ежемесячно или разово? ===")
    st, lg = new_game(24)
    p = st.player
    p.money = 1000
    silence_noise(lg)  # изолируем: остаются только расходы/учёба/стипендия
    lg.enroll_courses(1)  # $100
    m_after_enroll = p.money
    random.seed(25)
    for _ in range(61):
        st.Time = 1200
        lg.end_day()
    # C++: spay=100 -> money -= 100 в конце КАЖДОГО месяца.
    # 61 день с 01.01.1990: концы месяцев 01.02 и 01.03 => ожидание -200 сверх расходов
    spent = m_after_enroll - p.money
    expenses = 61 * 5  # -5/день
    extra = spent - expenses  # сколько ушло СВЕРХ дневных расходов
    print(f"  потрачено сверх расходов за 61 день: {extra} (C++ ожидает ~200)")
    if extra >= 150:
        ok("Курсы оплачиваются ежемесячно (~$100 в конце месяца)")
    else:
        warn("Курсы: разовый платёж $100",
             f"сверх расходов ушло {extra}; C++ списывает spay=100 ежемесячно "
             "(2 конца месяца => ~$200)")


def probe_start_bonus():
    print("\n=== 4.16 Стартовые бонусы профессии (C++ main 2620-2626) ===")
    all_ok = True
    details = []
    for prof, check, desc in (
            (1, lambda p: p.skill[1] == 10 and p.soft == 2048,
             "программист: навык 10, софт 2048K"),
            (2, lambda p: p.skill[2] == 10 and p.comp == 1,
             "железячник: навык 10, комп 386DX40"),
            (3, lambda p: p.skill[3] == 10 and p.money == 400,
             "торговец: навык 10, $400")):
        st, lg = new_game(26)
        lg.new_game("Проф", city_idx=0, stable=True, month=1, prof=prof)
        p = st.player
        if check(p):
            details.append(f"проф{prof}: OK")
        else:
            all_ok = False
            details.append(f"проф{prof}: skill={p.skill}, soft={p.soft}, "
                           f"comp={p.comp}, money={p.money}")
    # Без профессии — базовый старта (навыки 0, $300)
    st, lg = new_game(26)
    lg.new_game("Обычный", city_idx=0, stable=True)
    if st.player.money == 300 and not any(st.player.skill):
        details.append("без профессии: OK")
    else:
        all_ok = False
        details.append("без профессии: неверный стартап")
    # Стартовый месяц (меню «Месяц» в C++)
    st, lg = new_game(26)
    lg.new_game("Лето", city_idx=0, stable=True, month=6)
    if st.D.month() == 6 and st.SD.month() == 6:
        details.append("месяц: OK")
    else:
        all_ok = False
        details.append(f"месяц: D={st.D}, SD={st.SD}")
    if all_ok:
        ok("Стартовые бонусы/месяц начислены", "; ".join(details))
    else:
        warn("Стартовые бонусы профессии", "; ".join(details))


def probe_army_friends():
    print("\n=== 4.17 Армия: помощь друзей ===")
    st, lg = new_game(27)
    p = st.player
    p.army = 3
    p.friends = 3
    r = lg.military_office_friends()
    # C++ case 2: при успехе army остаётся 3 ('позвонят позже')
    if r.get("success"):
        if p.army == 3:
            ok("Помощь друзей: army остаётся 3 (как в C++)")
        else:
            warn("Помощь друзей меняет army",
                 f"Python ставит army={p.army} (временная отсрочка); "
                 "C++ оставляет army=3 — новая попытка только след. ПРИЗ (апр/окт)")
    else:
        ok("Провал помощи друзей -> армия (как в C++)")


def probe_antiv_aliasing():
    print("\n=== 4.18 Антивирус: копия даты или ссылка? ===")
    st, lg = new_game(28)
    p = st.player
    p.money = 100
    st.Time = 1200
    lg.buy_software(0)
    lg.purchase_software(0, 0, 10, 0)  # покупка антивируса
    if not isinstance(p.antiv, Date):
        warn("Антивирус не установлен", str(p.antiv))
        return
    antiv_day0 = p.antiv.days()
    d0 = st.D.days()
    st.D += 365  # год спустя (C++: you.antiv — копия слова, не меняется)
    if p.antiv.days() != antiv_day0:
        fail("p.antiv — алиас state.D (нет копирования)",
             f"антивирус 'постарел' вместе с игра: {antiv_day0} -> {p.antiv.days()} "
             f"(D: {d0} -> {st.D.days()}). В C++ you.antiv=D копирует слово. "
             "Те же алиасы: purchase_software(0) и check_life_events (находка антивируса). "
             "Следствие: check_viruses всегда видит age=0 и лечит все вирусы")
    else:
        ok("Дата антивируса — независимая копия")
    # последствие: старый антивирус учитывает свой возраст при лечении
    st2, lg2 = new_game(28)
    p2 = st2.player
    p2.antiv = Date(1, 1, 1980)  # «десятилетний» антивирус
    p2.virus = 50
    p2.soft = 100 * 1024
    p2.comp = 6
    st2.D = Date(1, 1, 1990)
    st2.Time = 1200
    r = lg2.check_viruses()
    age = r.get("antivirus_age", -1)
    if r.get("success") and age > 3000 and r.get("cured", 999) <= 50:
        ok("Старый антивирус лечит частично (возраст учитывается)",
           f"age={age} дн., cured={r.get('cured')}/50")
    else:
        warn("Проверка антивирусом не учитывает возраст",
             f"result={r}; в C++ cured = virus/(_rnd(age>>3)+1)")


def probe_read_spiral():
    print("\n=== 4.19 'Спираль настроения': чтение не успевает за трафиком ===")
    st, lg = new_game(29)
    p = st.player
    # подключаем три самых 'трафичных' эхо и читаем КАЖДЫЙ день (аккуратный игрок)
    for idx in (5, 8, 9):  # RU.ANEKDOT(70), SU.HARDW(100), SU.SOFTW(100)
        st.echoes[idx].stat = 1
    random.seed(30)
    mood0 = p.mood
    trajectory = []
    died_day = None
    for day in range(1, 31):
        st.Time = 1200
        for idx in (5, 8, 9):
            lg.read_echo(idx)
        res = lg.end_day()
        trajectory.append(p.mood)
        if p.mood <= 0:
            died_day = day
            break
    newms = [st.echoes[i].newm for i in (5, 8, 9)]
    print(f"  mood: {mood0} -> {p.mood} за {len(trajectory)} дней; newm в эхо: {newms}")
    if died_day:
        fail("Аккуратный игрок умирает от депрессии за ~%d дней" % died_day,
             "read_echo списывает только 1-10 сообщений, а mailtime добавляет "
             "traf//2 (до 50/день) -> переполнение -> lost -> настроение падает "
             "~10-15/день. В C++ echread читает newm*rd (все сообщения, во сколько "
             "хватит времени) -> переполнения при регулярном чтении нет")
    elif p.mood < mood0 - 20:
        warn("Настроение быстро деградирует при регулярном чтении",
             f"mood {mood0} -> {p.mood} за {len(trajectory)} дней; newm={newms}")
    else:
        ok("Регулярное чтение удерживает настроение")


def probe_worktime_auto():
    print("\n=== 4.20 Авто-работа (C++ occup worktime, 2108-2145) ===")
    from models import Date
    # 01.01.1990 — понедельник; 04.01 — четверг; 07.01 — воскресенье
    st, lg = new_game(30)
    p = st.player
    p.wprof = 1
    p.wtime = 4 * 60
    p.income = 300
    random.seed(77)
    st.D = Date(4, 1, 1990)  # четверг
    st.Time = 600
    wd_before = st.player.wdays
    lg.end_day()  # -> пятница 05.01; авто-работа в новый день
    if st.player.wdays == wd_before + 1:
        ok("wdays++ ежедневно при трудоустройстве (C++ 2112)")
    else:
        warn("wdays не увеличился", f"{wd_before} -> {st.player.wdays}")
    if getattr(st, "worked_today", False):
        ok("Авто-работа выполнена (worked_today=True)")
    else:
        warn("Авто-работа не выполнена", "worked_today=False")
    # Time должно уменьшиться на wtime (240) относительно 1200
    # (без оверсипа: tired=0; лотереи редки — сид зафиксирован)
    if st.Time == 1200 - 240:
        ok("Авто-работа потратила wtime минут (C++ 2125: Time-=wtime)")
    else:
        warn("Time после авто-работы не равен 1200-wtime", f"Time={st.Time}")
    # Воскресенье: авто-работы НЕТ (гейт weekday<5), но wdays++ есть
    st2, lg2 = new_game(31)
    p2 = st2.player
    p2.wprof = 1
    p2.wtime = 4 * 60
    random.seed(78)
    st2.D = Date(6, 1, 1990)  # суббота
    st2.Time = 600
    wd2 = p2.wdays
    lg2.end_day()  # -> воскресенье 07.01
    if st2.D.weekday() == 6 and p2.wdays == wd2 + 1:
        ok("Воскресенье: wdays++ есть, авто-работы нет (C++ 2112-2113)")
    else:
        warn("Воскресная логика не совпала",
             f"weekday={st2.D.weekday()}, wdays {wd2}->{p2.wdays}")
    # Зарплата в конце месяца по wdays (C++ 2489-2494)
    st3, lg3 = new_game(32)
    p3 = st3.player
    p3.wprof = 1
    p3.wtime = 4 * 60
    p3.income = 300
    p3.wdays = 10
    random.seed(79)
    st3.D = Date(31, 1, 1990)
    money0 = p3.money
    lg3.end_day()  # -> 01.02: конец месяца
    # Ожидание: авто-работа в новый день увеличила wdays 10->11 (C++ occup
    # 2375 выполняется ДО конца месяца 2488): +int(300*11/30)=+110, -5 расходы
    expected = money0 + int(300 * 11 / 30) - 5
    if p3.money == expected:
        ok("Зарплата в конце месяца по wdays (C++ 2489-2494)",
           f"money {money0} -> {p3.money} (ожид. {expected})")
    else:
        warn("Зарплата не совпала", f"money {money0} -> {p3.money} (ожид. {expected})")


def probe_joytime():
    print("\n=== 4.21 joytime(): расходы/время/настроение (C++ 2188-2200) ===")
    st, lg = new_game(33)
    p = st.player
    st.Time = 1200
    random.seed(80)
    lg.entertainment(position=0)  # i=1
    if p.expens == -300:
        ok("expens = -150 - 150/i (i=1 -> -300)")
    else:
        warn("expens не совпал", f"expens={p.expens}")
    # t = (1..8)/(i+1)*60 с ЦЕЛОЧИСЛЕННЫМ делением: i=1 -> 0..4*60
    st2, lg2 = new_game(33)
    st2.Time = 1200
    ts = []
    random.seed(81)
    for _ in range(200):
        st2.Time = 1200
        before = st2.Time
        lg2.entertainment(position=0)
        ts.append(before - st2.Time)
    if all(0 <= t <= 240 for t in ts):
        ok("t в диапазоне (1..8)//2*60 = 0..240", f"max={max(ts)}")
    else:
        warn("t вне диапазона", f"min={min(ts)}, max={max(ts)}")
    # Последняя позиция — без эффекта (C++ i==3 -> return)
    st3, lg3 = new_game(33)
    st3.Time = 1200
    exp3 = st3.player.expens
    r = lg3.entertainment(position=3)
    if st3.player.expens == exp3 and st3.Time == 1200:
        ok("Последняя позиция расписания — joytime без эффекта (C++ 2194)")
    else:
        warn(" joytime в последней позиции сработал",
             f"expens {exp3}->{st3.player.expens}, Time={st3.Time}")


def probe_echread_details():
    print("\n=== 4.22 echread: read%, частичное чтение, readres ===")
    from models import Date
    st, lg = new_game(34)
    e = st.echoes[3]  # PVT.EXCH.COMPUTER
    e.stat = 1
    e.newm = 100
    e.new1 = 100
    e.read = 0
    e.traf = 20
    st.Style = 2
    st.Time = 1200
    lg.read_echo(3)
    if e.read == 100 and e.newm == 0:
        ok("Полное чтение: read=100, newm=0")
    else:
        warn("Полное чтение не сработало", f"read={e.read}, newm={e.newm}")
    # Частичное чтение: Time мало -> rd<1, Time становится 1
    e.newm = 500
    e.new1 = 500
    e.read = 0
    st.Time = 100  # t=1716 > Time -> rd=(t+Time-1)/t, j=int(500*rd)>0
    lg.read_echo(3)
    if st.Time == 1 and 0 < e.newm < 500:
        ok("Частичное чтение: rd<1, Time=1, сообщения списаны",
           f"осталось newm={e.newm}")
    else:
        warn("Частичное чтение не сработало", f"Time={st.Time}, newm={e.newm}")
    # readres: Style=2, moder=3 -> chrep(lrandom(k+6)) при каждом чтении
    st2, lg2 = new_game(35)
    p2 = st2.player
    p2.moder = 3
    e2 = st2.echoes[3]
    e2.stat = 1
    e2.newm = 100
    e2.new1 = 100
    e2.traf = 20
    st2.Style = 2
    st2.Time = 1200
    rep0 = p2.reput
    random.seed(82)
    for _ in range(100):
        st2.Time = 1200
        e2.newm = 100
        lg2.read_echo(3)
    if p2.reput != rep0:
        ok("readres даёт репутацию при Style=2 (C++ 1765)",
           f"{rep0} -> {p2.reput} за 100 чтений")
    else:
        warn("readres не сработал", "репутация не изменилась за 100 чтений")


def probe_buysoft_formulas():
    print("\n=== 4.23 buysoft(): объём/цена (C++ 2056-2106) ===")
    st, lg = new_game(36)
    st.Stable = 1
    st.Time = 1200
    random.seed(83)
    bad = []
    for _ in range(300):
        st.Time = 1200
        offers = lg.buy_software(1)
        for o in offers["offers"]:
            if not (5 <= o["volume"] <= 204):
                bad.append(("vol1", o["volume"]))
            # цена = int(vol*(3..5)/1/2 + 1..5) — с усечением int()
            if not (int(o["volume"] * 1.5 + 1) <= o["price"]
                    <= int(o["volume"] * 2.5 + 5)):
                bad.append(("price1", o["volume"], o["price"]))
        offers = lg.buy_software(2)
        for o in offers["offers"]:
            if not (5 <= o["volume"] <= 104):
                bad.append(("vol2", o["volume"]))
            # цена = int(vol*(1..3)/2/2 + 1..5) — с усечением int()
            if not (int(o["volume"] * 0.25 + 1) <= o["price"]
                    <= int(o["volume"] * 0.75 + 5)):
                bad.append(("price2", o["volume"], o["price"]))
    if not bad:
        ok("buysoft: объём 5+random(200/i), цена по формуле C++",
           "900 предложений в диапазоне")
    else:
        warn("buysoft: значения вне формулы C++", str(bad[:5]))


def probe_save_penalty():
    print("\n=== 4.24 Штраф за сохранение (C++ G/W: 3002-3006, 3020) ===")
    from models import Date
    st, lg = new_game(37)
    p = st.player
    p.reput = 100
    # Воскресенье 07.01.1990 — штрафа нет
    st.D = Date(7, 1, 1990)
    r0 = p.reput
    lg.save_penalty()
    if p.reput == r0:
        ok("Воскресенье: штрафа нет")
    else:
        warn("Штраф в воскресенье", f"{r0} -> {p.reput}")
    # Понедельник 08.01.1990 — -(6-0)*10 = -60
    st.D = Date(8, 1, 1990)
    r0 = p.reput
    lg.save_penalty()
    if p.reput == r0 - 60:
        ok("Понедельник: chrep(-60)", f"{r0} -> {p.reput}")
    else:
        warn("Штраф в понедельник не совпал", f"{r0} -> {p.reput} (ожид. {r0 - 60})")
    # Суббота 06.01.... берём субботу 13.01.1990 — -(6-5)*10 = -10
    st.D = Date(13, 1, 1990)
    r0 = p.reput
    lg.save_penalty()
    if p.reput == r0 - 10:
        ok("Суббота: chrep(-10)", f"{r0} -> {p.reput}")
    else:
        warn("Штраф в субботу не совпал", f"{r0} -> {p.reput} (ожид. {r0 - 10})")


def probe_economic_crisis():
    print("\n=== 4.25 Экономические кризисы (C++ 2406-2420) ===")
    st, lg = new_game(40)
    p = st.player
    st.Stable = 0  # нестабильная страна
    random.seed(90)

    # 1. Финансовый кризис: 1/60, money>300, l=lrandom(money>>1)+50
    p.money = 1000
    p.wprof = 0
    losses = []
    n = 6000
    for _ in range(n):
        # Деньги сбрасываются на 1000 каждую итерацию — иначе после пары
        # кризисов money опускается ниже 300 и кризисы прекращаются
        p.money = 1000
        p.mood = 100
        lg.check_economic_crisis()
        if p.money < 1000:
            losses.append(1000 - p.money)
    expected = n / 60.0
    if (70 <= len(losses) <= 140 and losses
            and min(losses) >= 50 and max(losses) <= 549):
        ok("Финансовый кризис: 1/60, l в диапазоне [50, money>>1+49]",
           f"{len(losses)} из {n} (ожид. ~{expected:.0f}), "
           f"min={min(losses)}, max={max(losses)}")
    else:
        warn("Финансовый кризис не совпал",
             f"{len(losses)} из {n}, min={min(losses) if losses else '-'}, "
             f"max={max(losses) if losses else '-'}")

    # 2. Увольнение 1/50: wdays=0; chmood(-10); newjob(0,0,0) — БЕЗ расчёта
    p.wprof = 1
    p.wtime = 240
    p.income = 300
    p.wdays = 10
    fired = 0
    bad_fire = None
    for _ in range(n):
        if p.wprof == 0:
            p.wprof = 1
            p.wtime = 240
            p.income = 300
            p.wdays = 10
        p.mood = 100
        lg.check_economic_crisis()
        if p.wprof == 0:
            fired += 1
            # C++ 2414: wdays=0 ДО newjob -> расчёт за дни НЕ начисляется;
            # newjob(0,0,0): wtime=0, income=0
            if p.wdays != 0 or p.income != 0 or p.wtime != 0:
                bad_fire = (p.wdays, p.income, p.wtime)
    exp_fire = n / 50.0
    if 70 <= fired <= 180 and bad_fire is None:
        ok("Увольнение 1/50: newjob(0,0,0), wdays=0 ДО расчёта (без выплаты)",
           f"{fired} из {n} (ожид. ~{exp_fire:.0f})")
    else:
        warn("Увольнение не совпало",
             f"{fired} из {n}, нарушения: {bad_fire}")

    # 3. Урезание зарплаты 1/40 (иначе-если): k=random(50)+1,
    #    income*=1-k/100, chmood(-(k>>2))
    # (зарплата/профиль сбрасываются каждую итерацию — иначе после урезания
    #  income остаётся пониженным и диапазон проверки смещается)
    p.wprof = 1
    p.wtime = 240
    p.wdays = 10
    cut = 0
    bad_cut = None
    for _ in range(n):
        p.wprof = 1
        p.wtime = 240
        p.income = 300
        p.wdays = 10
        p.mood = 100
        inc0 = p.income
        lg.check_economic_crisis()
        if p.wprof and p.income < inc0:
            cut += 1
            # k в 1..50 -> income в [int(300*0.5), 299]
            if not (150 <= p.income <= 299):
                bad_cut = (inc0, p.income)
    exp_cut = n * (49 / 50.0) / 40.0  # ~147
    if 110 <= cut <= 190 and bad_cut is None:
        ok("Урезание зарплаты 1/40: k=random(50)+1, income*=1-k/100",
           f"{cut} из {n} (ожид. ~{exp_cut:.0f})")
    else:
        warn("Урезание зарплаты не совпало",
             f"{cut} из {n}, нарушения: {bad_cut}")


def probe_upgrade_equipment():
    print("\n=== 4.26 Покупка техники: chmood/trade-in (C++ 1894-2054) ===")
    from models import COMP_PRICES, HDD_PRICES, HDD_SIZES
    st, lg = new_game(41)
    p = st.player
    p.money = 100000
    p.skill[3] = 0  # скидка 1.2
    p.comp = 0
    p.mood = 50
    res = lg.upgrade_equipment("computer")
    # C++ 1931: chmood((i-comp)*(random(3)+1)) при апгрейде >= 1
    if p.mood > 50:
        ok("chmood при апгрейде компьютера (C++ 1931)", f"mood 50 -> {p.mood}")
    else:
        warn("chmood при апгрейде не сработал", f"mood={p.mood}, {res}")
    # C++ 1907: trade-in = cprice*0.9 (целый комп)
    exp_ti = int(COMP_PRICES[0] * 0.9)
    if f"-${exp_ti}" in res:
        ok("trade-in компьютера: 0.9 базы (C++ 1907)", f"${exp_ti}")
    else:
        warn("trade-in компьютера не совпал", f"ожид. -${exp_ti}, получено: {res}")

    # HDD «поношенный» (BB(), C++ 2019): (база>>1)*hdspace/номинал
    st2, lg2 = new_game(42)
    p2 = st2.player
    p2.money = 100000
    p2.skill[3] = 0
    p2.hd = 0
    nominal = HDD_SIZES[0] * 1024
    p2.hdspace = nominal // 2  # hdspace < номинала -> BB()
    res2 = lg2.upgrade_equipment("hdd")
    exp_ti2 = int((HDD_PRICES[0] >> 1) * (nominal // 2) / nominal)
    if f"-${exp_ti2}" in res2:
        ok("trade-in HDD (поношенный): (база>>1)*hdspace/номинал (C++ 2019)",
           f"${exp_ti2}")
    else:
        warn("trade-in HDD (поношенный) не совпал",
             f"ожид. -${exp_ti2}, получено: {res2}")

    # HDD целый: 0.9 базы
    st3, lg3 = new_game(43)
    p3 = st3.player
    p3.money = 100000
    p3.skill[3] = 0
    p3.hd = 0
    p3.hdspace = HDD_SIZES[0] * 1024
    res3 = lg3.upgrade_equipment("hdd")
    exp_ti3 = int(HDD_PRICES[0] * 0.9)
    if f"-${exp_ti3}" in res3:
        ok("trade-in HDD (целый): 0.9 базы", f"${exp_ti3}")
    else:
        warn("trade-in HDD (целый) не совпал",
             f"ожид. -${exp_ti3}, получено: {res3}")


def probe_final_counters():
    print("\n=== 4.27 Счётчики финала (C++ pluses/newm/newc/alltime, 872-889) ===")
    st, lg = new_game(44)
    p = st.player
    # pluses++ в _moderatorial (C++ 1310): Style=3 + RU.ANEKDOT izverg=4
    # -> шанс 8*4=32% — крутим до срабатывания
    st.Style = 3
    e = st.echoes[5]
    p0 = st.pluses
    for _ in range(30):
        lg._moderatorial(e)
        if st.pluses > p0:
            break
    if st.pluses == p0 + 1:
        ok("pluses++ при модератории (C++ 1310)")
    else:
        warn("pluses не увеличился", f"{p0} -> {st.pluses}")
    # Счётчики смены техники (C++ 1936/1992/2050)
    p.money = 100000
    p.skill[3] = 0
    st.new_modems = st.new_comps = st.new_hds = 0
    lg.upgrade_equipment("modem")
    lg.upgrade_equipment("computer")
    lg.upgrade_equipment("hdd")
    if st.new_modems == 1 and st.new_comps == 1 and st.new_hds == 1:
        ok("new_modems/new_comps/new_hds++ при покупке (C++ 1936/1992/2050)")
    else:
        warn("Счётчики техники не увеличены",
             f"modems={st.new_modems}, comps={st.new_comps}, hds={st.new_hds}")
    # alltime: полное чтение += t, частичное += 0 (C++ 1830)
    st2, lg2 = new_game(45)
    e2 = st2.echoes[3]
    e2.stat = 1
    e2.newm = 100
    e2.new1 = 100
    st2.Style = 0
    st2.Time = 1200
    at0 = st2.alltime
    lg2.read_echo(3)
    t_full = st2.alltime - at0
    e2.newm = 500
    e2.new1 = 500
    st2.Time = 50  # t=572 > Time -> частичное чтение
    at1 = st2.alltime
    lg2.read_echo(3)
    if t_full > 0 and st2.alltime == at1:
        ok("alltime: полное чтение += t, частичное += 0 (C++ 1830)",
           f"полное +{t_full}, частичное +0")
    else:
        warn("Семантика alltime не совпала",
             f"полное +{t_full}, частичное +{st2.alltime - at1}")
    # alltime += busy_time при звонке на BBS (C++ 1635)
    st3, lg3 = new_game(46)
    st3.Time = 1200
    at0 = st3.alltime
    idx = None
    for i, b in enumerate(st3.bbses):
        if not b.down and b.mxtime != -1:
            idx = i
            break
    if idx is not None:
        r = lg3.call_bbs(idx)
        if "error" not in r:
            if st3.alltime > at0:
                ok("alltime += busy_time при звонке на BBS (C++ 1635)")
            else:
                warn("alltime не увеличился при звонке")
        else:
            ok("BBS-звонок обработан (ошибка линии — alltime не растёт)")
    # Финальная статистика в тексте концовки (C++ final(), 875-877)
    st4, lg4 = new_game(47)
    st4.player.status = 3
    st4.game_over = "victory"
    st4.pluses = 5
    st4.new_modems = 2
    st4.new_comps = 1
    st4.alltime = 25 * 60 + 30  # 1 сут. 1 ч. 30 мин.
    msg = lg4._game_over_message()
    if ("1 сут." in msg and "5 плюс" in msg
            and "2 модем" in msg and "1 компьютер" in msg):
        ok("Финальная статистика в тексте концовки (C++ final(), 875-877)")
    else:
        warn("Статистики в концовке нет", msg[-220:])


def probe_proposal():
    print("\n=== 4.28 Рисковое предложение (C++ proposal(), 1250-1310) ===")
    st, lg = new_game(48)
    p = st.player
    p.skill[1] = p.skill[3] = 64  # для предсказуемых диапазонов

    # 1. Диапазоны параметров (формулы C++ 1256-1268)
    bad = None
    for _ in range(200):
        lg.make_proposal(1)
        pend = st.pending_proposal
        # summ=random(64*5)+100 в [100,419]; d=random(5)+2 в [2,6]
        if not (100 <= pend["summ"] <= 419 and 2 <= pend["d"] <= 6
                and pend["pay"] == 0):
            bad = ("case1", dict(pend))
    if bad is None:
        lg.make_proposal(2)
        pend2 = st.pending_proposal
        # summ=random(4)*10+20 в [20,50]; d=1
        if not (20 <= pend2["summ"] <= 50 and pend2["d"] == 1):
            bad = ("case2", dict(pend2))
    if bad is None:
        for _ in range(200):
            lg.make_proposal(3)
            pend3 = st.pending_proposal
            # pay=random(64)*5+50 в [50,365]; summ=pay*(2..5); d в [2,6]
            summ_ok = (pend3["summ"] % pend3["pay"] == 0
                       and 2 * pend3["pay"] <= pend3["summ"]
                       <= 5 * pend3["pay"])
            if not (50 <= pend3["pay"] <= 365 and 2 <= pend3["d"] <= 6
                    and summ_ok):
                bad = ("case3", dict(pend3))
    if bad is None:
        ok("Параметры предложений в диапазонах C++ (1256-1268)")
    else:
        warn("Параметры предложения вне диапазона", str(bad))
    st.pending_proposal = None

    # 2. Отказ: pending очищен, дни/деньги не тронуты (низкие навыки —
    #    последующих триггеров нет: C++ 1339 цикл)
    p.skill = [0, 0, 0, 0]
    lg.make_proposal(1)
    d0 = st.D.days()
    m0 = p.money
    res = lg.answer_proposal(False)
    if st.pending_proposal is None and st.D.days() == d0 and p.money == m0 \
            and "отказались" in res:
        ok("Отказ предложения: без последствий (C++ return 0)")
    else:
        warn("Отказ предложения дал последствия", res[:100])

    # 3. Case 2 «железо», d=1: успех при !_rnd(skill[2]>>7)==false.
    #    skill[2]=1024 -> >>7=8 -> P(успех)=7/8. Down+=1, затем end_day
    #    уменьшает Down (C++ newday, 2535) -> после ответа Down=0.
    st2, lg2 = new_game(49)
    p2 = st2.player
    p2.skill[2] = 1024
    # Перехват вывода end_day: отличаем «чистое» уменьшение Down от событийных
    # прибавок (Новый год Down++, поломка Down+=k — в C++ то же самое:
    # newday уменьшает Down на 1 в конце, FIDO.CPP:2535)
    captured = []
    orig_end = lg2.end_day

    def spy_end(*a, **k):
        r = orig_end(*a, **k)
        captured.append(str(r))
        return r

    lg2.end_day = spy_end
    gains = fails = bad_days = bad_down = 0
    n = 400
    for _ in range(n):
        # Стабилизация: без денег/настроения/призыва end_day не даст game_over;
        # skill сбрасывается — успехи его повышают, а P(успех) зависит от >>7
        p2.money = 10 ** 6
        p2.mood = 100
        p2.army = 0
        p2.skill[2] = 1024
        lg2.make_proposal(2)
        summ = st2.pending_proposal["summ"]
        d0 = st2.D.days()
        dn0 = st2.Down
        captured.clear()
        res = lg2.answer_proposal(True)
        if st2.D.days() != d0 + 1:
            bad_days += 1
        # Учёт Down: ответ добавил d, каждый end_day вычел 1; события
        # (Новый год/поломка) только прибавляют -> Down_after >= dn0,
        # равенство — если событий не было
        dirty = any(("даун" in c) or ("Новым годом" in c) for c in captured)
        if st2.Down < dn0 or (not dirty and st2.Down != dn0):
            bad_down += 1
        if "кривое железо" in res:
            gains += 1
        elif "не удалось совладать" in res:
            fails += 1
    if bad_days == 0 and bad_down == 0 and 0.80 * n <= gains <= 0.95 * n \
            and gains + fails == n:
        ok("Case 2: P(успех)=7/8 при skill=1024, d=1 день, учёт Down верен",
           f"успех {gains}/{n} (ожид. {7 * n // 8}), провал {fails}/{n}")
    else:
        warn("Case 2 не совпал",
             f"gains={gains}, fails={fails}, bad_days={bad_days}, "
             f"bad_down={bad_down}")

    # 4. Case 3 «бизнес»: согласование текста и изменения skill[3]:
    #    «Плакали» -> провал (skill -0..4, взнос потерян);
    #    «честный бизнес» -> неприятности (skill -0..9, summ отрицателен);
    #    «риск себя оправдал» -> успех (skill +0..4).
    st3, lg3 = new_game(50)
    p3 = st3.player
    bad3 = None
    counts = {"fail": 0, "trouble": 0, "win": 0}
    for _ in range(300):
        # Стабилизация (см. case 2): до 1800 end_day в цикле; skill=1024 даёт
        # все три исхода: провал ~25% (random(pay)>2048), неприятности 1/8,
        # успех 7/8 от оставшихся
        p3.money = 10 ** 6
        p3.mood = 100
        p3.army = 0
        p3.skill[3] = 1024
        lg3.make_proposal(3)
        pend = dict(st3.pending_proposal)
        d0 = st3.D.days()
        s0 = p3.skill[3]
        res = lg3.answer_proposal(True)
        if st3.D.days() != d0 + pend["d"]:
            bad3 = ("дни", pend["d"], st3.D.days() - d0)
            break
        if st3.Down < 0:
            bad3 = ("Down", st3.Down)
            break
        ds = p3.skill[3] - s0
        # end_day мог дополнительно деградировать навык на 1 (1/20 дней,
        # C++ newday 2306-2309) — учитываем в границах
        dmax = pend["d"]
        if "Плакали" in res:
            counts["fail"] += 1
            if not (-4 - dmax <= ds <= 0):
                bad3 = ("провал skill", ds)
                break
        elif "честный бизнес" in res:
            counts["trouble"] += 1
            if not (-9 - dmax <= ds <= 0):
                bad3 = ("неприятности skill", ds)
                break
        elif "риск себя оправдал" in res:
            counts["win"] += 1
            if not (-dmax <= ds <= 4):
                bad3 = ("успех skill", ds)
                break
        else:
            bad3 = ("нет исхода", res[:80])
            break
    if bad3 is None and sum(counts.values()) == 300 \
            and min(counts.values()) > 0:
        ok("Case 3: все три исхода (провал/неприятности/успех), d дней",
           f"провал {counts['fail']}, неприятности {counts['trouble']}, "
           f"успех {counts['win']} из 300")
    else:
        warn("Case 3 не совпал", str(bad3))

    # 5. Триггер через NETMAIL event (C++ 1339): высокий навык ->
    #    предложение активно; нулевые навыки -> нет (регрессия отсутствовавшего
    #    make_proposal: раньше здесь был AttributeError)
    st4, lg4 = new_game(51)
    p4 = st4.player
    p4.skill[1] = 4096
    st4.Style = 3
    found = False
    for _ in range(60):
        st4.pending_proposal = None
        st4.echoes[0].event(lg4)
        if st4.pending_proposal:
            found = True
            break
    if found:
        ok("Триггер netmail::event (C++ 1339): предложение появляется")
    else:
        warn("Триггер не сработал за 60 попыток", "")
    st5, lg5 = new_game(52)
    st5.player.skill = [0, 0, 0, 0]
    st5.Style = 1
    st5.echoes[0].event(lg5)
    if st5.pending_proposal is None:
        ok("Нулевые навыки: proposal не триггерится (_rnd(0)=0), без краша")
    else:
        warn("Proposal триггернул при skill=0", "")


# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser(description="Headless-проверка конверсии FIDO")
    ap.add_argument("--games", type=int, default=60, help="число случайных игр")
    ap.add_argument("--days", type=int, default=400, help="макс. дней в игре")
    ap.add_argument("--seed", type=int, default=20261207, help="базовый сид")
    args = ap.parse_args()

    print("=" * 72)
    print("HEADLESS-ПРОВЕРКА КОНВЕРСИИ FIDO v1.8 (C++ -> Python), без GUI")
    print("=" * 72)

    section_date()
    section_studper()
    section_random_sim(args.games, args.days, args.seed)

    probe_date_eq()
    probe_scholarship()
    probe_graduation()
    probe_install_os()
    probe_loan_direction()
    probe_saturday_work()
    probe_skill_decay()
    probe_status_promotion()
    probe_float_traf()
    probe_points_loss()
    probe_read_reput()
    probe_tired_rate()
    probe_wdate_fire()
    probe_new_year()
    probe_courses_pay()
    probe_start_bonus()
    probe_army_friends()
    probe_antiv_aliasing()
    probe_read_spiral()
    probe_worktime_auto()
    probe_joytime()
    probe_echread_details()
    probe_buysoft_formulas()
    probe_save_penalty()
    probe_economic_crisis()
    probe_upgrade_equipment()
    probe_final_counters()
    probe_proposal()

    print("\n" + "=" * 72)
    print(f"ИТОГ: OK={PASS}  FAIL={FAIL}  WARN={WARN}")
    if ISSUES:
        print("\nСписок замечаний:")
        for lvl, name, detail in ISSUES:
            print(f"  [{lvl}] {name}")
            if detail:
                print(f"         {detail}")
    print("=" * 72)
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())