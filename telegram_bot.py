"""
Telegram Bot Interface for FIDO game
"""
import os
import pickle
import time
from typing import Dict, Optional

from dotenv import load_dotenv
from loguru import logger
from telebot import TeleBot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton, ReplyKeyboardMarkup, KeyboardButton

from game_logic import GameLogic
from models import GameState, CITIES

# Загружаем переменные из .env файла
load_dotenv()


def escape_markdown(text: str) -> str:
    """Экранирует специальные символы Markdown для безопасного вывода"""
    # Экранируем символы, которые имеют специальное значение в Telegram Markdown
    # Точка (.) не экранируется, так как она не является спецсимволом Markdown
    special_chars = ['*', '_', '[', ']', '(', ')', '~', '`', '>', '#', '+', '-', '=', '|', '{', '}', '!']
    for char in special_chars:
        text = text.replace(char, f'\\{char}')
    return text


class FidoBot:
    """Telegram bot for FIDO game"""

    def __init__(self, token: str, save_dir: str = "saves"):
        logger.info("Initializing FIDO Bot...")
        try:
            self.bot = TeleBot(token)
            self.save_dir = save_dir
            self.games: Dict[int, tuple[GameState, GameLogic]] = {}

            os.makedirs(save_dir, exist_ok=True)
            logger.info(f"Save directory created/verified: {save_dir}")

            # Register handlers
            self._register_handlers()
            logger.success("Bot initialized successfully")
        except Exception as e:
            logger.exception(f"Failed to initialize bot: {e}")
            raise

    def _get_main_keyboard(self):
        """Создать главную клавиатуру с командами"""
        keyboard = ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
        keyboard.add(
            KeyboardButton("📊 Статус"),
            KeyboardButton("📧 Почта"),
            KeyboardButton("📞 BBS"),
            KeyboardButton("💼 Работа")
        )
        keyboard.add(
            KeyboardButton("😴 Спать"),
            KeyboardButton("🎮 Развлечься")
        )
        keyboard.add(
            KeyboardButton("📚 Учёба"),
            KeyboardButton("🔧 Улучшения")
        )
        keyboard.add(
            KeyboardButton("💾 Софт"),
            KeyboardButton("👥 Друзья")
        )
        keyboard.add(
            KeyboardButton("📡 Поинты"),
            KeyboardButton("🎓 Экзамен")
        )
        keyboard.add(
            KeyboardButton("⚙️ Настройки"),
            KeyboardButton("🌙 Закончить день")
        )
        keyboard.add(
            KeyboardButton("💾 Сохранить")
        )
        return keyboard

    def _get_start_keyboard(self):
        """Клавиатура для начального экрана"""
        keyboard = ReplyKeyboardMarkup(resize_keyboard=True)
        keyboard.add(KeyboardButton("🆕 Новая игра"))
        keyboard.add(KeyboardButton("📂 Загрузить игру"))
        keyboard.add(KeyboardButton("❓ Помощь"))
        return keyboard

    def _register_handlers(self):
        """Register all command and callback handlers"""

        @self.bot.message_handler(commands=['start'])
        def start_command(message):
            user_id = message.from_user.id
            try:
                logger.info(f"User {user_id} executed /start")
                welcome_text = (
                    "🎮 *Добро пожаловать в FIDO Life Simulator!*\n\n"
                    "Окунитесь в эпоху FidoNet 1990-х!\n"
                    "Пройдите путь от простого User до Network Coordinator (NC).\n\n"
                    "🆕 Начните новую игру\n"
                    "📂 Загрузите сохранённую игру\n"
                    "❓ Получите помощь\n\n"
                    "Используйте кнопки ниже для управления игрой!"
                )
                self.bot.send_message(message.chat.id, welcome_text,
                                      parse_mode='Markdown',
                                      reply_markup=self._get_start_keyboard())
                logger.debug(f"User {user_id} /start completed successfully")
            except Exception as e:
                logger.exception(f"Error in /start handler for user {user_id}: {e}")
                self.bot.send_message(message.chat.id, "❌ Произошла ошибка. Попробуйте позже.")

        @self.bot.message_handler(commands=['help'])
        def help_command(message):
            start_command(message)

        # Обработчики текстовых сообщений (кнопки)
        @self.bot.message_handler(func=lambda m: m.text in ["🆕 Новая игра"])
        def new_game_button(message):
            new_game_command(message)

        @self.bot.message_handler(func=lambda m: m.text in ["📂 Загрузить игру"])
        def load_button(message):
            load_command(message)

        @self.bot.message_handler(func=lambda m: m.text in ["❓ Помощь"])
        def help_button(message):
            help_text = (
                "🎮 *FIDO Life Simulator - Помощь*\n\n"
                "*Основные действия:*\n"
                "📊 Статус - Посмотреть информацию о персонаже\n"
                "📧 Почта - Читать эхоконференции\n"
                "📞 BBS - Звонить на BBS, качать/загружать файлы\n"
                "💼 Работа - Работать и зарабатывать деньги\n"
                "😴 Спать - Восстановить силы (4/6/8 часов)\n"
                "🎮 Развлечься - Поднять настроение\n"
                "🔧 Улучшения - Купить новое железо\n"
                "👥 Друзья - Взаимодействие с друзьями\n"
                "🌙 Закончить день - Завершить текущий день\n"
                "💾 Сохранить - Сохранить игру\n"
                "🎓 Экзамен - Сдать экзамен на следующий статус\n\n"
                "*Команды:*\n"
                "/vacation <сумма> - Взятка «проспаться» (даун станции)\n"
                "/autopilot - Настройки автопилота (займы/ОС/антивирус)\n\n"
                "*Цель игры:*\n"
                "Повысить репутацию и статус от User до NC!\n\n"
                "*Советы:*\n"
                "• Качайте файлы с BBS для пополнения коллекции\n"
                "• Загружайте файлы для роста репутации\n"
                "• Следите за соотношением загрузка/скачивание\n"
                "• Остерегайтесь вирусов - могут забанить на BBS!\n"
                "• Регулярно спите и развлекайтесь\n"
            )
            self.bot.send_message(message.chat.id, help_text, parse_mode='Markdown')

        @self.bot.message_handler(func=lambda m: m.text in ["📊 Статус"])
        def status_button(message):
            status_command(message)

        @self.bot.message_handler(func=lambda m: m.text in ["📧 Почта"])
        def mail_button(message):
            mail_command(message)

        @self.bot.message_handler(func=lambda m: m.text in ["📞 BBS"])
        def bbs_button(message):
            bbs_command(message)

        @self.bot.message_handler(func=lambda m: m.text in ["💼 Работа"])
        def work_button(message):
            work_main_command(message)

        @self.bot.message_handler(func=lambda m: m.text in ["😴 Спать"])
        def sleep_button(message):
            sleep_command(message)

        @self.bot.message_handler(func=lambda m: m.text in ["🎮 Развлечься"])
        def entertainment_button(message):
            entertainment_command(message)

        @self.bot.message_handler(func=lambda m: m.text in ["📚 Учёба"])
        def study_button(message):
            study_command(message)

        @self.bot.message_handler(func=lambda m: m.text in ["🔧 Улучшения"])
        def upgrade_button(message):
            upgrade_command(message)

        @self.bot.message_handler(func=lambda m: m.text in ["💾 Софт"])
        def soft_button(message):
            soft_command(message)

        @self.bot.message_handler(func=lambda m: m.text in ["👥 Друзья"])
        def friends_button(message):
            friends_command(message)

        @self.bot.message_handler(func=lambda m: m.text in ["🌙 Закончить день"])
        def endday_button(message):
            endday_command(message)

        @self.bot.message_handler(func=lambda m: m.text in ["💾 Сохранить"])
        def save_button(message):
            save_command(message)

        @self.bot.message_handler(func=lambda m: m.text in ["📡 Поинты"])
        def points_button(message):
            user_id = message.from_user.id
            state, logic = self._get_game(user_id)
            if not state:
                self.bot.send_message(message.chat.id, "❌ Нет активной игры. Используй /new")
                return

            info = logic.get_points_info()

            if "error" in info:
                self.bot.send_message(message.chat.id, info["error"])
                return

            # Показать информацию о поинтах и кнопки управления
            markup = InlineKeyboardMarkup()
            markup.row(
                InlineKeyboardButton("➕ Установить лимит", callback_data="points_setmax")
            )
            if info["can_disconnect"]:
                markup.row(
                    InlineKeyboardButton("➖ Отключить поинты", callback_data="points_disconnect")
                )

            max_text = info["max_points"] if isinstance(info["max_points"], str) else f"{info['max_points']} поинтов"

            text = (
                f"📡 *Система управления поинтами*\n\n"
                f"📊 Текущее количество: *{info['current_points']}* поинтов\n"
                f"📈 Лимит подключения: {max_text}\n\n"
                f"💡 *Как это работает:*\n"
                f"• Установите лимит поинтов для подключения\n"
                f"• Новые поинты подключаются автоматически (шанс ~33% в день)\n"
                f"• За каждый поинт вы получаете 4-5 репутации\n"
                f"• Поинты увеличивают траффик в LOCAL.PVT\n"
                f"• Вы можете отключить поинты при необходимости"
            )

            self.bot.send_message(message.chat.id, text, reply_markup=markup, parse_mode='Markdown')

        # === Экзамен на повышение статуса (C++ меню 'U' case 4) ===
        @self.bot.message_handler(commands=['exam'])
        def exam_command(message):
            user_id = message.from_user.id
            state, logic = self._get_game(user_id)
            if not state:
                self.bot.send_message(message.chat.id, "❌ Нет активной игры. Используй /new")
                return
            result = logic.check_status_upgrade()
            self.bot.send_message(message.chat.id,
                                  result or "❌ Сейчас повышение статуса недоступно")

        def _is_exam_answer(m):
            """Число-ответ на экзамен: только когда экзамен реально начат."""
            if not m.text or not m.from_user:
                return False
            tokens = m.text.split()
            if not tokens or not all(t.lstrip('-').isdigit() for t in tokens):
                return False
            try:
                state, _ = self._get_game(m.from_user.id)
            except Exception:
                return False
            return bool(state and state.pending_exam)

        @self.bot.message_handler(func=_is_exam_answer)
        def exam_answer(message):
            user_id = message.from_user.id
            state, logic = self._get_game(user_id)
            answers = message.text.split()
            result = logic.check_status_upgrade(answers)
            self.bot.send_message(message.chat.id, result or "❌ Что-то пошло не так")

        @self.bot.message_handler(func=lambda m: m.text in ["🎓 Экзамен"])
        def exam_button(message):
            exam_command(message)

        # === Рисковое предложение из NETMAIL (C++ proposal(), FIDO.CPP:1250) ===
        def _is_proposal_answer(m):
            """«да/нет» на предложение — только когда оно реально активно."""
            if not m.text or not m.from_user:
                return False
            if m.text.strip().lower() not in ("да", "нет", "yes", "no"):
                return False
            try:
                state, _ = self._get_game(m.from_user.id)
            except Exception:
                return False
            return bool(state and state.pending_proposal)

        @self.bot.message_handler(func=_is_proposal_answer)
        def proposal_answer(message):
            user_id = message.from_user.id
            state, logic = self._get_game(user_id)
            accept = message.text.strip().lower() in ("да", "yes")
            result = logic.answer_proposal(accept)
            self.bot.send_message(message.chat.id, result)

        @self.bot.message_handler(commands=['new'])
        def new_game_command(message):
            user_id = message.from_user.id
            try:
                logger.info(f"User {user_id} executed /new")
                markup = InlineKeyboardMarkup()

                # Динамически создаём кнопки для всех городов (по 2 в ряд)
                for i in range(0, len(CITIES), 2):
                    if i + 1 < len(CITIES):
                        # Два города в ряд
                        markup.row(
                            InlineKeyboardButton(f"🏙 {CITIES[i]['name']}", callback_data=f"city_{i}"),
                            InlineKeyboardButton(f"🏙 {CITIES[i + 1]['name']}", callback_data=f"city_{i + 1}")
                        )
                    else:
                        # Последний город в отдельной строке
                        markup.row(
                            InlineKeyboardButton(f"🏙 {CITIES[i]['name']}", callback_data=f"city_{i}")
                        )

                self.bot.send_message(message.chat.id,
                                      f"Выберите ваш город ({len(CITIES)} доступно):",
                                      reply_markup=markup)
                logger.debug(f"User {user_id} /new completed successfully")
            except Exception as e:
                logger.exception(f"Error in /new handler for user {user_id}: {e}")
                self.bot.send_message(message.chat.id, "❌ Произошла ошибка. Попробуйте позже.")

        @self.bot.callback_query_handler(func=lambda call: call.data.startswith('city_'))
        def city_selection(call):
            city_idx = int(call.data.split('_')[1])
            user_id = call.from_user.id

            # Запрос имени игрока
            msg = self.bot.send_message(
                call.message.chat.id,
                f"🏙 Город: {CITIES[city_idx]['name']}\n\n"
                "Введите ваше имя:"
            )
            self.bot.register_next_step_handler(msg, lambda m: create_game(m, city_idx))
            self.bot.answer_callback_query(call.id)

        def create_game(message, city_idx):
            user_id = message.from_user.id
            player_name = message.text[:30]  # Limit name length

            # Запрос стабильности страны
            markup = InlineKeyboardMarkup()
            markup.row(
                InlineKeyboardButton("🏛 Стабильная", callback_data=f"stable_1_{city_idx}_{player_name}"),
                InlineKeyboardButton("⚠️ Нестабильная", callback_data=f"stable_0_{city_idx}_{player_name}")
            )
            self.bot.send_message(
                message.chat.id,
                "Выберите экономическую ситуацию в стране:\n\n"
                "🏛 *Стабильная*: Только лицензионный софт, 8-часовой рабочий день, стабильные цены\n"
                "⚠️ *Нестабильная*: Доступен пиратский софт, гибкий график, экономические кризисы",
                reply_markup=markup,
                parse_mode='Markdown'
            )

        @self.bot.callback_query_handler(func=lambda call: call.data.startswith('stable_'))
        def stability_selection(call):
            user_id = call.from_user.id
            try:
                logger.info(f"User {user_id} creating new game")
                parts = call.data.split('_')
                stable = int(parts[1]) == 1
                city_idx = int(parts[2])
                player_name = '_'.join(parts[3:])

                # Create new game
                state = GameState()
                logic = GameLogic(state)
                logic.new_game(player_name, city_idx, stable)

                self.games[user_id] = (state, logic)

                self.bot.edit_message_text(
                    f"🎉 Игра создана!\n\n"
                    f"👤 Игрок: {player_name}\n"
                    f"🏙 Город: {CITIES[city_idx]['name']}\n"
                    f"🏛 Экономика: {'Стабильная' if stable else 'Нестабильная'}\n\n"
                    f"Используйте кнопки для управления игрой!",
                    call.message.chat.id,
                    call.message.message_id
                )
                self.bot.answer_callback_query(call.id)

                # Отправляем главную клавиатуру
                self.bot.send_message(
                    call.message.chat.id,
                    "🎮 *Добро пожаловать в игру!*\n\n"
                    f"У вас есть {state.Time // 60} часов в день.\n"
                    "Выбирайте действия с помощью кнопок ниже:",
                    parse_mode='Markdown',
                    reply_markup=self._get_main_keyboard()
                )

                # Auto-save new game
                self._save_game(user_id, state)
                logger.info(f"User {user_id} new game auto-saved")
                logger.success(f"User {user_id} created new game: {player_name}")
            except Exception as e:
                logger.exception(f"Error creating game for user {user_id}: {e}")
                self.bot.answer_callback_query(call.id, "❌ Ошибка создания игры")
                self.bot.send_message(call.message.chat.id, "❌ Произошла ошибка при создании игры.")

        @self.bot.message_handler(commands=['status'])
        def status_command(message):
            user_id = message.from_user.id
            try:
                logger.info(f"User {user_id} executed /status")
                state, logic = self._get_game(user_id)
                if not state:
                    self.bot.send_message(message.chat.id, "❌ Нет активной игры. Начните новую игру!",
                                          reply_markup=self._get_start_keyboard())
                    return

                status_text = logic.get_status_info()
                work_text = logic.get_work_info()

                self.bot.send_message(
                    message.chat.id,
                    f"```\n{status_text}\n\n{work_text}\n```",
                    parse_mode='Markdown'
                )
                logger.debug(f"User {user_id} /status completed successfully")
            except Exception as e:
                logger.exception(f"Error in /status handler for user {user_id}: {e}")
                self.bot.send_message(message.chat.id, "❌ Произошла ошибка. Попробуйте позже.")

        @self.bot.message_handler(commands=['mail'])
        def mail_command(message):
            user_id = message.from_user.id
            state, logic = self._get_game(user_id)
            if not state:
                self.bot.send_message(message.chat.id, "❌ Нет активной игры. Начните новую игру!",
                                      reply_markup=self._get_start_keyboard())
                return

            echo_list = logic.get_echo_list()
            markup = InlineKeyboardMarkup(row_width=1)

            for idx, (name, status, linked) in enumerate(echo_list):
                markup.add(InlineKeyboardButton(
                    f"{status} {name}",
                    callback_data=f"echo_{idx}"
                ))

            # C++ меню 'E' case 3 (FIDO.CPP:2779): создание доступно со статуса
            # Point (весь вызов меню 'E' в C++ под гейтом `if (you.status)`)
            if state.player.status >= 1:
                markup.add(InlineKeyboardButton("➕ Создать эхо",
                                                callback_data="echocreate"))

            self.bot.send_message(
                message.chat.id,
                "📬 *Эхоконференции*\n\nВыберите эхо для чтения:",
                reply_markup=markup,
                parse_mode='Markdown'
            )

        @self.bot.callback_query_handler(func=lambda call: call.data.startswith('echo_'))
        def echo_selection(call):
            user_id = call.from_user.id
            state, logic = self._get_game(user_id)
            if not state:
                self.bot.answer_callback_query(call.id, "❌ Нет активной игры")
                return

            echo_idx = int(call.data.split('_')[1])
            echo = state.echoes[echo_idx]

            # Создать меню для эхо
            markup = InlineKeyboardMarkup()
            if echo.stat > 0:
                markup.add(InlineKeyboardButton("📖 Читать", callback_data=f"read_{echo_idx}"))
                # Адаптация: в C++ «написать в эхо» игроку нет (fidomess —
                # внутренний хелпер) — send_echo_message есть бонус адаптации
                markup.add(InlineKeyboardButton("📤 Написать",
                                                callback_data=f"echosend_{echo_idx}"))
            else:
                markup.add(InlineKeyboardButton("🔗 Подключить", callback_data=f"link_{echo_idx}"))
            if echo.stat == 2:
                markup.add(InlineKeyboardButton("⚖️ Модерировать",
                                                callback_data=f"echomod_{echo_idx}"))
            markup.add(InlineKeyboardButton("« Назад", callback_data="back_mail"))

            # Используем обратные кавычки для имени эхо (code style)
            mod_line = "\n⚖️ Вы — модератор" if echo.stat == 2 else ""
            self.bot.edit_message_text(
                f"📧 `{echo.name}`\n\n"
                f"Статус: {'✅ Подключено' if echo.stat > 0 else '⭕ Не подключено'}{mod_line}\n"
                f"Сообщений: {echo.msg}\n"
                f"Непрочитанных: {echo.newm}",
                call.message.chat.id,
                call.message.message_id,
                reply_markup=markup,
                parse_mode='Markdown'
            )
            self.bot.answer_callback_query(call.id)

        @self.bot.callback_query_handler(func=lambda call: call.data.startswith('read_'))
        def read_echo(call):
            user_id = call.from_user.id
            state, logic = self._get_game(user_id)
            if not state:
                self.bot.answer_callback_query(call.id, "❌ Нет активной игры")
                return

            echo_idx = int(call.data.split('_')[1])
            result = logic.read_echo(echo_idx)

            self.bot.answer_callback_query(call.id)
            self.bot.send_message(call.message.chat.id, result)

        @self.bot.callback_query_handler(func=lambda call: call.data.startswith('link_'))
        def link_echo(call):
            user_id = call.from_user.id
            state, logic = self._get_game(user_id)
            if not state:
                self.bot.answer_callback_query(call.id, "❌ Нет активной игры")
                return

            echo_idx = int(call.data.split('_')[1])
            result = logic.link_echo(echo_idx)

            self.bot.answer_callback_query(call.id, result)

        # === Эхо: создание / модерация / отправка (C++ меню 'E', FIDO.CPP:2774-2822) ===

        @self.bot.callback_query_handler(func=lambda call: call.data == 'echocreate')
        def echo_create_start(call):
            user_id = call.from_user.id
            state, logic = self._get_game(user_id)
            if not state:
                self.bot.answer_callback_query(call.id, "❌ Нет активной игры")
                return
            if state.player.status < 1:
                self.bot.answer_callback_query(call.id,
                    "❌ Создание эхо доступно только со статуса Point")
                return
            if state.player.moder > 3:
                self.bot.answer_callback_query(call.id,
                    "❌ Вы уже модерируете слишком много эхо!")
                return
            state.pending_echo_name = True
            self._save_game(user_id, state)
            self.bot.answer_callback_query(call.id)
            markup = InlineKeyboardMarkup()
            markup.add(InlineKeyboardButton("❌ Отмена", callback_data="echocancel"))
            self.bot.send_message(
                call.message.chat.id,
                "✉️ *Создание эхоконференции*\n\n"
                "Введите название конференции (до 29 символов):",
                reply_markup=markup,
                parse_mode='Markdown'
            )

        @self.bot.callback_query_handler(func=lambda call: call.data == 'echocancel')
        def echo_create_cancel(call):
            user_id = call.from_user.id
            state, logic = self._get_game(user_id)
            if state:
                state.pending_echo_name = False
                self._save_game(user_id, state)
            self.bot.answer_callback_query(call.id, "Создание отменено")
            try:
                self.bot.delete_message(call.message.chat.id, call.message.message_id)
            except Exception:
                pass

        def _is_echo_name(m):
            """Название эхо: только когда создание реально начато."""
            if not m.text or not m.from_user or m.text.startswith('/'):
                return False
            try:
                state, _ = self._get_game(m.from_user.id)
            except Exception:
                return False
            return bool(state and state.pending_echo_name)

        @self.bot.message_handler(func=_is_echo_name)
        def echo_name_input(message):
            user_id = message.from_user.id
            state, logic = self._get_game(user_id)
            name = message.text.strip()
            if not name:
                state.pending_echo_name = False
                self._save_game(user_id, state)
                self.bot.send_message(message.chat.id, "❌ Некорректное имя эхо")
                return
            if len(name) > 29:  # C++: input(echoes[E]->name, 29)
                self.bot.send_message(
                    message.chat.id,
                    "❌ Название слишком длинное (до 29 символов). "
                    "Попробуйте ещё раз или нажмите «❌ Отмена».")
                return  # pending остаётся — возможна повторная попытка
            result = logic.create_echo(name)
            state.pending_echo_name = False
            self._save_game(user_id, state)
            self.bot.send_message(message.chat.id, result)

        @self.bot.callback_query_handler(func=lambda call: call.data.startswith('echomod_'))
        def echo_moderate(call):
            user_id = call.from_user.id
            state, logic = self._get_game(user_id)
            if not state:
                self.bot.answer_callback_query(call.id, "❌ Нет активной игры")
                return

            echo_idx = int(call.data.split('_')[1])
            result = logic.moderate_echo(echo_idx, "info")

            self.bot.answer_callback_query(call.id)
            self.bot.send_message(call.message.chat.id, result)

        @self.bot.callback_query_handler(func=lambda call: call.data.startswith('echosend_'))
        def echo_send(call):
            user_id = call.from_user.id
            state, logic = self._get_game(user_id)
            if not state:
                self.bot.answer_callback_query(call.id, "❌ Нет активной игры")
                return

            echo_idx = int(call.data.split('_')[1])
            result = logic.send_echo_message(echo_idx, "general")

            self.bot.answer_callback_query(call.id)
            self.bot.send_message(call.message.chat.id, result)
            # Автосохранение только при успехе (❌-ответы ничего не меняют)
            if not result.startswith("❌"):
                self._save_game(user_id, state)

        @self.bot.message_handler(commands=['work'])
        def work_command(message):
            user_id = message.from_user.id
            state, logic = self._get_game(user_id)
            if not state:
                self.bot.send_message(message.chat.id, "❌ Нет активной игры. Начните новую игру!",
                                      reply_markup=self._get_start_keyboard())
                return

            result = logic.work()
            self.bot.send_message(message.chat.id, result)

        @self.bot.message_handler(commands=['sleep'])
        def sleep_command(message):
            user_id = message.from_user.id
            state, logic = self._get_game(user_id)
            if not state:
                self.bot.send_message(message.chat.id, "❌ Нет активной игры. Начните новую игру!",
                                      reply_markup=self._get_start_keyboard())
                return

            markup = InlineKeyboardMarkup()
            markup.row(
                InlineKeyboardButton("4ч", callback_data="sleep_4"),
                InlineKeyboardButton("6ч", callback_data="sleep_6"),
                InlineKeyboardButton("8ч", callback_data="sleep_8")
            )
            self.bot.send_message(message.chat.id, "Сколько часов спать?", reply_markup=markup)

        @self.bot.callback_query_handler(func=lambda call: call.data.startswith('sleep_'))
        def sleep_duration(call):
            user_id = call.from_user.id
            state, logic = self._get_game(user_id)
            if not state:
                self.bot.answer_callback_query(call.id, "❌ Нет активной игры")
                return

            hours = int(call.data.split('_')[1])
            result = logic.sleep(hours)

            self.bot.answer_callback_query(call.id)
            self.bot.edit_message_text(result, call.message.chat.id, call.message.message_id)

        @self.bot.message_handler(commands=['entertainment'])
        def entertainment_command(message):
            user_id = message.from_user.id
            state, logic = self._get_game(user_id)
            if not state:
                self.bot.send_message(message.chat.id, "❌ Нет активной игры. Начните новую игру!",
                                      reply_markup=self._get_start_keyboard())
                return

            result = logic.entertainment()
            self.bot.send_message(message.chat.id, result)

        @self.bot.message_handler(commands=['vacation'])
        def vacation_command(message):
            """/vacation <сумма> — взятка «проспаться» (C++ меню 'T' case 2)."""
            parts = (message.text or "").split()
            if len(parts) < 2 or not parts[1].lstrip('-').isdigit():
                self.bot.send_message(
                    message.chat.id,
                    "Использование: /vacation <сумма>\n\n"
                    "Взятка «проспаться» (5-999$): чем больше платишь,\n"
                    "тем дольше станция в дауне, но лучше настроение.\n"
                    "⚠️ Если дней дауна > 4 — потеряешь работу!")
                return
            user_id = message.from_user.id
            state, logic = self._get_game(user_id)
            if not state:
                self.bot.send_message(message.chat.id,
                                      "❌ Нет активной игры. Начните новую игру!",
                                      reply_markup=self._get_start_keyboard())
                return
            result = logic.vacation_bribe(int(parts[1]))
            self.bot.send_message(message.chat.id, result)

        @self.bot.message_handler(commands=['autopilot'])
        def autopilot_command(message):
            """/autopilot — показать; /autopilot <0-3> <значение> — задать."""
            user_id = message.from_user.id
            state, logic = self._get_game(user_id)
            if not state:
                self.bot.send_message(message.chat.id,
                                      "❌ Нет активной игры. Начните новую игру!",
                                      reply_markup=self._get_start_keyboard())
                return
            parts = (message.text or "").split()
            if len(parts) >= 3 and parts[1].isdigit() and parts[2].lstrip('-').isdigit():
                slot, value = int(parts[1]), int(parts[2])
                result = logic.set_autopilot(slot, value)
            else:
                info = logic.get_autopilot()
                lines = ["⚙️ *Автопилот* (C++ меню 'T'):\n"]
                for s in info["slots"]:
                    lines.append(f"{s['name']}: {s['value_name']} "
                                 f"(задать: /autopilot {info['slots'].index(s)} 0|1|2)")
                lines.append(f"Антивирус: каждые {info['antivirus_days']} дн. "
                             f"(0 — выкл; задать: /autopilot 3 <дни>)")
                self.bot.send_message(message.chat.id, "\n".join(lines),
                                      parse_mode='Markdown')
                return
            self.bot.send_message(message.chat.id, result)

        @self.bot.message_handler(commands=['upgrade'])
        def upgrade_command(message):
            user_id = message.from_user.id
            state, logic = self._get_game(user_id)
            if not state:
                self.bot.send_message(message.chat.id, "❌ Нет активной игры. Начните новую игру!",
                                      reply_markup=self._get_start_keyboard())
                return

            markup = InlineKeyboardMarkup()
            markup.add(InlineKeyboardButton("💻 Улучшить компьютер", callback_data="upgrade_computer"))
            markup.add(InlineKeyboardButton("📞 Улучшить модем", callback_data="upgrade_modem"))
            markup.add(InlineKeyboardButton("💾 Улучшить HDD", callback_data="upgrade_hdd"))

            self.bot.send_message(
                message.chat.id,
                "🛠 *Улучшение оборудования*\n\nЧто вы хотите улучшить?",
                reply_markup=markup,
                parse_mode='Markdown'
            )

        @self.bot.callback_query_handler(func=lambda call: call.data.startswith('upgrade_'))
        def upgrade_equipment(call):
            user_id = call.from_user.id
            state, logic = self._get_game(user_id)
            if not state:
                self.bot.answer_callback_query(call.id, "❌ Нет активной игры")
                return

            equip_type = call.data.split('_')[1]
            result = logic.upgrade_equipment(equip_type)

            self.bot.answer_callback_query(call.id)
            self.bot.edit_message_text(result, call.message.chat.id, call.message.message_id)

        @self.bot.message_handler(commands=['friends'])
        def friends_command(message):
            user_id = message.from_user.id
            state, logic = self._get_game(user_id)
            if not state:
                self.bot.send_message(message.chat.id, "❌ Нет активной игры. Начните новую игру!",
                                      reply_markup=self._get_start_keyboard())
                return

            markup = InlineKeyboardMarkup()
            markup.add(InlineKeyboardButton("💰 Занять деньги", callback_data="borrow"))

            self.bot.send_message(
                message.chat.id,
                f"👥 *Друзья: {state.player.friends}*\n\nЧто вы хотите сделать?",
                reply_markup=markup,
                parse_mode='Markdown'
            )

        @self.bot.callback_query_handler(func=lambda call: call.data == 'borrow')
        def borrow_money(call):
            user_id = call.from_user.id
            state, logic = self._get_game(user_id)
            if not state:
                self.bot.answer_callback_query(call.id, "❌ Нет активной игры")
                return

            result = logic.borrow_money()
            self.bot.answer_callback_query(call.id)
            self.bot.edit_message_text(result, call.message.chat.id, call.message.message_id)

        @self.bot.message_handler(commands=['soft'])
        def soft_command(message):
            user_id = message.from_user.id
            state, logic = self._get_game(user_id)
            if not state:
                self.bot.send_message(message.chat.id, "❌ Нет активной игры. Начните новую игру!",
                                      reply_markup=self._get_start_keyboard())
                return

            p = state.player
            markup = InlineKeyboardMarkup()
            markup.add(InlineKeyboardButton("🦠 Проверить вирусы", callback_data="vircheck"))
            markup.add(InlineKeyboardButton("💿 Установить ОС", callback_data="installos"))
            markup.add(InlineKeyboardButton("🛒 Купить софт", callback_data="buysoft_menu"))

            # Информация о вирусах и антивирусе
            virus_info = f"🦠 Вирусов: {p.virus}" if p.virus > 0 else "✅ Вирусов нет"

            # Проверка наличия антивируса (может быть 0 или объект Date)
            from models import Date
            if p.antiv and isinstance(p.antiv, Date) and p.antiv.Date:
                antiv_age = state.D - p.antiv
                antiv_info = f"🛡 Антивирус: есть (возраст {antiv_age} дней)"
                if antiv_age > 16:
                    antiv_info += " ⚠️ СТАРЫЙ!"
            else:
                antiv_info = "❌ Антивируса нет"

            # Информация об ОС
            from models import OS_NAMES
            os_info = f"💿 ОС: {OS_NAMES[p.os]}" if p.os < len(OS_NAMES) else "❌ ОС не установлена"

            self.bot.send_message(
                message.chat.id,
                f"💾 *Софт*\n\n{os_info}\n{antiv_info}\n{virus_info}\n\nВыберите действие:",
                reply_markup=markup,
                parse_mode='Markdown'
            )

        @self.bot.callback_query_handler(func=lambda call: call.data == 'vircheck')
        def vircheck_callback(call):
            user_id = call.from_user.id
            state, logic = self._get_game(user_id)
            if not state:
                self.bot.answer_callback_query(call.id, "❌ Нет активной игры")
                return

            result = logic.check_viruses()

            if "error" in result:
                response = result["error"]
            else:
                response = f"🦠 *Проверка завершена!*\n\n"
                response += f"⏱ Времени затрачено: {result['check_time']}мин\n"
                if result['cured'] > 0:
                    response += f"✅ Вылечено вирусов: {result['cured']}\n"
                else:
                    response += "✅ Вирусов не найдено\n"
                if result['old_warning']:
                    response += f"\n⚠️ Внимание: ваш антивирус слишком старый ({result['antivirus_age']} дней)!"

            self.bot.answer_callback_query(call.id)
            self.bot.edit_message_text(response, call.message.chat.id, call.message.message_id,
                                       parse_mode='Markdown')

        @self.bot.callback_query_handler(func=lambda call: call.data == 'installos')
        def installos_callback(call):
            user_id = call.from_user.id
            state, logic = self._get_game(user_id)
            if not state:
                self.bot.answer_callback_query(call.id, "❌ Нет активной игры")
                return

            # Показать меню выбора ОС
            from models import OS_NAMES, OS_INFO
            markup = InlineKeyboardMarkup()
            for i, os_name in enumerate(OS_NAMES):
                os_info = OS_INFO[i]
                info_text = f"{os_name} ({os_info['size'] // 1024}MB, {os_info['itime']}мин)"
                markup.row(InlineKeyboardButton(info_text, callback_data=f"instosidx_{i}"))

            self.bot.answer_callback_query(call.id)
            self.bot.edit_message_text(
                "💿 *Выберите ОС для установки:*",
                call.message.chat.id,
                call.message.message_id,
                reply_markup=markup,
                parse_mode='Markdown'
            )

        @self.bot.callback_query_handler(func=lambda call: call.data.startswith('instosidx_'))
        def installos_idx_callback(call):
            user_id = call.from_user.id
            state, logic = self._get_game(user_id)
            if not state:
                self.bot.answer_callback_query(call.id, "❌ Нет активной игры")
                return

            os_idx = int(call.data.split('_')[1])
            result = logic.install_os(os_idx)

            self.bot.answer_callback_query(call.id)
            self.bot.edit_message_text(result, call.message.chat.id, call.message.message_id)

        @self.bot.callback_query_handler(func=lambda call: call.data == 'buysoft_menu')
        def buysoft_menu_callback(call):
            user_id = call.from_user.id
            state, logic = self._get_game(user_id)
            if not state:
                self.bot.answer_callback_query(call.id, "❌ Нет активной игры")
                return

            # Показать меню типов софта
            markup = InlineKeyboardMarkup()
            markup.row(InlineKeyboardButton("🛡 Антивирус", callback_data="buysoft_type_0"))
            markup.row(InlineKeyboardButton("💼 Софт для работы", callback_data="buysoft_type_1"))
            markup.row(InlineKeyboardButton("🎮 Игрушки", callback_data="buysoft_type_2"))

            self.bot.answer_callback_query(call.id)
            self.bot.edit_message_text(
                "🛒 *Магазин софта*\n\nВыберите категорию:",
                call.message.chat.id,
                call.message.message_id,
                reply_markup=markup,
                parse_mode='Markdown'
            )

        @self.bot.callback_query_handler(func=lambda call: call.data.startswith('buysoft_type_'))
        def buysoft_type_callback(call):
            user_id = call.from_user.id
            state, logic = self._get_game(user_id)
            if not state:
                self.bot.answer_callback_query(call.id, "❌ Нет активной игры")
                return

            soft_type = int(call.data.split('_')[-1])
            result = logic.buy_software(soft_type)

            if "error" in result:
                self.bot.answer_callback_query(call.id)
                self.bot.edit_message_text(result["error"], call.message.chat.id, call.message.message_id)
                return

            # Показать список предложений
            offers = result["offers"]
            soft_type = result["type"]

            markup = InlineKeyboardMarkup()
            text = "🛒 *Магазин софта*\n\nДоступные предложения:\n\n"

            for i, offer in enumerate(offers):
                if offer["volume"] > 0:
                    text += f"{i + 1}. {offer['name']}: ${offer['price']} ({offer['volume']}MB)\n"
                    markup.row(InlineKeyboardButton(
                        f"{i + 1}. ${offer['price']} - {offer['volume']}MB",
                        callback_data=f"buysoft_purchase_{soft_type}_{i}_{offer['price']}_{offer['volume']}"
                    ))
                else:
                    text += f"{i + 1}. {offer['name']}: ${offer['price']}\n"
                    markup.row(InlineKeyboardButton(
                        f"{i + 1}. ${offer['price']}",
                        callback_data=f"buysoft_purchase_{soft_type}_{i}_{offer['price']}_0"
                    ))

            self.bot.answer_callback_query(call.id)
            self.bot.edit_message_text(text, call.message.chat.id, call.message.message_id,
                                       reply_markup=markup, parse_mode='Markdown')

        @self.bot.callback_query_handler(func=lambda call: call.data.startswith('buysoft_purchase_'))
        def buysoft_purchase_callback(call):
            user_id = call.from_user.id
            state, logic = self._get_game(user_id)
            if not state:
                self.bot.answer_callback_query(call.id, "❌ Нет активной игры")
                return

            # Парсинг параметров: buysoft_purchase_type_idx_price_volume
            parts = call.data.split('_')
            soft_type = int(parts[2])
            offer_idx = int(parts[3])
            price = int(parts[4])
            volume = int(parts[5])

            result = logic.purchase_software(soft_type, offer_idx, price, volume)

            self.bot.answer_callback_query(call.id)
            self.bot.edit_message_text(result, call.message.chat.id, call.message.message_id,
                                       parse_mode='Markdown')

            # Auto-save after purchase
            self._save_game(user_id, state)
            logger.info(f"User {user_id} game auto-saved after software purchase")

        @self.bot.message_handler(commands=['work'])
        def work_main_command(message):
            user_id = message.from_user.id
            state, logic = self._get_game(user_id)
            if not state:
                self.bot.send_message(message.chat.id, "❌ Нет активной игры. Начните новую игру!",
                                      reply_markup=self._get_start_keyboard())
                return

            # Меню работы
            p = state.player
            markup = InlineKeyboardMarkup()

            if p.wprof == 0:
                # Не работает - предложить поиск работы
                # Получаем имя эхо JOB с префиксом города (индекс 6)
                job_echo_name = state.echoes[6].name if len(state.echoes) > 6 else "JOB"
                markup.add(InlineKeyboardButton(f"🔍 Искать работу ({job_echo_name})", callback_data="joboffer"))
            else:
                # Работает - показать меню
                markup.add(InlineKeyboardButton("💼 Работать", callback_data="dowork"))
                markup.add(InlineKeyboardButton("🚪 Уволиться", callback_data="quitjob"))

            work_info = logic.get_work_info()

            self.bot.send_message(
                message.chat.id,
                f"💼 *Работа*\n\n{work_info}",
                reply_markup=markup,
                parse_mode='Markdown'
            )

        @self.bot.callback_query_handler(func=lambda call: call.data == 'dowork')
        def dowork_callback(call):
            user_id = call.from_user.id
            state, logic = self._get_game(user_id)
            if not state:
                self.bot.answer_callback_query(call.id, "❌ Нет активной игры")
                return

            result = logic.work()
            self.bot.answer_callback_query(call.id)
            self.bot.edit_message_text(result, call.message.chat.id, call.message.message_id)

        @self.bot.callback_query_handler(func=lambda call: call.data == 'quitjob')
        def quitjob_callback(call):
            user_id = call.from_user.id
            state, logic = self._get_game(user_id)
            if not state:
                self.bot.answer_callback_query(call.id, "❌ Нет активной игры")
                return

            result = logic.quit_job()
            self.bot.answer_callback_query(call.id)
            self.bot.edit_message_text(result, call.message.chat.id, call.message.message_id)

        @self.bot.callback_query_handler(func=lambda call: call.data == 'joboffer')
        def joboffer_callback(call):
            user_id = call.from_user.id
            state, logic = self._get_game(user_id)
            if not state:
                self.bot.answer_callback_query(call.id, "❌ Нет активной игры")
                return

            result = logic.get_job_offers()

            if "error" in result:
                self.bot.answer_callback_query(call.id)
                self.bot.edit_message_text(result["error"], call.message.chat.id, call.message.message_id)
                return

            # Специальное предложение
            if "special" in result:
                markup = InlineKeyboardMarkup()
                markup.row(
                    InlineKeyboardButton("✅ Принять", callback_data=f"special_accept_{result['special']}"),
                    InlineKeyboardButton("❌ Отказаться", callback_data="special_decline")
                )
                self.bot.answer_callback_query(call.id)
                self.bot.edit_message_text(result["message"], call.message.chat.id, call.message.message_id,
                                           reply_markup=markup)
                return

            # Обычные предложения работы
            from models import PROF_NAMES
            markup = InlineKeyboardMarkup()

            # Получаем имя эхо JOB с префиксом города
            job_echo_name = state.echoes[6].name if len(state.echoes) > 6 else "JOB"
            # Экранируем для Markdown
            safe_job_echo = escape_markdown(job_echo_name)
            text = f"🔍 *Предложения работы из эхо {safe_job_echo}*\n\n"
            for i, offer in enumerate(result["offers"]):
                prof_name = PROF_NAMES[offer["profession"]]
                salary = offer["salary"]
                work_time = offer["work_time"]
                text += f"{i + 1}. {prof_name}: ${salary}/мес, {work_time // 60}ч {work_time % 60}м/день\n"
                markup.row(InlineKeyboardButton(
                    f"{i + 1}. {prof_name} - ${salary}",
                    callback_data=f"acceptjob_{i}"
                ))

            # Сохраняем предложения в состояние игры для последующего использования
            if not hasattr(state, 'job_offers'):
                state.job_offers = {}
            state.job_offers[user_id] = result["offers"]

            self.bot.answer_callback_query(call.id)
            self.bot.edit_message_text(text, call.message.chat.id, call.message.message_id,
                                       reply_markup=markup, parse_mode='Markdown')

        @self.bot.callback_query_handler(func=lambda call: call.data.startswith('acceptjob_'))
        def acceptjob_callback(call):
            user_id = call.from_user.id
            state, logic = self._get_game(user_id)
            if not state:
                self.bot.answer_callback_query(call.id, "❌ Нет активной игры")
                return

            offer_idx = int(call.data.split('_')[1])

            # Получить сохранённое предложение
            if not hasattr(state, 'job_offers') or user_id not in state.job_offers:
                self.bot.answer_callback_query(call.id, "❌ Предложение истекло")
                return

            offer = state.job_offers[user_id][offer_idx]
            result = logic.accept_job(offer)

            # Очистить сохранённые предложения
            del state.job_offers[user_id]

            self.bot.answer_callback_query(call.id)
            self.bot.edit_message_text(result, call.message.chat.id, call.message.message_id)

        @self.bot.callback_query_handler(func=lambda call: call.data.startswith('special_accept_'))
        def special_accept_callback(call):
            user_id = call.from_user.id
            state, logic = self._get_game(user_id)
            if not state:
                self.bot.answer_callback_query(call.id, "❌ Нет активной игры")
                return

            # Получить тип специального предложения (usa или shop)
            offer_type = call.data.split('_')[2]
            result = logic.accept_special_offer(offer_type)

            if "error" in result:
                self.bot.answer_callback_query(call.id, result["error"])
                return

            # Сохранить игру перед завершением
            self._save_game(user_id, state)

            # Показать финальное сообщение
            self.bot.answer_callback_query(call.id, "🎉 Поздравляем!")
            self.bot.edit_message_text(result["message"], call.message.chat.id, call.message.message_id)

        @self.bot.callback_query_handler(func=lambda call: call.data == 'special_decline')
        def special_decline_callback(call):
            user_id = call.from_user.id
            state, logic = self._get_game(user_id)
            if not state:
                self.bot.answer_callback_query(call.id, "❌ Нет активной игры")
                return

            self.bot.answer_callback_query(call.id, "Вы отказались от предложения")
            self.bot.edit_message_text(
                "❌ Вы отказались от специального предложения.\n\n"
                "Возможно, в будущем появятся новые возможности!",
                call.message.chat.id,
                call.message.message_id
            )

        @self.bot.callback_query_handler(func=lambda call: call.data == 'points_setmax')
        def points_setmax_callback(call):
            user_id = call.from_user.id
            state, logic = self._get_game(user_id)
            if not state:
                self.bot.answer_callback_query(call.id, "❌ Нет активной игры")
                return

            # Показать варианты лимитов
            markup = InlineKeyboardMarkup()
            limits = [5, 10, 15, 20, 30, 50]
            for limit in limits:
                markup.row(InlineKeyboardButton(
                    f"{limit} поинтов",
                    callback_data=f"points_setmax_{limit}"
                ))

            self.bot.answer_callback_query(call.id)
            self.bot.edit_message_text(
                "➕ *Установка лимита поинтов*\n\n"
                "Выберите максимальное количество поинтов для подключения:\n\n"
                "💡 Чем больше поинтов, тем больше репутации и траффика вы получите!",
                call.message.chat.id,
                call.message.message_id,
                reply_markup=markup,
                parse_mode='Markdown'
            )

        @self.bot.callback_query_handler(func=lambda call: call.data.startswith('points_setmax_'))
        def points_setmax_value_callback(call):
            user_id = call.from_user.id
            state, logic = self._get_game(user_id)
            if not state:
                self.bot.answer_callback_query(call.id, "❌ Нет активной игры")
                return

            limit = int(call.data.split('_')[2])
            result = logic.set_max_points(limit)

            self.bot.answer_callback_query(call.id, "Лимит установлен!")
            self.bot.edit_message_text(result, call.message.chat.id, call.message.message_id)

        @self.bot.callback_query_handler(func=lambda call: call.data == 'points_disconnect')
        def points_disconnect_callback(call):
            user_id = call.from_user.id
            state, logic = self._get_game(user_id)
            if not state:
                self.bot.answer_callback_query(call.id, "❌ Нет активной игры")
                return

            p = state.player

            if p.points == 0:
                self.bot.answer_callback_query(call.id, "❌ У вас нет подключенных поинтов")
                return

            # Показать варианты количества для отключения
            markup = InlineKeyboardMarkup()
            counts = []
            if p.points >= 1:
                counts.append(1)
            if p.points >= 5:
                counts.append(5)
            if p.points >= 10:
                counts.append(10)
            if p.points >= 20:
                counts.append(20)
            counts.append(p.points)  # Отключить все

            for count in sorted(set(counts)):
                label = f"Отключить {count}" if count < p.points else f"Отключить все ({p.points})"
                markup.row(InlineKeyboardButton(
                    label,
                    callback_data=f"points_disconnect_{count}"
                ))

            self.bot.answer_callback_query(call.id)
            self.bot.edit_message_text(
                f"➖ *Отключение поинтов*\n\n"
                f"Текущее количество: *{p.points}* поинтов\n\n"
                f"⚠️ За каждый отключенный поинт вы потеряете 4-5 репутации!",
                call.message.chat.id,
                call.message.message_id,
                reply_markup=markup,
                parse_mode='Markdown'
            )

        @self.bot.callback_query_handler(func=lambda call: call.data.startswith('points_disconnect_'))
        def points_disconnect_value_callback(call):
            user_id = call.from_user.id
            state, logic = self._get_game(user_id)
            if not state:
                self.bot.answer_callback_query(call.id, "❌ Нет активной игры")
                return

            count = int(call.data.split('_')[2])
            result = logic.disconnect_points(count)

            self.bot.answer_callback_query(call.id, "Поинты отключены")
            self.bot.edit_message_text(result, call.message.chat.id, call.message.message_id)

        @self.bot.callback_query_handler(func=lambda call: call.data == 'military_bribe')
        def military_bribe_callback(call):
            user_id = call.from_user.id
            state, logic = self._get_game(user_id)
            if not state:
                self.bot.answer_callback_query(call.id, "❌ Нет активной игры")
                return

            p = state.player
            max_bribe = min(99900, p.money)

            # Показать варианты сумм взятки
            markup = InlineKeyboardMarkup()
            amounts = [100, 500, 1000, 2000, 5000, 10000]
            for amount in amounts:
                if amount <= max_bribe:
                    markup.row(InlineKeyboardButton(
                        f"${amount}",
                        callback_data=f"military_bribe_amt_{amount}"
                    ))

            if max_bribe >= 100:
                self.bot.answer_callback_query(call.id)
                self.bot.edit_message_text(
                    f"💰 *Взятка*\n\nУ вас есть: ${p.money}\n\nВыберите сумму взятки:\n\n"
                    f"💡 Чем больше сумма, тем выше шанс успеха!\n"
                    f"✅ ≥$2000 - высокий шанс полного освобождения\n"
                    f"⚠️ ≥$600 - шанс получить отсрочку\n"
                    f"❌ <$600 - высокий риск провала",
                    call.message.chat.id,
                    call.message.message_id,
                    reply_markup=markup,
                    parse_mode='Markdown'
                )
            else:
                self.bot.answer_callback_query(call.id)
                self.bot.edit_message_text(
                    "❌ У вас недостаточно денег для взятки (минимум $100)!\n\n🪖 Тебя забрали в армию.\n\n*ИГРА ОКОНЧЕНА*",
                    call.message.chat.id,
                    call.message.message_id,
                    parse_mode='Markdown'
                )
                # Удалить игру
                if user_id in self.games:
                    del self.games[user_id]

        @self.bot.callback_query_handler(func=lambda call: call.data.startswith('military_bribe_amt_'))
        def military_bribe_amount_callback(call):
            user_id = call.from_user.id
            state, logic = self._get_game(user_id)
            if not state:
                self.bot.answer_callback_query(call.id, "❌ Нет активной игры")
                return

            amount = int(call.data.split('_')[-1])
            result = logic.military_office_bribe(amount)

            self.bot.answer_callback_query(call.id)

            if result.get("error"):
                self.bot.edit_message_text(result["error"], call.message.chat.id, call.message.message_id)
            elif result.get("success"):
                # Успех - освобождение или отсрочка
                self.bot.edit_message_text(result["message"], call.message.chat.id, call.message.message_id,
                                           parse_mode='Markdown')
                # Auto-save after military bribe success
                self._save_game(user_id, state)
                logger.info(f"User {user_id} game auto-saved after military bribe")
            else:
                # Провал - армия (конец игры)
                self.bot.edit_message_text(result["message"], call.message.chat.id, call.message.message_id,
                                           parse_mode='Markdown')
                # Удалить игру
                if user_id in self.games:
                    del self.games[user_id]

        @self.bot.callback_query_handler(func=lambda call: call.data == 'military_friends')
        def military_friends_callback(call):
            user_id = call.from_user.id
            state, logic = self._get_game(user_id)
            if not state:
                self.bot.answer_callback_query(call.id, "❌ Нет активной игры")
                return

            result = logic.military_office_friends()

            self.bot.answer_callback_query(call.id)

            if result.get("success"):
                # Успех - отсрочка
                self.bot.edit_message_text(result["message"], call.message.chat.id, call.message.message_id,
                                           parse_mode='Markdown')
                # Auto-save after military friends help
                self._save_game(user_id, state)
                logger.info(f"User {user_id} game auto-saved after military friends help")
            else:
                # Провал - армия (конец игры)
                self.bot.edit_message_text(result["message"], call.message.chat.id, call.message.message_id,
                                           parse_mode='Markdown')
                # Удалить игру
                if user_id in self.games:
                    del self.games[user_id]

        @self.bot.message_handler(commands=['study'])
        def study_command(message):
            user_id = message.from_user.id
            state, logic = self._get_game(user_id)
            if not state:
                self.bot.send_message(message.chat.id, "❌ Нет активной игры. Начните новую игру!",
                                      reply_markup=self._get_start_keyboard())
                return

            # Показываем меню учёбы
            markup = InlineKeyboardMarkup()

            if state.player.sprof:
                # Уже учится
                markup.row(InlineKeyboardButton(f"📊 Инфо", callback_data="study_info"))
                markup.row(
                    InlineKeyboardButton(f"⚡ Интенсивность ({state.player.intens}%)", callback_data="study_intensity"))
                markup.row(InlineKeyboardButton("🚫 Бросить учёбу", callback_data="study_quit"))
                self.bot.send_message(
                    message.chat.id,
                    f"📚 *Учёба*\n\n{logic.get_study_info()}",
                    reply_markup=markup,
                    parse_mode='Markdown'
                )
            else:
                # Не учится
                markup.row(InlineKeyboardButton("🎓 Поступить в университет", callback_data="study_university"))
                markup.row(InlineKeyboardButton("📖 Поступить на курсы", callback_data="study_courses"))
                self.bot.send_message(
                    message.chat.id,
                    "📚 *Учёба*\n\nВыберите тип обучения:",
                    reply_markup=markup,
                    parse_mode='Markdown'
                )

        @self.bot.callback_query_handler(func=lambda call: call.data == 'study_info')
        def study_info_callback(call):
            user_id = call.from_user.id
            state, logic = self._get_game(user_id)
            if not state:
                self.bot.answer_callback_query(call.id, "❌ Нет активной игры")
                return

            self.bot.answer_callback_query(call.id)
            self.bot.edit_message_text(
                f"📚 *Информация об учёбе*\n\n{logic.get_study_info()}",
                call.message.chat.id,
                call.message.message_id,
                parse_mode='Markdown'
            )

        @self.bot.callback_query_handler(func=lambda call: call.data == 'study_intensity')
        def study_intensity_callback(call):
            user_id = call.from_user.id
            state, logic = self._get_game(user_id)
            if not state:
                self.bot.answer_callback_query(call.id, "❌ Нет активной игры")
                return

            markup = InlineKeyboardMarkup()
            markup.row(
                InlineKeyboardButton("50%", callback_data="intens_50"),
                InlineKeyboardButton("75%", callback_data="intens_75")
            )
            markup.row(
                InlineKeyboardButton("100%", callback_data="intens_100"),
                InlineKeyboardButton("125%", callback_data="intens_125")
            )
            markup.row(
                InlineKeyboardButton("150%", callback_data="intens_150"),
                InlineKeyboardButton("200%", callback_data="intens_200")
            )

            self.bot.answer_callback_query(call.id)
            self.bot.edit_message_text(
                f"⚡ *Интенсивность занятий*\n\n"
                f"Текущая: {state.player.intens}%\n\n"
                f"Чем выше интенсивность, тем больше времени уходит на учёбу,\n"
                f"но и навыки растут быстрее!",
                call.message.chat.id,
                call.message.message_id,
                reply_markup=markup,
                parse_mode='Markdown'
            )

        @self.bot.callback_query_handler(func=lambda call: call.data.startswith('intens_'))
        def set_intensity_callback(call):
            user_id = call.from_user.id
            state, logic = self._get_game(user_id)
            if not state:
                self.bot.answer_callback_query(call.id, "❌ Нет активной игры")
                return

            intensity = int(call.data.split('_')[1])
            result = logic.set_study_intensity(intensity)

            self.bot.answer_callback_query(call.id)
            self.bot.edit_message_text(result, call.message.chat.id, call.message.message_id)

        @self.bot.callback_query_handler(func=lambda call: call.data == 'study_quit')
        def study_quit_callback(call):
            user_id = call.from_user.id
            state, logic = self._get_game(user_id)
            if not state:
                self.bot.answer_callback_query(call.id, "❌ Нет активной игры")
                return

            result = logic.quit_study()
            self.bot.answer_callback_query(call.id)
            self.bot.edit_message_text(result, call.message.chat.id, call.message.message_id)

        @self.bot.callback_query_handler(func=lambda call: call.data == 'study_university')
        def study_university_callback(call):
            user_id = call.from_user.id
            state, logic = self._get_game(user_id)
            if not state:
                self.bot.answer_callback_query(call.id, "❌ Нет активной игры")
                return

            # Выбор специальности
            from models import PROF_NAMES
            markup = InlineKeyboardMarkup()
            for i in range(1, 4):  # 1=Programming, 2=Hardware, 3=Trading
                markup.row(InlineKeyboardButton(PROF_NAMES[i], callback_data=f"univ_{i}"))

            self.bot.answer_callback_query(call.id)
            self.bot.edit_message_text(
                "🎓 *Поступление в университет*\n\n"
                "Выберите специальность:\n\n"
                "📅 Поступление только в июне\n"
                "🎓 Обучение 4 года\n"
                "💵 Бесплатно (стипендия)\n"
                "🎖 Отсрочка от армии",
                call.message.chat.id,
                call.message.message_id,
                reply_markup=markup,
                parse_mode='Markdown'
            )

        @self.bot.callback_query_handler(func=lambda call: call.data.startswith('univ_'))
        def enroll_university_callback(call):
            user_id = call.from_user.id
            state, logic = self._get_game(user_id)
            if not state:
                self.bot.answer_callback_query(call.id, "❌ Нет активной игры")
                return

            prof_idx = int(call.data.split('_')[1])
            result = logic.enroll_university(prof_idx)

            self.bot.answer_callback_query(call.id)
            self.bot.edit_message_text(result, call.message.chat.id, call.message.message_id)

        @self.bot.callback_query_handler(func=lambda call: call.data == 'study_courses')
        def study_courses_callback(call):
            user_id = call.from_user.id
            state, logic = self._get_game(user_id)
            if not state:
                self.bot.answer_callback_query(call.id, "❌ Нет активной игры")
                return

            # Выбор специальности
            from models import PROF_NAMES
            markup = InlineKeyboardMarkup()
            for i in range(1, 4):  # 1=Programming, 2=Hardware, 3=Trading
                markup.row(InlineKeyboardButton(PROF_NAMES[i], callback_data=f"course_{i}"))

            self.bot.answer_callback_query(call.id)
            self.bot.edit_message_text(
                "📖 *Поступление на курсы*\n\n"
                "Выберите специальность:\n\n"
                "⏰ Начало сразу\n"
                "📅 Длительность 3 месяца\n"
                "💵 Стоимость $100",
                call.message.chat.id,
                call.message.message_id,
                reply_markup=markup,
                parse_mode='Markdown'
            )

        @self.bot.callback_query_handler(func=lambda call: call.data.startswith('course_'))
        def enroll_courses_callback(call):
            user_id = call.from_user.id
            state, logic = self._get_game(user_id)
            if not state:
                self.bot.answer_callback_query(call.id, "❌ Нет активной игры")
                return

            prof_idx = int(call.data.split('_')[1])
            result = logic.enroll_courses(prof_idx)

            self.bot.answer_callback_query(call.id)
            self.bot.edit_message_text(result, call.message.chat.id, call.message.message_id)

        @self.bot.message_handler(commands=['bbs'])
        def bbs_command(message):
            user_id = message.from_user.id
            state, logic = self._get_game(user_id)
            if not state:
                self.bot.send_message(message.chat.id, "❌ Нет активной игры. Начните новую игру!",
                                      reply_markup=self._get_start_keyboard())
                return

            bbs_list = logic.get_bbs_list()
            markup = InlineKeyboardMarkup()
            for bbs_idx, name, status in bbs_list:
                markup.row(InlineKeyboardButton(f"{name} - {status}", callback_data=f"callbbs_{bbs_idx}"))

            self.bot.send_message(
                message.chat.id,
                "📞 *Выберите BBS для звонка:*\n\n"
                "↑ = Загружено, ↓ = Скачано\n"
                "🔴 = Не работает, 🚫 = Забанен, ✅ = Доступно",
                reply_markup=markup,
                parse_mode='Markdown'
            )

        @self.bot.callback_query_handler(func=lambda call: call.data.startswith('callbbs_'))
        def call_bbs_callback(call):
            user_id = call.from_user.id
            state, logic = self._get_game(user_id)
            if not state:
                self.bot.answer_callback_query(call.id, "❌ Нет активной игры")
                return

            bbs_idx = int(call.data.split('_')[1])
            result = logic.call_bbs(bbs_idx)

            if "error" in result:
                self.bot.answer_callback_query(call.id)
                self.bot.edit_message_text(result["error"], call.message.chat.id, call.message.message_id)
                return

            # Показать информацию о подключении и меню
            bbs_art = result['bbs_art']
            # Telegram code block максимум ~3000 символов, обрежем если нужно
            if len(bbs_art) > 2000:
                bbs_art = bbs_art[:2000] + "\n..."

            conn_msg = (
                f"📞 *CONNECT {result['connection_speed']} bps*\n\n"
                f"Подключено к: {result['bbs_name']}\n"
                f"Время сессии: {result['session_time']} минут\n"
                f"Скорость передачи: ~{result['cps']} CPS\n\n"
                f"```\n{bbs_art}\n```\n\n"
                f"Что вы хотите сделать?"
            )

            markup = InlineKeyboardMarkup()
            markup.row(
                InlineKeyboardButton("📤 Загрузить", callback_data=f"bbsup_{bbs_idx}"),
                InlineKeyboardButton("📥 Скачать", callback_data=f"bbsdown_{bbs_idx}")
            )
            markup.row(InlineKeyboardButton("📧 Сообщения", callback_data=f"bbsmsg_{bbs_idx}"))
            markup.row(InlineKeyboardButton("🔌 Отключиться", callback_data=f"bbsquit_{bbs_idx}"))

            # Store session info
            if user_id not in self.games:
                return
            state.bbs_session = {
                'bbs_idx': bbs_idx,
                'session_time': result['session_time'],
                'cps': result['cps']
            }

            self.bot.answer_callback_query(call.id)
            self.bot.edit_message_text(conn_msg, call.message.chat.id, call.message.message_id,
                                       reply_markup=markup, parse_mode='Markdown')

        @self.bot.callback_query_handler(func=lambda call: call.data.startswith('bbsup_'))
        def bbs_upload_callback(call):
            user_id = call.from_user.id
            state, logic = self._get_game(user_id)
            if not state or not hasattr(state, 'bbs_session'):
                self.bot.answer_callback_query(call.id, "❌ Сессия истекла")
                return

            bbs_idx = state.bbs_session['bbs_idx']
            session_time = state.bbs_session['session_time']
            cps = state.bbs_session['cps']

            result = logic.bbs_upload(bbs_idx, session_time, cps)

            if "error" in result:
                response = result["error"]
            else:
                response = (
                    f"📤 *Загрузка завершена!*\n\n"
                    f"Загружено: {result['uploaded_kb']} KB\n"
                    f"Времени затрачено: {result['time_taken']} мин\n"
                    f"Скорость передачи: {result['cps_actual']} CPS\n"
                )
                if result['rep_gain'] > 0:
                    response += f"\n⭐ Репутация: +{result['rep_gain']}"
                response += f"\n⏰ Новый лимит времени: {result['new_time_limit']} мин"

                # Update session time
                state.bbs_session['session_time'] = state.bbses[bbs_idx].time

            self.bot.answer_callback_query(call.id)
            self.bot.edit_message_text(response, call.message.chat.id, call.message.message_id,
                                       parse_mode='Markdown')

        @self.bot.callback_query_handler(func=lambda call: call.data.startswith('bbsdown_'))
        def bbs_download_callback(call):
            user_id = call.from_user.id
            state, logic = self._get_game(user_id)
            if not state or not hasattr(state, 'bbs_session'):
                self.bot.answer_callback_query(call.id, "❌ Сессия истекла")
                return

            bbs_idx = state.bbs_session['bbs_idx']
            session_time = state.bbs_session['session_time']
            cps = state.bbs_session['cps']

            result = logic.bbs_download(bbs_idx, session_time, cps)

            if "error" in result:
                response = result["error"]
            else:
                response = (
                    f"📥 *Скачивание завершено!*\n\n"
                    f"Скачано: {result['downloaded_kb']} KB\n"
                    f"Времени затрачено: {result['time_taken']} мин\n"
                    f"Скорость передачи: {result['cps_actual']} CPS\n"
                )
                if result['mood_gain'] > 0:
                    response += f"\n😊 Настроение: +{result['mood_gain']}"
                if result['got_antivirus']:
                    response += f"\n✨ Вы нашли свежий АНТИВИРУС!"
                if result['got_virus']:
                    response += f"\n⚠️ Внимание: возможно обнаружен вирус..."
                response += f"\n⏰ Новый лимит времени: {result['new_time_limit']} мин"

                # Update session time
                state.bbs_session['session_time'] = state.bbses[bbs_idx].time

            self.bot.answer_callback_query(call.id)
            self.bot.edit_message_text(response, call.message.chat.id, call.message.message_id,
                                       parse_mode='Markdown')

        @self.bot.callback_query_handler(func=lambda call: call.data.startswith('bbsmsg_'))
        def bbs_messages_callback(call):
            user_id = call.from_user.id
            state, logic = self._get_game(user_id)
            if not state or not hasattr(state, 'bbs_session'):
                self.bot.answer_callback_query(call.id, "❌ Сессия истекла")
                return

            bbs_idx = state.bbs_session['bbs_idx']
            echoes = logic.get_bbs_echoes(bbs_idx)

            if not echoes:
                self.bot.answer_callback_query(call.id, "📭 Нет доступных эхоконференций")
                return

            markup = InlineKeyboardMarkup()
            for echo_idx, echo_name in echoes:
                markup.row(InlineKeyboardButton(echo_name, callback_data=f"bbsecho_{bbs_idx}_{echo_idx}"))
            markup.row(InlineKeyboardButton("🔙 Назад", callback_data=f"callbbs_{bbs_idx}"))

            self.bot.answer_callback_query(call.id)
            self.bot.edit_message_text(
                "📧 *Эхоконференции:*\n\n📗 = Подключено локально, 📕 = Не подключено",
                call.message.chat.id,
                call.message.message_id,
                reply_markup=markup,
                parse_mode='Markdown'
            )

        @self.bot.callback_query_handler(func=lambda call: call.data.startswith('bbsecho_'))
        def bbs_read_echo_callback(call):
            user_id = call.from_user.id
            state, logic = self._get_game(user_id)
            if not state or not hasattr(state, 'bbs_session'):
                self.bot.answer_callback_query(call.id, "❌ Сессия истекла")
                return

            parts = call.data.split('_')
            bbs_idx = int(parts[1])
            echo_idx = int(parts[2])
            session_time = state.bbs_session['session_time']

            result = logic.bbs_read_echo(bbs_idx, echo_idx, session_time)

            if "error" in result:
                response = result["error"]
            elif "info" in result:
                response = result["info"]
            else:
                response = (
                    f"📖 *Чтение {result['echo_name']}*\n\n"
                    f"Прочитано: {result['read_percent']:.0f}%\n"
                    f"Время: {result['time_taken']} мин\n"
                )
                if result['event']:
                    response += f"\n{result['event']}"

                # Обновить время сессии
                state.bbs_session['session_time'] = state.bbses[bbs_idx].time

            self.bot.answer_callback_query(call.id)
            self.bot.send_message(call.message.chat.id, response, parse_mode='Markdown')

        @self.bot.callback_query_handler(func=lambda call: call.data.startswith('bbsquit_'))
        def bbs_quit_callback(call):
            user_id = call.from_user.id
            state, logic = self._get_game(user_id)
            if not state:
                self.bot.answer_callback_query(call.id, "❌ Нет активной игры")
                return

            bbs_idx = int(call.data.split('_')[1])
            result = logic.bbs_disconnect(bbs_idx)

            if hasattr(state, 'bbs_session'):
                delattr(state, 'bbs_session')

            self.bot.answer_callback_query(call.id)
            self.bot.edit_message_text(result, call.message.chat.id, call.message.message_id)

            # Возвращаем главную клавиатуру
            self.bot.send_message(
                call.message.chat.id,
                "Выберите действие:",
                reply_markup=self._get_main_keyboard()
            )

        @self.bot.message_handler(commands=['endday'])
        def endday_command(message):
            user_id = message.from_user.id
            try:
                logger.info(f"User {user_id} executed /endday")
                state, logic = self._get_game(user_id)
                if not state:
                    self.bot.send_message(message.chat.id, "❌ Нет активной игры. Начните новую игру!",
                                          reply_markup=self._get_start_keyboard())
                    return

                result = logic.end_day()

                # Send day result
                self.bot.send_message(message.chat.id, result, parse_mode='Markdown')

                # Проверка военкомата
                if state.pending_military_office:
                    state.pending_military_office = False
                    markup = InlineKeyboardMarkup()
                    markup.row(InlineKeyboardButton("💰 Дать взятку", callback_data="military_bribe"))
                    markup.row(InlineKeyboardButton("👥 Попросить друзей помочь", callback_data="military_friends"))
                    self.bot.send_message(
                        message.chat.id,
                        "🪖 *Военкомат*\n\nВыберите вариант действий:",
                        reply_markup=markup,
                        parse_mode='Markdown'
                    )

                # Auto-save after day end
                self._save_game(user_id, state)
                logger.info(f"User {user_id} game auto-saved after end_day")

                # Notify user about auto-save
                self.bot.send_message(message.chat.id, "💾 Игра автоматически сохранена")

                logger.debug(f"User {user_id} /endday completed successfully")
            except Exception as e:
                logger.exception(f"Error in /endday handler for user {user_id}: {e}")
                self.bot.send_message(message.chat.id, "❌ Произошла ошибка. Попробуйте позже.")

        @self.bot.message_handler(commands=['save'])
        def save_command(message):
            user_id = message.from_user.id
            try:
                logger.info(f"User {user_id} executed /save")
                state, logic = self._get_game(user_id)
                if not state:
                    self.bot.send_message(message.chat.id, "❌ Нет активной игры. Начните новую игру!",
                                          reply_markup=self._get_start_keyboard())
                    return

                # C++ G/W: явное сохранение не в воскресенье — штраф репутации
                penalty_msg = logic.save_penalty()
                self._save_game(user_id, state)
                self.bot.send_message(message.chat.id, f"💾 Игра сохранена!\n{penalty_msg}")
                logger.success(f"User {user_id} saved game successfully")
            except Exception as e:
                logger.exception(f"Error in /save handler for user {user_id}: {e}")
                self.bot.send_message(message.chat.id, "❌ Ошибка сохранения игры.")

        @self.bot.message_handler(commands=['load'])
        def load_command(message):
            user_id = message.from_user.id
            try:
                logger.info(f"User {user_id} executed /load")
                state = self._load_game(user_id)
                if not state:
                    self.bot.send_message(message.chat.id, "❌ Сохранённая игра не найдена.",
                                          reply_markup=self._get_start_keyboard())
                    return

                logic = GameLogic(state)
                self.games[user_id] = (state, logic)

                self.bot.send_message(
                    message.chat.id,
                    f"✅ Игра загружена!\n"
                    f"📅 Дата: {state.D}\n"
                    f"👤 {state.player.name}\n\n"
                    f"Используйте кнопки для управления:",
                    reply_markup=self._get_main_keyboard()
                )
                logger.success(f"User {user_id} loaded game successfully")
            except Exception as e:
                logger.exception(f"Error in /load handler for user {user_id}: {e}")
                self.bot.send_message(message.chat.id, "❌ Ошибка загрузки игры.")

    def _get_game(self, user_id: int) -> tuple[Optional[GameState], Optional[GameLogic]]:
        """Get game state and logic for user"""
        if user_id not in self.games:
            # Try to load from disk
            state = self._load_game(user_id)
            if state:
                logic = GameLogic(state)
                self.games[user_id] = (state, logic)
                return state, logic
            return None, None
        return self.games[user_id]

    def _save_game(self, user_id: int, state: GameState):
        """Save game to disk"""
        try:
            save_path = os.path.join(self.save_dir, f"game_{user_id}.pkl")
            with open(save_path, 'wb') as f:
                pickle.dump(state, f)
            logger.debug(f"Game saved for user {user_id} to {save_path}")
        except Exception as e:
            logger.exception(f"Failed to save game for user {user_id}: {e}")
            raise

    def _load_game(self, user_id: int) -> Optional[GameState]:
        """Load game from disk"""
        save_path = os.path.join(self.save_dir, f"game_{user_id}.pkl")
        if not os.path.exists(save_path):
            logger.debug(f"No save file found for user {user_id}")
            return None
        try:
            with open(save_path, 'rb') as f:
                state = pickle.load(f)

            # Миграция старых сохранений: добавляем недостающие атрибуты
            if not hasattr(state, 'pending_military_office'):
                state.pending_military_office = False
                logger.info(f"Migrated save for user {user_id}: added pending_military_office attribute")

            if not hasattr(state, 'pending_exam'):
                state.pending_exam = None
                logger.info(f"Migrated save for user {user_id}: added pending_exam attribute")

            if not hasattr(state, 'pending_proposal'):
                state.pending_proposal = None
                logger.info(f"Migrated save for user {user_id}: added pending_proposal attribute")

            if not hasattr(state, 'job_offers'):
                state.job_offers = {}
                logger.info(f"Migrated save for user {user_id}: added job_offers attribute")

            if not hasattr(state, 'pending_echo_name'):
                state.pending_echo_name = False
                logger.info(f"Migrated save for user {user_id}: added pending_echo_name attribute")

            logger.debug(f"Game loaded for user {user_id} from {save_path}")
            return state
        except Exception as e:
            logger.exception(f"Error loading game for user {user_id}: {e}")
            return None

    def run(self):
        """Start the bot (с перезапуском поллинга при сбое)"""
        backoff = 5
        while True:
            try:
                logger.info("🤖 FIDO Bot started, entering polling mode...")
                self.bot.infinity_polling()
                return  # поллинг остановлен штатно
            except KeyboardInterrupt:
                logger.warning("Bot polling interrupted by user")
                raise
            except Exception as e:
                # телебот сам перезапускает поллинг при ошибках API, так что
                # сюда попадаем лишь при критическом сбое — перезапускаем
                # с растущей задержкой, чтобы не добивать API запросами
                logger.exception(f"Error in bot polling: {e}")
                logger.warning(f"Перезапуск поллинга через {backoff} c...")
                time.sleep(backoff)
                backoff = min(backoff * 2, 300)


def main():
    """Main entry point"""
    # Получаем токен из переменной окружения
    TOKEN = os.getenv('TELEGRAM_BOT_TOKEN')

    if not TOKEN:
        logger.error("❌ Error: TELEGRAM_BOT_TOKEN not set!")
        logger.error("Please create a .env file with:")
        logger.error("TELEGRAM_BOT_TOKEN=your_token_here")
        logger.error("\nOr set environment variable:")
        logger.error("export TELEGRAM_BOT_TOKEN='your_token_here'")
        return

    bot = FidoBot(TOKEN)
    bot.run()


if __name__ == '__main__':
    main()
