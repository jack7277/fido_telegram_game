"""
Game logic for FIDO simulator
Converted from C++ to Python 3
"""
import random
from typing import List, Tuple, Optional
from loguru import logger
from models import (Person, GameState, Echo, BBS, Date, STATUS_NAMES,
                    PROF_NAMES, MODEM_SPEEDS, COMPUTERS, HDD_SIZES,
                    MODEM_PRICES, COMP_PRICES, HDD_PRICES, OS_INFO, studper, random_choice)


class GameLogic:
    """Main game logic controller"""

    def __init__(self, state: GameState):
        self.state = state

    def new_game(self, player_name: str, city_idx: int = 0, stable: bool = True):
        """Start a new game"""
        try:
            logger.info(f"Creating new game for {player_name}, city={city_idx}, stable={stable}")
            self.state.player.name = player_name
            self.state.City = city_idx
            self.state.Stable = 1 if stable else 0
            self.state.D = Date(1, 1, 1990)
            self.state.SD = Date(1, 1, 1990)
            self.state.Time = 20 * 60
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

    def read_echo(self, echo_idx: int) -> str:
        """Чтение сообщений из эхоконференции"""
        if echo_idx >= len(self.state.echoes):
            return "❌ Неверная эхоконференция"

        echo = self.state.echoes[echo_idx]
        if echo.stat == 0:
            return f"❌ Вы не подключены к {echo.name}"

        # Расчёт затраченного времени
        time_spent = self.calculate_echo_time(echo_idx)
        if time_spent > self.state.Time:
            return "❌ Недостаточно времени"

        self.state.Time -= time_spent

        # Random events based on echo type
        events = []
        p = self.state.player

        # Изменения настроения
        if echo.name == "RU.ANEKDOT":
            mood_change = random.randint(1, 5)
            p.mood += mood_change
            events.append(f"😂 +{mood_change} настроение от анекдотов")
            # Шанс получить [+]
            if random.randint(1, 100) <= int(echo.izverg * (self.state.Style + 1) * 2):
                echo.plus += 1
                events.append("⚠️ Вы получили [+] от модератора!")
                p.mood -= 3

        elif "JOB" in echo.name:  # *JOB с префиксом города
            # Предложения работы
            if random.randint(1, 100) <= 20:
                prof_idx = random.randint(1, 3)
                salary = random.randint(200, 1000)
                events.append(f"💼 Предложение работы: {PROF_NAMES[prof_idx]} - ${salary}/месяц")

        elif echo.name == "VERY.COOL":
            if random.randint(1, 100) <= 15:
                events.append("💡 Вы узнали что-то полезное!")
                p.reput += 1

        elif echo.name == "SU.HARDW":
            p.skill[2] += 1  # Навык Hardware
            events.append("🔧 +1 навык Hardware")

        elif echo.name == "SU.SOFTW":
            p.skill[1] += 1  # Навык Programming
            events.append("💻 +1 навык Programming")

        elif "POINT" in echo.name:  # *POINT с префиксом города
            if p.status >= 2:  # Node или выше
                if random.randint(1, 100) <= 30:
                    events.append("📧 Point запрашивает подключение")

        # Отметить сообщения как прочитанные
        echo.newm = max(0, echo.newm - random.randint(1, 10))

        result = f"📖 Читаем {echo.name}...\n⏱ Потрачено времени: {time_spent}мин\n"
        if events:
            result += "\n" + "\n".join(events)
        else:
            result += "\n📰 Вы прочитали несколько сообщений..."

        return result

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

    def work(self) -> str:
        """Работать в течение дня"""
        p = self.state.player
        if p.wprof == 0:
            # Получаем префикс города для отображения в сообщении
            from models import CITIES
            city_prefix = CITIES[self.state.City]["prefix"] if self.state.City < len(CITIES) else "MO."
            return f"❌ У вас нет работы. Проверьте эхо {city_prefix}JOB для поиска вакансий."

        if self.state.Time < 60:
            return "❌ Недостаточно времени для работы (минимум 1 час)"

        # Проверка выходного дня
        if self.state.D.weekday() == 6:  # Воскресенье
            return "😴 Сегодня воскресенье, выходной!"

        # Calculate work time and earnings
        work_time = min(self.state.Time, p.wtime)
        daily_wage = p.income / 30
        earned = int((work_time / 60.0) * (daily_wage / 8))

        p.money += earned
        p.wdays += 1
        self.state.Time -= work_time

        # Проверка недостаточного времени на работу
        if self.state.Time < 0:
            if random.randint(0, -self.state.Time) > 30:
                # Серьезное нарушение
                penalty = int(self.state.Time / 2 / p.wtime * p.income)
                penalty = (penalty // 5) * 5  # Округление до 5

                if penalty < -50 or p.income + penalty < 50:
                    # Увольнение
                    old_job = PROF_NAMES[p.wprof]
                    p.wprof = 0
                    p.wdays = 0
                    p.income = 0
                    p.wtime = 0
                    p.osreq = 0
                    self.state.Time = 1
                    return f"🔥 Вы были уволены с работы {old_job}!\n⚠️ Причина: недостаточно времени уделили работе!"
                else:
                    # Штраф
                    p.income += penalty
                    self.state.Time = 1
                    return (f"⚠️ Вы уделили недостаточно внимания работе!\n"
                            f"💸 Зарплата уменьшена на ${-penalty}\n"
                            f"💵 Новая зарплата: ${p.income}/мес")

            self.state.Time = 1

        # Skill improvement (правильная логика из C++)
        skill_msg = ""
        if self.state.Time > p.wtime:
            # Вероятность роста зависит от времени работы
            if p.wtime > 0 and random.randint(0, p.wtime // 90) > 0:
                # Величина роста зависит от времени работы и усталости
                skill_increase = random.randint(0, p.wtime // 120) - random.randint(0, int(p.tired) >> 2) // 2

                if skill_increase > 0:
                    p.skill[p.wprof] += skill_increase
                    skill_msg = f"\n📈 +{skill_increase} {PROF_NAMES[p.wprof]} skill"

                    # Шанс 1 из 20 на премию
                    if random.randint(0, 19) == 0:
                        bonus = random.randint(0, p.income // 20) + 5
                        p.income += bonus
                        skill_msg += f"\n💰 Премия: +${bonus} к зарплате за квалификацию!"
                elif skill_increase < 0:
                    # Шанс 1 из 20 на штраф
                    if random.randint(0, 19) == 0:
                        penalty = random.randint(0, p.income // 20) + 5
                        p.income = max(50, p.income - penalty)
                        skill_msg = f"\n⚠️ Штраф: -${penalty} за плохую работу!"

        # Усталость
        fatigue_msg = ""
        if p.tired > 50:
            fatigue_msg = "\n😴 Вы устали, эффективность работы снизилась"

        return (f"💼 Отработано {work_time // 60}ч {work_time % 60}м\n"
                f"💵 Заработано: ${earned}\n"
                f"📊 Всего отработано дней: {p.wdays}"
                f"{skill_msg}{fatigue_msg}")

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

    def entertainment(self) -> str:
        """Провести время за развлечениями"""
        p = self.state.player

        if self.state.Time < 60:
            return "❌ Недостаточно времени (минимум 1 час)"

        ent_time = min(self.state.Time, random.randint(2 * 60, 4 * 60))
        cost = random.randint(10, 50)

        if p.money < cost:
            return "❌ Недостаточно денег для развлечений"

        p.money -= cost
        self.state.Time -= ent_time

        mood_boost = random.randint(10, 25)
        p.mood = min(150, p.mood + mood_boost)

        activities = ["кино", "игры", "друзья", "музыка", "чтение", "программирование для удовольствия"]
        activity = random.choice(activities)

        return (f"🎮 Вы провели {ent_time // 60}ч за: {activity}\n"
                f"💵 Потрачено: ${cost}\n"
                f"😊 Настроение: +{mood_boost} (теперь {p.mood}%)")

    def end_day(self) -> str:
        """End current day and start new one"""
        try:
            logger.info(f"Ending day for player {self.state.player.name}, current day: {self.state.D}")
            p = self.state.player
            events = []

            # Ежедневные расходы
            p.money += int(p.expens/30)
            events.append(f"💸 Ежедневные расходы: ${abs(int(p.expens/30))}")

            # Проверка долга
            if p.money < 0:
                p.debt += abs(p.money)
                p.money = 0
                events.append(f"⚠️ Вы в долгах: ${p.debt}")

            # Износ оборудования
            if random.randint(1, 100) <= 2:  # 2% шанс
                events.append("⚠️ Обнаружен износ оборудования! Требуется обслуживание.")
                p.creli -= random.randint(100, 500)

            # Study (automatic for students)
            study_msg = self.study_day()
            if study_msg:
                events.append(study_msg)

            # 1. Обработка усталости от недосыпа (ПЕРЕД сменой дня)
            if self.state.Time < 6 * 60:
                tiredness_increase = (6 * 60 - self.state.Time) / 30
                p.tired += tiredness_increase

            # Снижение усталости от отдыха
            p.tired -= self.state.Time / 30.0 * 4
            if p.tired <= 0:
                p.tired = 0
            else:
                # Снижение настроения от усталости
                mood_loss = int(p.tired) % 50
                if mood_loss > 0:
                    p.mood -= mood_loss
                    events.append(f"😫 Настроение упало из-за усталости (-{mood_loss})")

            # 2. Переход на новый день
            self.state.D += 1
            self.state.Time = 20 * 60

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

            # Обработка почты и эхоконференций
            mail_events = self.mailtime()
            events.extend(mail_events)

            # Обработка BBS down/up (отдельно от mailtime)
            for bbs in self.state.bbses:
                # Снятие статуса TWIT иногда
                if bbs.mxtime == -1:
                    if random.randint(0, 19) == 0:  # Шанс 1 из 20
                        bbs.mxtime = 0
                        events.append(f"✅ {bbs.name} снял статус TWIT!")
                # Случайное отключение/включение BBS
                if random.randint(0, 19) == 0:  # Шанс 1 из 20
                    bbs.down = 1 - bbs.down
                    if bbs.down:
                        events.append(f"🔴 {bbs.name} временно не работает")
                    else:
                        # При возвращении может измениться модем
                        bbs.modem = random.randint(0, 5)
                        events.append(f"✅ {bbs.name} снова в сети!")

            # Check session results (for university)
            session_msg = self.check_session()
            if session_msg:
                events.append(session_msg)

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

            # Проверка событий на работе
            work_event = self.check_work_events()
            if work_event:
                events.append(work_event)

            # Проверка изменения друзей
            friends_event = self.check_friends_change()
            if friends_event:
                events.append(friends_event)

            # Проверка событий в жизни (займы, долги)
            life_events = self.check_life_events()
            events.extend(life_events)

            # Проверка событий с поинтами (только для Point и выше)
            if p.status >= 1:
                points_event = self.check_points_event()
                if points_event.get("connected", 0) > 0:
                    events.append(
                        f"📡 Подключено новых поинтов: {points_event['connected']}\n"
                        f"   📊 Всего поинтов: {p.points}\n"
                        f"   ⭐ Репутация: +{points_event['reputation_gain']}\n"
                        f"   📧 Траффик увеличен на {points_event['traffic_increase']}%"
                    )

            # Проверка условий окончания игры
            if p.mood <= 0:
                return "💀 КОНЕЦ ИГРЫ: Депрессия сломила вас...\n" + "\n".join(events)

            if p.debt > 5000:
                return "💀 КОНЕЦ ИГРЫ: Коллекторы добрались до вас...\n" + "\n".join(events)

            # Проверка повышения статуса
            if p.reput >= 1000 and p.status < 3:
                p.status = 3
                events.append("🎉 ПОЗДРАВЛЯЕМ! Вы стали NC!")
            elif p.reput >= 128 and p.status < 2:
                p.status = 2
                events.append("🎉 Вы стали NODE!")
            elif p.reput >= 32 and p.status < 1:
                p.status = 1
                events.append("🎉 Вы стали POINT!")

            result = f"📅 Новый день: {self.state.D}\n\n" + "\n".join(events)
            logger.debug(f"Day ended successfully, new day: {self.state.D}")
            return result
        except Exception as e:
            logger.exception(f"Error in end_day: {e}")
            return f"❌ Ошибка при завершении дня: {str(e)}"

    def link_echo(self, echo_idx: int) -> str:
        """Подключиться к эхоконференции"""
        if echo_idx >= len(self.state.echoes):
            return "❌ Неверная эхоконференция"

        echo = self.state.echoes[echo_idx]
        p = self.state.player

        if echo.stat > 0:
            return f"⚠️ Уже подключены к {echo.name}"

        # Проверка требований
        if "POINT" in echo.name and p.status < 1:
            return "❌ Вам нужен статус минимум Point для доступа к этому эхо"

        echo.stat = 1
        p.reput += 1
        return f"✅ Подключены к {echo.name}!"

    def upgrade_equipment(self, equip_type: str) -> str:
        """Улучшение компьютера, модема или HDD"""
        p = self.state.player

        if equip_type == "computer":
            if p.comp >= len(COMPUTERS) - 1:
                return "✅ У вас лучший компьютер!"
            new_idx = p.comp + 1
            cost = COMP_PRICES[new_idx]
            if p.money < cost:
                return f"❌ Недостаточно денег. Нужно ${cost}"
            p.money -= cost
            p.comp = new_idx
            p.creli = 32767  # Сброс надёжности
            return f"💻 Улучшено до {COMPUTERS[new_idx]}! Стоимость: ${cost}"

        elif equip_type == "modem":
            if p.modem >= len(MODEM_SPEEDS) - 1:
                return "✅ У вас самый быстрый модем!"
            new_idx = p.modem + 1
            cost = MODEM_PRICES[new_idx]
            if p.money < cost:
                return f"❌ Недостаточно денег. Нужно ${cost}"
            p.money -= cost
            p.modem = new_idx
            p.mreli = 32767
            return f"📞 Улучшено до {MODEM_SPEEDS[new_idx]} bps! Стоимость: ${cost}"

        elif equip_type == "hdd":
            if p.hd >= len(HDD_SIZES) - 1:
                return "✅ У вас самый большой HDD!"
            new_idx = p.hd + 1
            cost = HDD_PRICES[new_idx]
            if p.money < cost:
                return f"❌ Недостаточно денег. Нужно ${cost}"
            p.money -= cost
            p.hd = new_idx
            p.hdspace = HDD_SIZES[new_idx] * 1024
            p.hreli = 32767
            return f"💾 Улучшено до {HDD_SIZES[new_idx]}MB HDD! Стоимость: ${cost}"

        return "❌ Неверный тип оборудования"

    def borrow_money(self) -> str:
        """Занять деньги у друзей"""
        p = self.state.player

        if p.friends == 0:
            return "❌ У вас нет друзей, у которых можно занять"

        # Расчёт максимального займа на основе репутации и друзей
        max_loan = (p.money - p.debt * 3 + p.reput // 3) // 4 * p.friends
        if max_loan <= 5:
            return "😔 Ваши друзья не могут помочь сейчас..."

        loan = random.randint(max_loan // 2, max_loan)
        p.money += loan
        p.debt += loan

        return f"💰 Заняли ${loan} у друзей\n⚠️ Не забудьте вернуть до конца месяца!"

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

        # Проверка, работает ли BBS
        if bbs.down:
            return {"error": "🔴 BBS временно не работает... Извините"}

        # Симуляция набора номера с задержкой на занятость
        busy_time = random.randint(1, 50)
        if busy_time > self.state.Time:
            return {"error": "❌ Недостаточно времени (линия была занята)"}

        self.state.Time -= busy_time

        # Проверка, забанен ли пользователь (twit)
        if bbs.mxtime == -1:
            return {"error": "🚫 Вы TWIT! Сисоп забанил вас!"}

        # Первое подключение - сисоп приветствует
        if bbs.mxtime == 0:
            bbs.time = bbs.mxtime = 20 + random.randint(0, 4) * 5  # 20-40 минут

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

    def bbs_upload(self, bbs_idx: int, session_time: int, cps: int) -> dict:
        """Загрузить файлы на BBS"""
        if bbs_idx >= len(self.state.bbses):
            return {"error": "❌ Неверный BBS"}

        bbs = self.state.bbses[bbs_idx]
        p = self.state.player

        # Расчёт максимальной загрузки: ваш софт - уже скачано с BBS - уже загружено на BBS
        # Это предотвращает плохое соотношение загрузки/скачивания
        max_upload_kb = p.soft - bbs.D - bbs.U

        if max_upload_kb <= 0:
            return {"error": "📊 Лимит соотношения Upload/Download! Сначала скачайте больше или загрузите в другое место."}

        # Расчёт сколько можно загрузить за доступное время
        max_time_kb = (cps * session_time * 60) // 1024
        upload_kb = min(max_upload_kb, max_time_kb)

        if upload_kb <= 0:
            return {"error": "⏰ Недостаточно времени для загрузки"}

        # Расчёт фактически затраченного времени
        if upload_kb == max_upload_kb:
            time_taken = (upload_kb * 1024) // (cps * 60)
        else:
            time_taken = session_time

        # Проверка на загрузку вируса (катастрофа!)
        if p.virus > 0 and random.randint(0, p.virus) > 0:
            bbs.mxtime = -1  # Забанен!
            p.mood -= (9 - (p.status * 2))
            p.reput -= 5
            self.state.Time -= time_taken
            bbs.time -= time_taken
            return {
                "error": "💀 КАТАСТРОФА! Вы загрузили ВИРУС!\n"
                        "🚫 Сисоп обнаружил его и сделал вас TWIT!\n"
                        "😢 Ваша репутация серьёзно пострадала!\n"
                        "⚠️ Никогда больше не возвращайтесь сюда!",
                "time_taken": time_taken
            }

        # Successful upload
        bbs.U += upload_kb
        self.state.Time -= time_taken
        bbs.time -= time_taken

        # Reputation increase (more for beginners, less for experts)
        rep_gain = upload_kb >> (9 + (p.reput >> 5))
        if rep_gain > 0:
            p.reput += rep_gain

        # Adjust BBS time limits based on ratio
        ratio_bonus = (bbs.U - (bbs.D >> 2)) >> 8
        bbs.mxtime += 5 * random.randint(0, max(0, ratio_bonus))
        bbs.mxtime = max(5, min(180, bbs.mxtime))

        return {
            "success": True,
            "uploaded_kb": upload_kb,
            "time_taken": time_taken,
            "cps_actual": cps,
            "rep_gain": rep_gain,
            "new_time_limit": bbs.mxtime
        }

    def bbs_download(self, bbs_idx: int, session_time: int, cps: int) -> dict:
        """Скачать файлы с BBS"""
        if bbs_idx >= len(self.state.bbses):
            return {"error": "❌ Неверный BBS"}

        bbs = self.state.bbses[bbs_idx]
        p = self.state.player

        # Расчёт свободного места на HDD
        os_size = OS_INFO[p.os]["size"] if p.os < len(OS_INFO) else 0
        free_space = p.hdspace - p.soft - os_size

        if free_space <= 0:
            return {"error": "💾 Нет свободного места на HDD!"}

        # Расчёт сколько можно скачать
        max_time_kb = (cps * session_time * 60) // 1024
        download_kb = min(bbs.soft, free_space, max_time_kb)

        if download_kb <= 0:
            return {"error": "📭 Нет доступных файлов или недостаточно времени"}

        # Calculate actual time taken
        if download_kb == bbs.soft or download_kb == free_space:
            time_taken = (download_kb * 1024) // (cps * 60)
        else:
            time_taken = session_time

        # Perform download
        bbs.soft -= download_kb
        bbs.D += download_kb
        p.soft += download_kb

        self.state.Time -= time_taken
        bbs.time -= time_taken

        # Mood increase from getting software
        mood_gain = download_kb >> 11
        if mood_gain > 0:
            p.mood = min(150, p.mood + mood_gain)

        # Random chance to get antivirus
        got_antivirus = False
        if random.randint(0, 9) == 0:
            p.antiv = Date(self.state.D.day(), self.state.D.month(), self.state.D.year())
            got_antivirus = True
            p.mood = min(150, p.mood + 1)

        # Random chance to get virus
        got_virus = False
        if random.randint(0, int(download_kb)) < (download_kb >> 5):
            p.virus += 1
            got_virus = True

        # Adjust BBS time limits based on ratio
        ratio_bonus = (bbs.U - (bbs.D >> 2)) >> 8
        bbs.mxtime += 5 * random.randint(0, max(0, ratio_bonus))
        bbs.mxtime = max(5, min(180, bbs.mxtime))

        return {
            "success": True,
            "downloaded_kb": download_kb,
            "time_taken": time_taken,
            "cps_actual": cps,
            "mood_gain": mood_gain,
            "got_antivirus": got_antivirus,
            "got_virus": got_virus,
            "new_time_limit": bbs.mxtime
        }

    def bbs_read_echo(self, bbs_idx: int, echo_idx: int, session_time: int) -> dict:
        """Читать эхоконференцию с BBS"""
        if bbs_idx >= len(self.state.bbses):
            return {"error": "❌ Неверный BBS"}
        if echo_idx >= len(self.state.echoes):
            return {"error": "❌ Неверная эхоконференция"}

        bbs = self.state.bbses[bbs_idx]
        echo = self.state.echoes[echo_idx]

        # Проверка доступности эхо на этом BBS
        # Эхо 2-9 соответствуют bbs.ech[0-7]
        if echo_idx < 2 or echo_idx > 9:
            return {"error": "❌ Эхо недоступно на этом BBS"}

        ech_idx = echo_idx - 2
        if not bbs.ech[ech_idx]:
            return {"error": "❌ Эхо недоступно на этом BBS"}

        # Calculate time to read
        time_needed = int(echo.traf * echo.trafk)

        if echo.stat == 0:  # Not linked locally
            if time_needed > session_time:
                # Partial read
                read_percent = (session_time / time_needed) * 100
                time_taken = session_time
            else:
                # Full read
                read_percent = 100
                time_taken = time_needed

            self.state.Time -= time_taken
            bbs.time -= time_taken

            # Random echo event if read enough
            event_msg = ""
            if random.randint(0, 99) < read_percent:
                event_msg = echo.event(self.state.player)

            return {
                "success": True,
                "echo_name": echo.name,
                "read_percent": read_percent,
                "time_taken": time_taken,
                "event": event_msg
            }
        else:
            return {"info": "ℹ️ Вы уже подключены к этому эхо локально"}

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
        """Поступление в университет"""
        p = self.state.player

        # Проверка месяца (только июнь)
        if self.state.D.month() != 6:
            return "❌ Поступление в университет только в июне!"

        # Проверка количества попыток
        if p.tries > 3:
            return "❌ Попытайся в следующем году! (>3 попыток)"

        # Проверка навыка (нужно >= 30)
        skill_check = random.randint(0, p.skill[prof_idx])
        if skill_check < 30:
            p.tries += 1
            return f"❌ Не набрал проходной балл!\n📊 Попытка {p.tries}/3"

        # Успешное поступление!
        p.sdays = -1  # Ожидание 1 сентября
        p.sprof = prof_idx
        if p.army:
            p.army = 1  # Отсрочка от армии

        # Дата выпуска через 4 года
        p.grad = Date(20, 5, self.state.D.year() + 4)
        p.spay = -1  # Стипендия (отрицательное значение)
        p.mark = 3.5  # Начальная оценка

        return (f"🎓 Поздравляем! Вы поступили в университет!\n\n"
                f"📚 Специальность: {PROF_NAMES[prof_idx]}\n"
                f"📅 Выпуск: май {p.grad.year()}\n"
                f"🎖 Отсрочка от армии получена\n"
                f"📖 Учёба начнётся 1 сентября")

    def enroll_courses(self, prof_idx: int) -> str:
        """Поступление на курсы"""
        p = self.state.player

        # Проверка денег
        if p.money < 100:
            return "❌ Недостаточно денег! Нужно $100"

        # Оплата
        p.money -= 100
        p.spay = 100  # Платные курсы
        p.sdays = 1  # Сразу начинаются
        p.sprof = prof_idx

        # Дата окончания через 3 месяца
        p.grad = Date(self.state.D.day(), self.state.D.month() + 3, self.state.D.year())
        p.mark = 4.0  # Начальная оценка

        if p.army == 1:
            p.army = 3  # Теряем отсрочку

        return (f"📖 Вы записались на курсы!\n\n"
                f"📚 Специальность: {PROF_NAMES[prof_idx]}\n"
                f"💵 Оплачено: $100\n"
                f"📅 Окончание: {p.grad}\n"
                f"⏰ Учёба начинается сегодня!")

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
        """Бросить учёбу"""
        p = self.state.player

        if not p.sprof:
            return "❌ Вы не учитесь"

        # Сброс параметров
        old_prof = PROF_NAMES[p.sprof]
        p.spay = 0
        p.sdays = 0
        p.grad = Date()
        p.sprof = 0
        p.mark = 0.0

        # Потеря отсрочки от армии
        if p.army == 1:
            p.army = 3

        # Небольшая потеря настроения
        p.mood = max(0, p.mood - 5)

        return f"📕 Вы бросили учёбу ({old_prof})\n😔 Настроение: -5"

    def study_day(self) -> str:
        """Учёба в течение дня (вызывается автоматически)"""
        p = self.state.player

        # Проверка, учится ли игрок
        if not p.sprof or p.sdays < 0:
            return ""

        # ПРОВЕРКА СЕССИИ (ПЕРЕД учёбой, как в оригинале C++)
        if p.spay < 0:  # Университет
            # Конец сессии (25 января или 25 июня)
            if (self.state.D.day() == 25 and self.state.D.month() == 1) or \
               (self.state.D.day() == 25 and self.state.D.month() == 6):

                if p.mark < 3.0:
                    return self.expel_student("❌ Вы провалили сессию и отчислены!")
                elif p.mark < 4.5:
                    p.spay = -30
                    p.mood = min(150, p.mood + 5)
                    return "📖 Вы сдали сессию...\n💵 Стипендия: $30/мес"
                elif p.mark < 5.0:
                    p.spay = -40
                    p.mood = min(150, p.mood + 10)
                    return "📖 Вы сдали сессию хорошо!\n💵 Стипендия: $40/мес"
                else:
                    p.spay = -50
                    p.mood = min(150, p.mood + 15)
                    return "🎓 Вы сдали сессию отлично!\n💵 Стипендия: $50/мес"

            # Начало сессии (2 января или 1 июня) - проверка допуска
            if (self.state.D.day() == 2 and self.state.D.month() == 1) or \
               (self.state.D.day() == 1 and self.state.D.month() == 6):

                if p.mark < 2.5:
                    return self.expel_student("❌ Вы не сдали зачёты и отчислены!")

        # Проверка воскресенья
        if self.state.D.weekday() == 6:
            # Для платных курсов или в каникулы - выходной
            if p.spay > 0 or studper(self.state.D) == 2:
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

        # Учёт усталости
        effectiveness /= (1 + random.randint(0, p.tired >> 2) / 8.0)

        # Рост навыков
        skill_gain = effectiveness * random.randint(0, 3)
        p.skill[p.sprof] = min(255, p.skill[p.sprof] + int(skill_gain))

        # Обновление средней оценки
        new_mark = 4.75 * effectiveness
        p.mark = (p.mark * p.sdays + new_mark) / (p.sdays + 1)
        p.sdays += 1

        # Ограничения оценки
        if p.mark > 5.0:
            p.mark = 5.0
        elif p.mark < 2.0:
            p.mark = 2.0

        # Усталость
        p.tired += random.randint(0, study_time // 30)
        if study_time > 6 * 60:
            p.tired += (study_time // 30 - 12)

        # Настроение
        p.mood = max(0, p.mood - random.randint(0, p.tired >> 2) // 2)

        result = f"📚 Учёба: {study_time // 60}ч {study_time % 60}м\n"
        result += f"📊 Средний балл: {p.mark:.2f}\n"
        if skill_gain > 0:
            result += f"📈 Навык {PROF_NAMES[p.sprof]}: +{int(skill_gain)}\n"

        return warning + result

    def check_session(self) -> str:
        """Проверка сессии (вызывается в end_day)"""
        p = self.state.player

        # Только для университета
        if p.spay >= 0 or not p.sprof:
            return ""

        events = []

        # Конец сессии (25 января или 25 июня)
        if (self.state.D.day() == 25 and self.state.D.month() == 1) or \
           (self.state.D.day() == 25 and self.state.D.month() == 6):

            if p.mark < 3.0:
                # Отчисление
                events.append(self.expel_student("❌ Вы не сдали сессию и отчислены из университета!"))
            elif p.mark < 4.5:
                events.append("📖 Вы сдали сессию...\n💵 Стипендия: $30")
                p.spay = -30
                p.mood = min(150, p.mood + 5)
            elif p.mark < 5.0:
                events.append("📖 Вы сдали сессию хорошо и получили повышенную стипендию!\n💵 Стипендия: $40")
                p.spay = -40
                p.mood = min(150, p.mood + 10)
            else:
                events.append("🎓 Вы сдали сессию отлично и получили максимальную стипендию!\n💵 Стипендия: $50")
                p.spay = -50
                p.mood = min(150, p.mood + 15)

        # Начало сессии - проверка текущего среднего балла
        if (self.state.D.day() == 2 and self.state.D.month() == 1) or \
           (self.state.D.day() == 1 and self.state.D.month() == 6):

            if p.mark < 2.5:
                events.append(self.expel_student("❌ Вы не смогли сдать зачёты!\nВы отчислены из университета."))

        # Начало учёбы 1 сентября
        if p.sdays == -1 and self.state.D.day() == 1 and self.state.D.month() == 9:
            p.sdays = 1
            events.append("🎓 Начался учебный год! Добро пожаловать в университет!")

        # Выплата стипендии
        if p.spay < 0:
            p.money += abs(p.spay)

        return "\n".join(events)

    def expel_student(self, message: str = "") -> str:
        """Отчисление студента"""
        p = self.state.player

        # Потеря навыка
        if p.skill[p.sprof] > 10:
            p.skill[p.sprof] -= 10
        else:
            p.skill[p.sprof] = 0

        # Потеря настроения
        mood_loss = 10 + random.randint(0, 7)
        p.mood = max(0, p.mood - mood_loss)

        # Сброс параметров
        old_prof = PROF_NAMES[p.sprof]
        p.spay = 0
        p.sdays = 0
        p.grad = Date()
        p.sprof = 0
        p.mark = 0.0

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

        # Проверка на ошибку установки (зависит от навыка программирования)
        # Вероятность ошибки выше для сложных ОС
        if os_idx > 0:
            error_chance = 400 // (p.skill[1] + 1)
            if random.randint(0, error_chance) == 0 and random.randint(0, 9) == 0:
                self.state.Time -= install_time
                return "❌ ОЙ!!! Пришлось переустанавливать систему...\nВремя потрачено, но установка не удалась."

        # Успешная установка
        self.state.Time -= install_time
        p.os = os_idx

        # Если была установка для работы
        if p.osreq:
            p.wdate = self.state.D + 6

        return (f"✅ Установлена ОС: {OS_NAMES[os_idx]}!\n"
                f"⏱ Времени затрачено: {install_time}мин\n"
                f"💾 Занято места: {os_size // 1024}MB")

    def check_viruses(self) -> dict:
        """Проверить систему на вирусы"""
        p = self.state.player

        # Проверка наличия антивируса
        if not p.antiv or not isinstance(p.antiv, Date) or not p.antiv.Date:
            return {"error": "❌ У вас нет антивируса!"}

        # Расчёт времени проверки (зависит от объёма софта и мощности компьютера)
        check_time = p.soft // (1024 + p.comp * 2048)
        if check_time >= self.state.Time:
            return {"error": "❌ Недостаточно времени для проверки..."}

        # Проверка
        self.state.Time -= check_time

        # Расчёт количества вылеченных вирусов
        # Чем старее антивирус, тем меньше вылечит
        antivirus_age = self.state.D - p.antiv

        # Защита от отрицательного возраста (на случай некорректных данных)
        if antivirus_age < 0:
            antivirus_age = 0

        # Вычисление количества вылеченных вирусов
        # Для нового антивируса (age=0) вылечивает все вирусы
        if antivirus_age == 0:
            cured = p.virus
        else:
            age_factor = max(1, antivirus_age >> 3)  # Минимум 1
            cured = p.virus // (random.randint(0, age_factor) + 1)

        if cured > 0:
            p.virus -= cured

        # Предупреждение о старом антивирусе
        old_warning = antivirus_age > 16

        return {
            "success": True,
            "check_time": check_time,
            "cured": cured,
            "old_warning": old_warning,
            "antivirus_age": antivirus_age
        }

    def get_job_offers(self) -> dict:
        """Получить предложения работы из эхо JOB (с префиксом города)"""
        p = self.state.player

        # Проверка наличия новых сообщений в эхо JOB (индекс 6)
        job_echo = self.state.echoes[6]
        if job_echo.newm == 0:
            return {"error": f"❌ Читайте эхо {job_echo.name} для поиска работы!"}

        # Проверка специальных предложений для высоких навыков
        # Переезд в США (программирование >= 128)
        if p.skill[1] >= 128 and p.skill[1] >= p.skill[3] and random.randint(0, 4) == 0:
            return {
                "special": "usa",
                "message": ("🇺🇸 СПЕЦИАЛЬНОЕ ПРЕДЛОЖЕНИЕ!\n\n"
                           "Вы можете переехать на постоянную работу в США.\n"
                           "Начальная зарплата - $5000 в месяц.\n\n"
                           "⚠️ Это завершит игру!")
            }

        # Открыть свой магазин (торговля >= 128 и деньги > 1000)
        if p.skill[3] >= 128 and p.money > 1000 and random.randint(0, 4) == 0:
            return {
                "special": "shop",
                "message": ("🏪 СПЕЦИАЛЬНОЕ ПРЕДЛОЖЕНИЕ!\n\n"
                           "Вы можете открыть собственную торговую фирму.\n\n"
                           "⚠️ Это завершит игру!")
            }

        # Генерация обычных предложений работы
        num_offers = random.randint(1, 6)
        offers = []

        for _ in range(num_offers):
            prof = random.randint(1, 3)  # 1=Programming, 2=Hardware, 3=Trading
            work_time = 2 * 60 + random.randint(0, 12 if self.state.Stable else 20) * 30

            # Расчёт зарплаты
            skill_factor = max(0, p.skill[prof] - 64) / 64.0 * 5
            comp_factor = (p.comp - 3) * 5
            salary = int(work_time / 60.0 * (30 + skill_factor + comp_factor))

            offers.append({
                "profession": prof,
                "salary": salary,
                "work_time": work_time
            })

        return {
            "success": True,
            "offers": offers
        }

    def accept_job(self, offer: dict) -> str:
        """Принять предложение работы"""
        p = self.state.player

        # Проверка на собеседование
        interview_score = (p.income + random.randint(0, 80) +
                          p.skill[offer["profession"]] // 8 +
                          random.randint(0, p.skill[offer["profession"]] // 4) +
                          random.randint(0, p.comp * 10))

        if interview_score < offer["salary"]:
            return "❌ Вы не прошли собеседование!"

        # Выплата за отработанные дни на старой работе
        if p.wdays > 7:
            final_pay = int(p.income * (p.wdays % 30) / 30.0)
            p.money += final_pay
            payout_msg = f"\n💵 Выплата за отработанные дни: ${final_pay}"
        else:
            payout_msg = ""

        # Смена работы
        old_job = PROF_NAMES[p.wprof] if p.wprof else "нет"
        p.ftime += p.wtime
        p.wtime = offer["work_time"]
        p.ftime -= p.wtime
        p.wprof = offer["profession"]
        p.income = offer["salary"]
        p.wdays = 0
        p.osreq = 0
        p.wdate = Date()

        return (f"✅ Вы приняты на работу!\n\n"
                f"📋 Старая работа: {old_job}\n"
                f"📋 Новая работа: {PROF_NAMES[p.wprof]}\n"
                f"💵 Зарплата: ${p.income}/месяц\n"
                f"⏰ Рабочее время: {p.wtime // 60}ч {p.wtime % 60}м/день"
                f"{payout_msg}")

    def accept_special_offer(self, offer_type: str) -> dict:
        """Принять специальное предложение работы (завершает игру)"""
        p = self.state.player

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
                )
            }
        else:
            return {"error": "❌ Неизвестный тип предложения"}

    def quit_job(self) -> str:
        """Уволиться с работы"""
        p = self.state.player

        if p.wprof == 0:
            return "❌ Вы не работаете"

        # Потеря репутации
        rep_loss = random.randint(5, 15)
        p.reput = max(0, p.reput - rep_loss)

        # Потеря навыка
        skill_loss = 15
        p.skill[p.wprof] = max(0, p.skill[p.wprof] - skill_loss)

        # Потеря настроения
        mood_loss = 15 + random.randint(0, int(p.income / (p.wtime / 60.0) / 8))
        p.mood = max(0, p.mood - mood_loss)

        # Выплата за отработанные дни
        if p.wdays > 7:
            final_pay = int(p.income * (p.wdays % 30) / 30.0)
            p.money += final_pay
            payout_msg = f"\n💵 Выплата за отработанные дни: ${final_pay}"
        else:
            payout_msg = ""

        old_job = PROF_NAMES[p.wprof]

        # Сброс параметров работы
        p.ftime += p.wtime
        p.wtime = 0
        p.wdays = 0
        p.income = 0
        p.wprof = 0
        p.osreq = 0

        return (f"📕 Вы уволились с работы: {old_job}\n"
                f"😢 Настроение: -{mood_loss}\n"
                f"📉 Репутация: -{rep_loss}\n"
                f"📉 Навык {old_job}: -{skill_loss}"
                f"{payout_msg}")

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
        """Попытка взятки в военкомате"""
        p = self.state.player

        # Проверка денег
        if p.money < amount:
            return {"error": "❌ Недостаточно денег!"}

        # Списываем деньги
        p.money -= amount

        # Проверка успеха (в сотнях долларов)
        k = amount // 100
        success = random.randint(0, k)

        if success >= 20:
            # Полное освобождение
            p.army = 0
            return {
                "success": True,
                "freed": True,
                "message": "✅ Отстань, не приставай ко мне и нас нисколько!\n\n🎉 *Вы полностью освобождены от армии!*"
            }
        elif success > 5:
            # Временная отсрочка
            p.army = 2
            return {
                "success": True,
                "freed": False,
                "message": "⏳ Ладно, тебя оставим на следующий призыв.\n\n⚠️ Вы получили временную отсрочку."
            }
        else:
            # Провал - армия
            return {
                "success": False,
                "message": "❌ Попытка не удалась! Ты не смог договориться, и вот итог твой...\n\n🪖 *Тебя забрали в армию.*\n\n*ИГРА ОКОНЧЕНА*"
            }

    def military_office_friends(self) -> dict:
        """Попытка помощи друзей в военкомате"""
        p = self.state.player

        # Проверка успеха (зависит от количества друзей)
        if p.friends > 0 and random.randint(0, p.friends - 1) > 0:
            # Успех - временная отсрочка
            p.army = 2
            return {
                "success": True,
                "message": "✅ На сей раз ты не досидишься, но позже тебе позвонят снова потом...\n\n⚠️ Вы получили временную отсрочку."
            }
        else:
            # Провал - армия
            return {
                "success": False,
                "message": "❌ Нет, никто не смог тебя спасти...\n\n🪖 *Тебя забрали в армию.*\n\n*ИГРА ОКОНЧЕНА*"
            }

    def mailtime(self) -> list:
        """Обработка почты и эхоконференций (вызывается ежедневно)"""
        p = self.state.player
        events = []
        lost = 0

        # Массив вероятностей [+] для каждого Style (из оригинала C++)
        PROB_PLUS = [0, 1, 4, 8]  # Read-only, Пассивный, Активный, Flame

        # 1. Сброс времени и добавление софта на BBS
        for bbs in self.state.bbses:
            bbs.time = bbs.mxtime
            bbs.soft += random.randint(0, 150 * (bbs.modem + 1))

        # 2. Обработка эхоконференций
        for i, echo in enumerate(self.state.echoes):
            # Сброс [+] каждый месяц (если день совпадает с датой начала игры)
            if self.state.D.day() == self.state.SD.day() and echo.stat != 2 and echo.izverg and random.randint(0, 3) == 0:
                echo.plus = 0
                events.append(f"✅ Модератор {echo.name} простил вам старые [+]")

            # Снижение счетчика read на 25
            echo.read = max(0, echo.read - 25)

            if echo.stat > 0:  # Активное эхо
                if not self.state.Down:
                    # Модерируемые эхо (stat == 2)
                    if echo.stat == 2:
                        if not echo.read:
                            # Траффик падает если не читали
                            echo.traf *= (5.0 - self.state.Style + random.randint(0, 4)) / 10

                        if echo.traf <= 2:
                            # Эхо закрылось!
                            events.append(f"❌ Модерируемая эхо {echo.name} закрылась! Траффик упал до 0.")
                            # Удаление эхо
                            self.state.echoes.pop(i)
                            p.mood -= 10
                            p.reput -= 4 + self.state.Style
                            break
                    else:
                        # Обычные эхо
                        if i > 0:  # Не NETMAIL
                            echo.traf += random.randint(-3, 5)
                            if echo.traf <= 2:
                                echo.traf = random.randint(5, 9)

                        # Модераторская проверка
                        if (echo.mark < 2 or p.points > 0) and random.randint(0, echo.new1) + 1 > echo.newm:
                            # Проверка получения [+]
                            chance = PROB_PLUS[self.state.Style] * echo.izverg * (1 + random.randint(0, p.points) / 32.0)
                            if random.randint(0, 99) < chance:
                                echo.plus += 1
                                p.reput -= 2
                                p.mood -= (2 << echo.plus)

                                if echo.plus == 1:
                                    events.append(f"⚠️ [+] от модератора {echo.name}!")
                                elif echo.plus == 2:
                                    events.append(f"⚠️ [++] от модератора {echo.name}! Будьте осторожнее!")
                                elif echo.plus >= 3:
                                    # Отключение от эхо на 92 дня
                                    echo.stat = 0
                                    echo.dl = self.state.D + 92
                                    p.reput -= 5
                                    events.append(f"🔴 [!!!] Вы отключены от {echo.name} до {echo.dl.day()}.{echo.dl.month()}.{echo.dl.year()}!")

                    # Добавление сообщений в NETMAIL от других эхо
                    if i > 0 and random.randint(0, echo.new1) + 1 > echo.newm and random.randint(0, self.state.Style) > 0:
                        self.state.echoes[0].msg += 1
                        self.state.echoes[0].newm += 1
                        self.state.echoes[0].new1 += 1

                    # Ограничение траффика
                    if i > 0 and echo.traf >= 1000:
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
                            lost += echo.newm - lim
                        echo.newm = lim

                    echo.new1 = echo.newm
            else:
                # Неактивное эхо
                if echo.dl == self.state.D:
                    echo.plus = 0

                # Поинты запрашивают подключение
                if random.randint(0, p.points) > random.randint(0, 15) and echo.plus < 3 and not self.state.Down and i > 1:
                    events.append(f"📡 Ваши поинты запрашивают подключение к {echo.name}")
                    # В оригинале тут можно автоматически подключиться, но это требует UI

        if self.state.Down:
            return events

        # 3. Потерянные сообщения
        if lost > 0:
            mood_loss = (random.randint(0, lost) >> 1) % 30
            p.mood -= mood_loss
            events.append(f"😢 Вы не успели прочесть все письма, и это портит ваше настроение (-{mood_loss})")

        # 4. Автоматическое чтение эхо для Point+
        if p.status > 0 and not self.state.Down:
            # Автоматическое чтение эхо
            # В оригинале тут вызов echread(0), но это требует UI
            pass

        # 5. Настроение от поинтов
        if p.points > 0:
            mood_gain = random.randint(0, p.points >> 3)
            if mood_gain > 0:
                p.mood = min(150, p.mood + mood_gain)

        # 6. Софт для сисопов
        if p.sysop:
            soft_kb = random.randint(0, 150 * (p.modem + 1))
            p.soft += soft_kb
            if random.randint(0, soft_kb) < (soft_kb >> 3):
                p.virus += 1

            time_spent = int(soft_kb * 0.1 + random.randint(0, 19))
            self.state.Time -= time_spent

            if self.state.Time < 0:
                mood_loss = (random.randint(0, -self.state.Time) >> 1) % 30
                p.mood -= mood_loss
                events.append(f"😢 Вы не успели следить за своим BBS, и это портит настроение (-{mood_loss})")
                self.state.Time = 1

        return events

    def check_economic_crisis(self) -> list:
        """Проверка экономических кризисов (только для нестабильной страны)"""
        p = self.state.player
        events = []

        # Кризисы только в нестабильной стране
        if self.state.Stable:
            return events

        # 1. Финансовый кризис (шанс 1 из 60)
        if random.randint(0, 59) == 0 and p.money > 300:
            loss = random.randint(50, p.money // 2)
            p.money -= loss
            mood_loss = int(loss / p.money * 32.0) if p.money > 0 else 10
            p.mood -= mood_loss
            events.append(f"💥 *Финансовый кризис!*\n\n"
                        f"Из-за финансового кризиса вы потеряли ${loss}\n"
                        f"😢 Настроение: -{mood_loss}")

        # 2. Экономический кризис - потеря работы (шанс 1 из 50)
        if p.wprof and random.randint(0, 49) == 0:
            old_job = PROF_NAMES[p.wprof]
            p.wprof = 0
            p.wdays = 0
            p.income = 0
            p.wtime = 0
            p.mood -= 10
            events.append(f"💥 *Экономический кризис!*\n\n"
                        f"Из-за экономического кризиса ваша фирма закрылась,\n"
                        f"и вы потеряли работу ({old_job})!\n"
                        f"😢 Настроение: -10")

        # 3. Экономический кризис - снижение зарплаты (шанс 1 из 40)
        elif p.wprof and random.randint(0, 39) == 0:
            percent = random.randint(1, 50)
            old_income = p.income
            p.income = int(p.income * (1 - percent / 100.0))
            mood_loss = percent // 4
            p.mood -= mood_loss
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
            # Случайное событие
            if random.randint(0, 1) == 0:
                # Премия
                bonus = random.randint(5, p.income // 20 + 5)
                p.income += bonus
                return (f"💼 *Работа*\n\n"
                       f"✅ Из-за вашей квалификации вас наградили повышением -\n"
                       f"вам подняли зарплату на ${bonus}!\n"
                       f"💰 Новая зарплата: ${p.income}/мес")
            else:
                # Штраф
                penalty = random.randint(5, p.income // 20 + 5)
                p.income -= penalty
                return (f"💼 *Работа*\n\n"
                       f"⚠️ Остальные стали скавываться на вашей работе.\n"
                       f"Вам зарплату уменьшили на ${penalty}!\n"
                       f"💰 Новая зарплата: ${p.income}/мес")

        return ""

    def buy_software(self, soft_type: int) -> dict:
        """
        Покупка софта
        soft_type: 0=Антивирус, 1=Софт для работы, 2=Игрушки
        """
        p = self.state.player

        # Проверка времени (минимум 2 часа 5 минут)
        if self.state.Time < 2 * 60 + 5:
            return {"error": "❌ Недостаточно времени! (нужно минимум 2ч 5м)"}

        # Списываем базовое время
        self.state.Time -= 2 * 60

        # Генерация предложений
        if soft_type == 0:
            # Антивирус - фиксированная цена
            offers = [{"price": 10, "volume": 0, "name": "Антивирус"}]
        else:
            # Софт для работы или игрушки - случайное количество предложений
            num_offers = random.randint(1, 5)
            offers = []
            for i in range(num_offers):
                volume = random.randint(5, 200 // (soft_type + 1))

                # Расчет цены в зависимости от стабильности
                if self.state.Stable:
                    # Стабильная экономика - цена зависит от объема
                    price = int(volume * (5 - soft_type * 2 + random.randint(0, 2)) / (soft_type + 1) / 2.0 + random.randint(0, 4) + 1)
                else:
                    # Нестабильная экономика - случайная цена
                    price = random.randint(10, 19)

                soft_name = "Софт для работы" if soft_type == 1 else "Игрушки"
                offers.append({"price": price, "volume": volume, "name": soft_name})

        return {"offers": offers, "type": soft_type}

    def purchase_software(self, soft_type: int, offer_idx: int, price: int, volume: int) -> str:
        """Покупка конкретного софта"""
        p = self.state.player

        # Проверка денег
        if p.money < price:
            return "❌ Недостаточно денег!"

        # Проверка места на диске
        volume_kb = volume * 1024
        from models import OS_INFO
        os_size = OS_INFO[p.os]["size"] if p.os < len(OS_INFO) else 0
        if p.soft + os_size + volume_kb > p.hdspace:
            return "❌ Недостаточно места на диске!"

        # Списываем деньги
        p.money -= price

        # Добавляем софт
        if soft_type == 0:
            # Антивирус - обновляем дату
            p.antiv = self.state.D
            return f"✅ *Антивирус куплен!*\n\n💰 Потрачено: ${price}\n🛡 Антивирус обновлен до текущей даты"
        elif soft_type == 1:
            # Софт для работы - увеличиваем навык
            prof = p.wprof if p.wprof else 1
            skill_gain = (volume >> 4) * random.randint(0, 2)
            p.skill[prof] += skill_gain
            p.soft += volume_kb

            # Тратим время
            time_spent = random.randint(3, 5)
            self.state.Time -= time_spent

            result = f"✅ *Софт для работы куплен!*\n\n"
            result += f"💰 Потрачено: ${price}\n"
            result += f"💾 Установлено: {volume}MB\n"
            result += f"⏱ Времени затрачено: {time_spent}мин"
            if skill_gain > 0:
                result += f"\n📈 Навык {PROF_NAMES[prof]}: +{skill_gain}"
            return result
        else:
            # Игрушки - увеличиваем настроение
            mood_gain = (volume >> 5) * (random.randint(0, 2) + 4)
            p.mood += mood_gain
            p.soft += volume_kb

            # Тратим время
            time_spent = random.randint(3, 5)
            self.state.Time -= time_spent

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

    def check_moderator_plus(self, echo) -> dict:
        """
        Проверка получения [+] от модератора
        prob[] = {0, 1, 4, 8} для Style 0-3
        """
        p = self.state.player

        # Вероятность получения [+]
        prob = [0, 1, 4, 8]
        chance = prob[self.state.Style] * echo.izverg * (1 + random.randint(0, p.points) / 32.0)

        if random.randint(0, 99) < chance:
            echo.plus += 1
            p.reput -= 2
            mood_loss = 2 << echo.plus  # 4, 8, 16, ...

            result = {
                "got_plus": True,
                "plus_count": echo.plus,
                "mood_loss": mood_loss
            }

            # При 3-х [+] - бан на 92 дня
            if echo.plus >= 3:
                echo.stat = 0  # Отключаемся
                echo.dl = self.state.D + 92  # Дата разбана
                result["banned"] = True
                p.reput -= 5
            else:
                result["banned"] = False

            p.mood -= mood_loss

            return result

        return {"got_plus": False}

    def check_life_events(self) -> list:
        """Случайные события в жизни (займы, долги, кража, находки)"""
        p = self.state.player
        events = []

        # 1. Займы у друзей (если day < 20 и есть деньги)
        if self.state.D.day() < 20 and random.randint(0, 9) < random.randint(0, p.friends) and p.money > 100:
            # Занять деньги у друга
            if p.friends > 0:
                loan = random.randint(10, 200)
                p.money += loan
                p.debt += loan
                events.append(f"👥 *Друзья*\n\nВаш друг одолжил вам ${loan}")

        # 2. Возврат долга другу (если есть деньги и долг)
        if p.debt > 0 and p.money > p.debt * 3:
            amount_to_return = random.randint(1, p.debt)
            if random.randint(0, p.reput // 8) > p.friends:
                # Вернули весь долг
                amount_to_return = p.debt

            p.money -= amount_to_return
            old_debt = p.debt
            p.debt -= amount_to_return

            if p.debt > old_debt - amount_to_return + 30:
                # Потеряли друга из-за невозврата
                if p.friends > 0:
                    p.friends -= 1
                    p.reput -= 10
                    events.append(f"💔 *Долг*\n\nВы вернули только ${amount_to_return} из ${old_debt}\n"
                                f"и потеряли друга!")
            else:
                events.append(f"💰 *Долг*\n\nВы вернули другу ${amount_to_return}")

        # 3. Кража денег (шанс выше в нестабильной стране)
        theft_chance = 100 if self.state.Stable else 60
        if p.money > 50 and random.randint(1, theft_chance) == 1:
            stolen = random.randint(10, min(int(p.money * 0.3), 500))
            p.money -= stolen
            mood_loss = min(20, stolen // 10)
            p.mood -= mood_loss
            events.append(f"🚨 *Кража!*\n\nУ вас украли ${stolen}!\n"
                        f"Настроение: -{mood_loss}%")

        # 4. Случайные находки (позитивные события)
        if random.randint(1, 80) == 1:
            find_type = random.randint(1, 3)

            if find_type == 1:
                # Нашли деньги
                found_money = random.randint(10, 150)
                p.money += found_money
                p.mood += 5
                events.append(f"💰 *Находка!*\n\nВы нашли ${found_money} на улице!\n"
                            f"Настроение: +5%")

            elif find_type == 2:
                # Нашли софт
                found_soft = random.randint(50, 500)
                p.soft += found_soft
                p.mood += 3
                events.append(f"💾 *Находка!*\n\nВы нашли {found_soft}K софта на старом диске!\n"
                            f"Настроение: +3%")

            else:
                # Нашли антивирус (если еще нет свежего)
                # Проверка наличия антивируса (может быть 0 или объект Date)
                if p.antiv and isinstance(p.antiv, Date) and p.antiv.Date:
                    days_since_antiv = self.state.D - p.antiv
                else:
                    days_since_antiv = 999  # Нет антивируса
                if days_since_antiv > 30:
                    p.antiv = self.state.D
                    p.mood += 5
                    events.append(f"💉 *Находка!*\n\nВы получили новый антивирус бесплатно!\n"
                                f"Настроение: +5%")
                else:
                    # Если антивирус свежий, дать деньги вместо этого
                    found_money = random.randint(20, 100)
                    p.money += found_money
                    p.mood += 3
                    events.append(f"💰 *Находка!*\n\nВы нашли ${found_money}!\n"
                                f"Настроение: +3%")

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

    def check_status_upgrade(self) -> Optional[str]:
        """Проверка и выполнение повышения статуса"""
        p = self.state.player
        total_reput = p.reput_()

        # User -> Point (32+ репутации)
        if p.status == 0 and total_reput >= 32:
            p.status = 1
            return "⬆️ *Поздравляем!* Вы повышены до статуса *Point*!"

        # Point -> Node (128+ репутации)
        if p.status == 1 and total_reput >= 128:
            p.status = 2
            return "⬆️ *Поздравляем!* Вы повышены до статуса *Node*!"

        # Node -> NC (1000+ репутации)
        if p.status == 2 and total_reput >= 1000:
            p.status = 3
            return "⬆️ *Поздравляем!* Вы повышены до статуса *Network Coordinator*!"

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
        """Проверка событий с поинтами (случайное подключение новых)"""
        p = self.state.player

        # Система поинтов доступна только для Point и выше
        if p.status < 1:
            return {"available": False}

        result = {
            "available": True,
            "connected": 0,
            "reputation_gain": 0,
            "traffic_increase": 0
        }

        # Если есть лимит поинтов и текущее количество меньше лимита
        if self.state.maxpnt > 0 and p.points < self.state.maxpnt:
            # Шанс 1/3 что подключатся новые поинты
            if random.randint(0, 2) == 0:
                old_points = p.points
                # Подключается 0-3 новых поинта
                new_points = random.randint(0, 3)
                p.points += new_points

                # Не превышаем лимит
                if p.points >= self.state.maxpnt:
                    p.points = self.state.maxpnt
                    self.state.maxpnt = 0  # Лимит достигнут, обнуляем

                connected = p.points - old_points

                if connected > 0:
                    # Репутация: 4-5 за каждый новый поинт
                    rep_gain = connected * (4 + random.randint(0, 1))
                    p.reput += rep_gain

                    # Увеличение траффика в LOCAL.PVT (echoes[1])
                    if old_points > 0:
                        # Траффик увеличивается пропорционально
                        multiplier = p.points / old_points
                        self.state.echoes[1].traf = int(self.state.echoes[1].traf * multiplier)
                        traffic_inc = int((multiplier - 1) * 100)
                    else:
                        # Первые поинты добавляют случайный траффик
                        traffic_add = random.randint(0, 4) * p.points
                        self.state.echoes[1].traf += traffic_add
                        traffic_inc = traffic_add

                    result["connected"] = connected
                    result["reputation_gain"] = rep_gain
                    result["traffic_increase"] = traffic_inc

        return result

    def get_points_info(self) -> dict:
        """Получить информацию о системе поинтов"""
        p = self.state.player

        if p.status < 1:
            return {"error": "❌ Система поинтов доступна только для статуса Point и выше!"}

        return {
            "current_points": p.points,
            "max_points": self.state.maxpnt if self.state.maxpnt > 0 else "не установлен",
            "can_set_max": True,
            "can_disconnect": p.points > 0
        }

    def set_max_points(self, max_points: int) -> str:
        """Установить максимальное количество поинтов для подключения"""
        p = self.state.player

        if p.status < 1:
            return "❌ Система поинтов доступна только для статуса Point и выше!"

        if max_points < 0 or max_points > 64:
            return "❌ Лимит должен быть от 0 до 64 поинтов"

        if max_points <= p.points:
            return f"❌ Лимит ({max_points}) должен быть больше текущего количества поинтов ({p.points})"

        self.state.maxpnt = max_points

        return (f"✅ Установлен лимит подключения: {max_points} поинтов\n\n"
                f"📊 Текущее количество: {p.points}\n"
                f"📈 Ожидается подключение: {max_points - p.points} поинтов\n\n"
                f"💡 Новые поинты будут подключаться случайным образом (шанс ~33% в день)")

    def disconnect_points(self, count: int) -> str:
        """Отключить указанное количество поинтов"""
        p = self.state.player

        if p.status < 1:
            return "❌ Система поинтов доступна только для статуса Point и выше!"

        if count <= 0:
            return "❌ Количество должно быть больше 0"

        if count > p.points:
            return f"❌ У вас всего {p.points} поинтов, нельзя отключить {count}"

        old_points = p.points
        p.points -= count

        # Потеря репутации: 4-5 за каждый отключенный поинт
        rep_loss = count * (4 + random.randint(0, 1))
        p.reput = max(0, p.reput - rep_loss)

        # Уменьшение траффика в LOCAL.PVT
        if p.points > 0:
            multiplier = p.points / old_points
            self.state.echoes[1].traf = int(self.state.echoes[1].traf * multiplier)
        else:
            # Все поинты отключены
            self.state.echoes[1].traf = max(1, self.state.echoes[1].traf // 2)

        # Сбрасываем лимит
        self.state.maxpnt = 0

        return (f"📉 Отключено поинтов: {count}\n"
                f"📊 Осталось: {p.points}\n"
                f"😢 Потеря репутации: -{rep_loss}\n"
                f"📧 Траффик в LOCAL.PVT уменьшен")
