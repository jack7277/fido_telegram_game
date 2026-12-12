# КРИТИЧЕСКИЕ ОШИБКИ В PYTHON РЕАЛИЗАЦИИ FIDO

> **СТАТУС (сверка 2026-12-12): все 10 ошибок ИСПРАВЛЕНЫ.**
> Отчёт — исторический (состояние кода до коммита `ce72423` «1.0.1: полный
> аудит структур/переменных/функций C++»). Исправления подтверждены построчной
> сверкой с кодом и HEADLESS_AUDIT.md (100% паритет, OK=52, FAIL=0, WARN=0):
>
> 1. ✅ `studper` — точный код из отчёта (models.py:704-714);
> 2. ✅ усталость в `end_day` — обрабатывается ПЕРЕД сменой дня (game_logic.py:652-667);
> 3. ✅ `mailtime()` — реализована (game_logic.py:2540): сброс BBS, [+] раз в месяц, трафик, поинты, софт сисопа;
> 4. ✅ `calculate_echo_time` — `round()` вместо `int()` (game_logic.py:449);
> 5. ✅ недоработка на работе → штраф/увольнение по C++ 2126-2142 (game_logic.py:516-531);
> 6. ✅ рост навыков на работе по C++ 2114-2122, включая премию/понижение 1/20 (game_logic.py:486-505);
> 7. ✅ сессия/допуск — в `check_session()` после смены даты, как C++ studtime в newday (game_logic.py:1824-1826);
> 8. ✅ займ — направление «друг занимает у ВАС» по C++ 2381-2388 (game_logic.py:2939-2967);
> 9. ✅ кризис — `lrandom(money>>1)+50` с семантикой C++ (game_logic.py:2744, лямбда `lrandom` — game_logic.py:34);
> 10. ✅ износ — `wear()` (C++ 1678-1682) + потеря секторов HDD/поломки comp/modem (game_logic.py:212, 868, 906-917).
>
> Дополнительно аудитом найдены и исправлены другие расхождения (полный список
> в HEADLESS_AUDIT.md, в т.ч. сознательные отклонения и удалённые не-C++ механики).

## ИСПОЛНИТЕЛЬНОЕ РЕЗЮМЕ

После систематического сравнения оригинального C++ кода (FIDO.CPP, DATE.CPP) с Python реализацией (game_logic.py, models.py) обнаружено **7 КРИТИЧЕСКИХ ОШИБОК** и множество мелких несоответствий.

---

## 🔴 КРИТИЧЕСКАЯ ОШИБКА #1: studper() - Неправильное определение периодов обучения

**ФАЙЛ:** models.py, строки 430-438
**ПРИОРИТЕТ:** КРИТИЧЕСКИЙ
**ВЛИЯНИЕ:** Неправильная работа университета, сессий, стипендий

### Проблема:
В C++ используется формат даты `день.месяц` (например, `25.01` = 25 января).
В Python код неправильно интерпретирует эти значения.

### Текущий код:
```python
def studper(d: Date) -> int:
    md = d.month() + d.day() / 100.0
    if md < 1.25 or (md >= 1.06 and md < 25.06):  # ❌ ОШИБКА!
        return 0  # Сессия
    elif md >= 1.09 or (md >= 6.02 and md < 1.06):  # ❌ ОШИБКА!
        return 1  # Семестр
    else:
        return 2  # Каникулы
```

### Правильный код:
```python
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
```

---

## 🔴 КРИТИЧЕСКАЯ ОШИБКА #2: end_day() - Неправильный порядок обработки усталости

**ФАЙЛ:** game_logic.py, строки 253-408
**ПРИОРИТЕТ:** КРИТИЧЕСКИЙ
**ВЛИЯНИЕ:** Неправильный баланс игры, усталость не снижается корректно

### Проблема:
В C++ ПЕРЕД установкой нового дня обрабатывается усталость от недосыпа и общая усталость.
В Python этого нет.

### Отсутствует в Python:
```python
# ПЕРЕД установкой нового дня - обработка усталости
if self.state.Time < 6 * 60:
    p.tired += (6 * 60 - self.state.Time) / 30

p.tired -= self.state.Time / 30.0 * 4
if p.tired <= 0:
    p.tired = 0
else:
    mood_loss = p.tired % 50
    p.mood -= mood_loss
```

### Правильная последовательность в end_day():
```python
def end_day(self):
    # 1. СНАЧАЛА обработка усталости (C++ строки 2294-2296)
    if self.state.Time < 6 * 60:
        p.tired += (6 * 60 - self.state.Time) / 30

    p.tired -= self.state.Time / 30.0 * 4
    if p.tired <= 0:
        p.tired = 0
    else:
        p.mood -= p.tired % 50

    # 2. ЗАТЕМ переход на новый день
    self.state.D += 1
    self.state.Time = 20 * 60

    # 3. ЗАТЕМ проверка пересыпания
    if p.tired > 32:
        sleep_time = (8 + random.randint(0, 3)) * 60 + 10 + random.randint(0, 9) * 5
        self.state.Time -= sleep_time
        p.tired -= sleep_time * 4 / 30.0
        if p.tired < 0:
            p.tired = 0
        events.append(f"😴 Вы проспали {sleep_time // 60}ч {sleep_time % 60}м!")

    # ... остальная логика end_day
```

---

## 🔴 КРИТИЧЕСКАЯ ОШИБКА #3: Отсутствует функционал mailtime()

**ФАЙЛ:** game_logic.py (отсутствует)
**ПРИОРИТЕТ:** КРИТИЧЕСКИЙ
**ВЛИЯНИЕ:** Неправильная работа эхоконференций, BBS, модераторских [+]

### Проблема:
В C++ функция `mailtime()` (FIDO.CPP строки 2202-2286) вызывается ЕЖЕДНЕВНО и выполняет критически важную логику:

1. Сброс времени на BBS
2. Добавление нового софта на BBS
3. Обработка модераторских [+] от всех эхо (не только при чтении)
4. Правильный расчет траффика эхо
5. Автоматическое чтение эхо (если статус Point+)
6. Обработка потерянных сообщений
7. Обработка софта для сисопов

### Что нужно добавить:

```python
def mailtime(self):
    """Обработка почты и эхоконференций (вызывается ежедневно)"""
    p = self.state.player
    events = []
    lost_messages = 0

    # 1. Сброс времени и добавление софта на BBS
    for bbs in self.state.bbses:
        bbs.time = bbs.mxtime
        bbs.soft += random.randint(0, 150 * (bbs.modem + 1))

    # 2. Обработка эхоконференций
    for i, echo in enumerate(self.state.echoes):
        # Сброс [+] каждый месяц
        if self.state.D.day() == self.state.SD.day() and echo.stat != 2 and echo.izverg and random.randint(0, 3) == 0:
            echo.plus = 0

        # Снижение read
        echo.read = max(0, echo.read - 25)

        if echo.stat > 0:
            if not self.state.Down:
                # Модераторские эхо
                if echo.stat == 2:
                    if not echo.read:
                        echo.traf *= (5.0 - self.state.Style + random.randint(0, 4)) / 10

                    if echo.traf <= 2:
                        # Эхо закрылось!
                        events.append(f"❌ Модерируемая эхо {echo.name} закрылась! Траффик упал до 0.")
                        self.delete_echo(i)
                        p.mood -= 10
                        p.reput -= 4 + self.state.Style
                        break
                else:
                    # Обычные эхо
                    if i > 0:
                        echo.traf += random.randint(-3, 5)
                        if echo.traf <= 2:
                            echo.traf = random.randint(5, 9)

                    # Модераторские проверки
                    if (echo.mark < 2 or p.points) and random.randint(0, echo.new1) + 1 > echo.newm:
                        # Вызов модераторской проверки
                        plus_result = self.check_moderator_plus(echo)
                        if plus_result.get("got_plus"):
                            events.append(f"⚠️ [{echo.plus}+] от модератора {echo.name}")

                # Ограничение траффика
                if echo.traf >= 1000:
                    echo.traf = 1800

                # Новые сообщения
                echo.newm += echo.traf // 2
                echo.msg += echo.traf // 2

                # Лимиты сообщений
                lim = (echo.traf // 200 + 1) * 100
                if echo.msg > lim:
                    echo.msg = lim
                if echo.newm > lim:
                    if echo.mark < 2:
                        lost_messages += echo.newm - lim
                    echo.newm = lim

                echo.new1 = echo.newm
        else:
            # Отключенные эхо
            if echo.dl == self.state.D:
                echo.plus = 0

            # Поинты запрашивают подключение
            if random.randint(0, p.points) > random.randint(0, 15) and echo.plus < 3 and not self.state.Down and i > 1:
                events.append(f"📡 Поинты запрашивают подключение к {echo.name}")

    if self.state.Down:
        return events

    # 3. Потерянные сообщения
    if lost_messages > 0:
        mood_loss = (random.randint(0, lost_messages) >> 1) % 30
        p.mood -= mood_loss
        events.append(f"😢 Вы не успели прочесть все письма, и это портит ваше настроение (-{mood_loss})")

    # 4. Автоматическое чтение эхо для Point+
    if p.status > 0 and not self.state.Down:
        # auto_read_result = self.echread(auto=True)
        pass  # Вызов автоматического чтения

    # 5. Настроение от поинтов
    if p.points > 0:
        mood_gain = random.randint(0, p.points >> 3)
        if mood_gain > 0:
            p.mood += mood_gain

    # 6. Софт для сисопов
    if p.sysop:
        soft_kb = random.randint(0, 150 * (p.modem + 1))
        p.soft += soft_kb
        p.virus += 1 if random.randint(0, soft_kb) < (soft_kb >> 3) else 0

        time_spent = int(soft_kb * 0.1 + random.randint(0, 19))
        self.state.Time -= time_spent

        if self.state.Time < 0:
            mood_loss = (random.randint(0, -self.state.Time) >> 1) % 30
            p.mood -= mood_loss
            events.append(f"😢 Вы не успели следить за своим BBS, и это портит настроение (-{mood_loss})")
            self.state.Time = 1

    return events
```

---

## 🔴 КРИТИЧЕСКАЯ ОШИБКА #4: calculate_echo_time() - int() вместо round()

**ФАЙЛ:** game_logic.py, строки 145-154
**ПРИОРИТЕТ:** СРЕДНИЙ
**ВЛИЯНИЕ:** Неправильный расчет времени чтения эхо (может быть на 1-2 минуты меньше)

### Текущий код:
```python
return max(1, int(time))
```

### Правильный код:
```python
return max(1, round(time))
```

---

## 🔴 КРИТИЧЕСКАЯ ОШИБКА #5: work() - Отсутствует обработка недостаточного времени

**ФАЙЛ:** game_logic.py, строки 156-199
**ПРИОРИТЕТ:** КРИТИЧЕСКИЙ
**ВЛИЯНИЕ:** Невозможно быть уволенным за недостаточное время на работу

### Что нужно добавить после вычитания времени:

```python
def work(self) -> str:
    # ... существующий код ...

    self.state.Time -= work_time

    # ДОБАВИТЬ:
    if self.state.Time < 0:
        # Недостаточно времени на работу
        if random.randint(0, -self.state.Time) > 30:
            # Серьезное нарушение
            penalty = int(self.state.Time / 2 / p.wtime * p.income)
            penalty = (penalty // 5) * 5  # Округление до 5

            if penalty < -50 or p.income + penalty < 50:
                # Увольнение
                return self.fire_from_job() + "\n⚠️ Вы уделили недостаточно внимания работе!"
            else:
                # Штраф
                p.income += penalty
                return f"⚠️ Вы уделили недостаточно внимания работе!\nВам зарплату уменьшили на ${-penalty}"

        self.state.Time = 1

    # ... остальной код ...
```

---

## 🔴 КРИТИЧЕСКАЯ ОШИБКА #6: work() - Неправильная логика роста навыков

**ФАЙЛ:** game_logic.py, строки 182-186
**ПРИОРИТЕТ:** СРЕДНИЙ
**ВЛИЯНИЕ:** Слишком быстрый/медленный рост навыков

### Текущий код:
```python
if random.randint(1, 100) <= 20:
    p.skill[p.wprof] += 1
```

### Правильный код (C++ строки 2113-2122):
```python
# Рост навыков (только если достаточно времени)
if self.state.Time > p.wtime:
    # Вероятность роста зависит от времени работы
    if random.randint(0, p.wtime // 90) > 0:
        # Величина роста зависит от времени работы и усталости
        skill_increase = random.randint(0, p.wtime // 120) - random.randint(0, p.tired >> 2) // 2

        if skill_increase > 0:
            p.skill[p.wprof] += skill_increase

            # Шанс 1 из 20 на премию/штраф
            if random.randint(0, 19) == 0:
                if skill_increase > 0:
                    bonus = random.randint(0, p.income // 20) + 5
                    p.income += bonus
                    skill_msg = f"\n💰 Премия: +${bonus} к зарплате за квалификацию!"
                else:
                    penalty = random.randint(0, p.income // 20) + 5
                    p.income -= penalty
                    skill_msg = f"\n⚠️ Штраф: -${penalty} за плохую работу!"
```

---

## 🔴 КРИТИЧЕСКАЯ ОШИБКА #7: studtime() - Отсутствует проверка сессии

**ФАЙЛ:** game_logic.py, строки 887-953
**ПРИОРИТЕТ:** КРИТИЧЕСКИЙ
**ВЛИЯНИЕ:** Неправильная работа университета

### Проблема:
В C++ (строки 2154-2174) ПЕРЕД учёбой проверяется, не конец ли сессии.
В Python эта проверка в check_session(), но она вызывается ПОСЛЕ study_day().

### Правильный код:
```python
def study_day(self) -> str:
    p = self.state.player

    if not p.sprof or p.sdays < 0:
        return ""

    # ДОБАВИТЬ ПРОВЕРКУ СЕССИИ:
    if p.spay < 0:  # Университет
        # Конец сессии (25 января или 25 июня)
        if (self.state.D.day() == 25 and self.state.D.month() == 1) or \
           (self.state.D.day() == 25 and self.state.D.month() == 6):

            if p.mark < 3.0:
                return self.expel_student("❌ Вы провалили сессию и отчислены!")
            elif p.mark < 4.5:
                p.spay = -30
                p.mood = min(150, p.mood + 5)
                return "📖 Вы сдали сессию...\n💵 Стипендия: $30"
            elif p.mark < 5.0:
                p.spay = -40
                p.mood = min(150, p.mood + 10)
                return "📖 Вы сдали сессию хорошо!\n💵 Стипендия: $40"
            else:
                p.spay = -50
                p.mood = min(150, p.mood + 15)
                return "🎓 Вы сдали сессию отлично!\n💵 Стипендия: $50"

        # Начало сессии (2 января или 1 июня) - проверка допуска
        if (self.state.D.day() == 2 and self.state.D.month() == 1) or \
           (self.state.D.day() == 1 and self.state.D.month() == 6):

            if p.mark < 2.5:
                return self.expel_student("❌ Вы не сдали зачёты и отчислены!")

    # ... остальная логика study_day
```

---

## ДОПОЛНИТЕЛЬНЫЕ МЕЛКИЕ ОШИБКИ

### 8. check_life_events() - Неправильная логика займов от друзей

**ФАЙЛ:** game_logic.py, строки 1659-1667

C++ код (FIDO.CPP строки 2381-2388):
```cpp
if (D.day()<20 && random(10)<_rnd(you.friends) && you.money>100)
{l=lrandom(you.money>>3)+5;
 sprintf(s,"Твой друг $%ld у тебя на месяц занял. Дашь?",l);
 if (yn(s,auto_[1])) {you.money-=l;you.debt-=l;chrep(random(3)+1);}
 else
 {message("Задолбал не способностью угодить...",0x4F,1+auto_[1]);
  if (lrandom(you.money/l)>8) you.friends--;
 }
}
```

В C++ **ДРУГ ЗАНИМАЕТ У ВАС** (`you.money -= l; you.debt -= l`).
В Python **ВЫ ЗАНИМАЕТЕ У ДРУГА** (`p.money += loan; p.debt += loan`).

**ЭТО ПРОТИВОПОЛОЖНАЯ ЛОГИКА!**

### 9. check_economic_crisis() - Неправильный расчет потери денег

**ФАЙЛ:** game_logic.py, строки 1435-1442

C++ код (строка 2408):
```cpp
l=lrandom(you.money>>1)+50
```

Python код (строка 1436):
```python
loss = random.randint(50, p.money // 2)
```

В C++ используется `lrandom()` - это НЕ обычный random! Это случайное большое число.
Определение (FIDO.CPP строки 22-23):
```cpp
dword lrandom(dword x)
{return x?(_rnd(0xFFFFL)*_rnd(0xFFFF) % x):0;}
```

Это более равномерное распределение больших чисел.

### 10. Отсутствует обработка износа оборудования

**ФАЙЛ:** game_logic.py

В C++ (строки 2423-2484) есть детальная обработка износа:
- Вирусы повреждают софт
- HDD ломается (потеря секторов)
- Компьютер ломается (требует ремонта или покупки нового)
- Модем ломается

В Python есть только простая проверка (строки 271-273):
```python
if random.randint(1, 100) <= 2:
    events.append("⚠️ Обнаружен износ оборудования!")
    p.creli -= random.randint(100, 500)
```

Но нет обработки последствий!

---

## РЕКОМЕНДАЦИИ ПО ПРИОРИТЕТАМ ИСПРАВЛЕНИЯ

1. **НЕМЕДЛЕННО**: Ошибка #1 (studper) - ломает учёбу
2. **НЕМЕДЛЕННО**: Ошибка #2 (усталость в end_day) - ломает баланс
3. **ВЫСОКИЙ**: Ошибка #3 (mailtime) - критичная функциональность
4. **ВЫСОКИЙ**: Ошибка #5 (увольнение за время) - важная механика
5. **ВЫСОКИЙ**: Ошибка #7 (проверка сессии) - ломает учёбу
6. **СРЕДНИЙ**: Ошибка #6 (рост навыков на работе)
7. **СРЕДНИЙ**: Ошибка #4 (round vs int)
8. **НИЗКИЙ**: Ошибки #8-10 (мелкие несоответствия)

---

## ИТОГО

Обнаружено **7 критических ошибок** и **3+ мелких несоответствия**.

Основные проблемы:
1. Неправильная логика определения периодов учёбы
2. Отсутствие ключевой функции mailtime()
3. Неправильный порядок обработки усталости
4. Отсутствие механики увольнения за недостаточное время
5. Упрощенная логика роста навыков

Все ошибки задокументированы с указанием строк кода, примеров и правильных реализаций.
