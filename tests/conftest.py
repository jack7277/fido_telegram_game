"""
Общие фикстуры для тестов
"""
import pytest
import os
import sys
import tempfile
import shutil
from datetime import datetime

# Добавляем корневую директорию в путь для импорта модулей
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from models import Date, Person, GameState, BBS, Echo
from game_logic import GameLogic


@pytest.fixture
def temp_dir():
    """Временная директория для тестов"""
    tmp = tempfile.mkdtemp()
    yield tmp
    shutil.rmtree(tmp)


@pytest.fixture
def sample_date():
    """Создать тестовую дату"""
    return Date(1, 1, 1997)


@pytest.fixture
def sample_person():
    """Создать тестового персонажа"""
    person = Person()
    person.name = "Test Player"
    person.money = 1000
    person.skill = [0, 30, 30, 30]  # Базовые навыки
    return person


@pytest.fixture
def sample_game_state():
    """Создать тестовое состояние игры"""
    state = GameState()
    state.D = Date(1, 1, 1997)
    state.SD = Date(1, 1, 1997)
    state.City = 0  # Москва
    state.Stable = 0  # Нестабильная страна
    state.player = Person()
    state.player.money = 500
    state.player.skill = [0, 30, 30, 30]
    state.init_echoes()
    state.init_bbses()
    return state


@pytest.fixture
def sample_game_logic(sample_game_state):
    """Создать тестовый объект игровой логики"""
    return GameLogic(sample_game_state)


@pytest.fixture
def sample_bbs():
    """Создать тестовый BBS"""
    bbs = BBS("Test BBS", 0)
    bbs.soft = 10000
    bbs.modem = 3
    bbs.down = 0
    bbs.mxtime = 30
    bbs.time = 30
    return bbs


@pytest.fixture
def mock_random(monkeypatch):
    """Фикстура для контроля случайности"""
    import random

    class MockRandom:
        def __init__(self):
            self.values = []
            self.index = 0

        def set_values(self, values):
            self.values = values
            self.index = 0

        def randint(self, a, b):
            if not self.values:
                return random.randint(a, b)
            val = self.values[self.index % len(self.values)]
            self.index += 1
            return val

        def choice(self, seq):
            if not self.values:
                return random.choice(seq)
            idx = self.values[self.index % len(self.values)]
            self.index += 1
            return seq[idx % len(seq)]

    mock = MockRandom()
    monkeypatch.setattr('random.randint', mock.randint)
    monkeypatch.setattr('random.choice', mock.choice)
    return mock
