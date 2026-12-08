# -*- coding: utf-8 -*-
"""
Юнит-тесты для tg_net.py: ретраи транзитных ошибок Telegram API (429/5xx)
в обёртке _make_request.

telebot в тестовом окружении может быть не установлен, поэтому подставляется
фейковый telebot.apihelper с теми же исключениями (как в 4.14.0).
"""
import importlib.util
import sys
import types
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]


def _install_fake_telebot():
    """Фейковый telebot.apihelper: исключения как в 4.14.0 + скриптуемый
    _make_request (возвращает/бросает по очереди из _script)."""
    pkg = types.ModuleType("telebot")
    pkg.__path__ = []
    apihelper = types.ModuleType("telebot.apihelper")

    class ApiException(Exception):
        def __init__(self, msg, function_name, result):
            super().__init__(
                "A request to the Telegram API was unsuccessful. {0}".format(msg))
            self.function_name = function_name
            self.result = result

    class ApiHTTPException(ApiException):
        def __init__(self, function_name, result):
            super().__init__(
                "The server returned HTTP {0}".format(
                    getattr(result, "status_code", "?")),
                function_name, result)

    class ApiInvalidJSONException(ApiException):
        pass

    class ApiTelegramException(ApiException):
        def __init__(self, function_name, result, result_json):
            super().__init__(
                "Error code: {0}. Description: {1}".format(
                    result_json["error_code"], result_json["description"]),
                function_name, result)
            self.result_json = result_json
            self.error_code = result_json["error_code"]
            self.description = result_json["description"]

    apihelper.ApiException = ApiException
    apihelper.ApiHTTPException = ApiHTTPException
    apihelper.ApiInvalidJSONException = ApiInvalidJSONException
    apihelper.ApiTelegramException = ApiTelegramException
    apihelper.proxy = None
    apihelper._get_req_session = lambda reset=False: None

    apihelper._script = []   # что возвращать/бросать на каждом вызове
    apihelper._calls = []    # лог вызовов (метод, копия params)

    def _make_request(token, method_name, method="get", params=None, files=None):
        apihelper._calls.append(
            {"method": method_name, "params": dict(params) if params else params})
        # настоящий _make_request мутирует params — имитируем
        if params:
            params.pop("timeout", None)
            params.pop("long_polling_timeout", None)
        item = apihelper._script.pop(0)
        if isinstance(item, BaseException):
            raise item
        return item

    apihelper._make_request = _make_request
    pkg.apihelper = apihelper
    return pkg, apihelper


@pytest.fixture()
def tg(monkeypatch):
    """Свежий tg_net с фейковым telebot; sleep и выбор IP заглушены."""
    monkeypatch.delenv("PROXY", raising=False)
    pkg, apihelper = _install_fake_telebot()
    saved = {name: sys.modules.get(name)
             for name in ("telebot", "telebot.apihelper")}
    sys.modules["telebot"] = pkg
    sys.modules["telebot.apihelper"] = apihelper
    try:
        spec = importlib.util.spec_from_file_location(
            "tg_net_under_test", REPO_ROOT / "tg_net.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)

        sleeps = []
        mod.sleep = lambda s: sleeps.append(s)
        mod_pick_calls = []
        mod.pick_api_ip = lambda force=False: (
            mod_pick_calls.append(force) or "149.154.167.220")
        mod.install()
        mod_pick_calls.clear()  # install() при инициализации сам зовёт pick_api_ip()
        yield mod, apihelper, sleeps, mod_pick_calls
    finally:
        for name, original in saved.items():
            if original is None:
                sys.modules.pop(name, None)
            else:
                sys.modules[name] = original


def _telegram_exc(apihelper, code, description):
    return apihelper.ApiTelegramException(
        "getUpdates", None,
        {"ok": False, "error_code": code, "description": description})


class TestRetryTransientErrors:
    """Повторы транзитных ошибок API внутри make_with_repin"""

    def test_429_waits_retry_after_then_succeeds(self, tg):
        """429 'retry after 5' — ждём 5 c и повторяем"""
        mod, apihelper, sleeps, _ = tg
        apihelper._script = [
            _telegram_exc(apihelper, 429,
                          "Too Many Requests: retry after 5"),
            "RESULT",
        ]
        assert apihelper._make_request("token", "getUpdates") == "RESULT"
        assert sleeps == [5]

    def test_502_retries_with_backoff_then_succeeds(self, tg):
        """502 — экспоненциальная задержка (1 c, 2 c) и успех"""
        mod, apihelper, sleeps, _ = tg
        apihelper._script = [
            _telegram_exc(apihelper, 502, "Bad Gateway"),
            _telegram_exc(apihelper, 502, "Bad Gateway"),
            "RESULT",
        ]
        assert apihelper._make_request("token", "getUpdates") == "RESULT"
        assert sleeps == [1, 2]

    def test_5xx_exhausts_retries(self, tg):
        """Постоянный 502 — максимум API_RETRY_MAX повторов, затем raise"""
        mod, apihelper, sleeps, _ = tg
        apihelper._script = [_telegram_exc(apihelper, 502, "Bad Gateway")] * 4
        with pytest.raises(apihelper.ApiTelegramException):
            apihelper._make_request("token", "getUpdates")
        assert sleeps == [1, 2, 4]
        assert len(apihelper._calls) == 4  # 1 начальный + 3 повтора

    def test_429_exhausts_retries(self, tg):
        """Постоянный 429 — ждём retry_after каждый раз, затем raise"""
        mod, apihelper, sleeps, _ = tg
        apihelper._script = [
            _telegram_exc(apihelper, 429, "Too Many Requests: retry after 3")
        ] * 4
        with pytest.raises(apihelper.ApiTelegramException):
            apihelper._make_request("token", "getUpdates")
        assert sleeps == [3, 3, 3]

    def test_client_error_not_retried(self, tg):
        """400 — ошибка запроса, повтор бессмысленен: сразу raise"""
        mod, apihelper, sleeps, _ = tg
        apihelper._script = [
            _telegram_exc(apihelper, 400, "Bad Request: wrong parameters"),
        ]
        with pytest.raises(apihelper.ApiTelegramException):
            apihelper._make_request("token", "getUpdates")
        assert sleeps == []
        assert len(apihelper._calls) == 1

    def test_http_exception_502_retried(self, tg):
        """Не-JSON ответ 502 (HTML-заглушка посредника) — тоже ретраится"""
        mod, apihelper, sleeps, _ = tg

        class FakeResponse:
            status_code = 502
            text = "<html>Bad Gateway</html>"

        apihelper._script = [
            apihelper.ApiHTTPException("getUpdates", FakeResponse()),
            "RESULT",
        ]
        assert apihelper._make_request("token", "getUpdates") == "RESULT"
        assert sleeps == [1]

    def test_params_not_mutated_for_retry(self, tg):
        """Повтор уходит с исходными params (оригинал вырезает timeout)"""
        mod, apihelper, sleeps, _ = tg
        apihelper._script = [
            _telegram_exc(apihelper, 429, "Too Many Requests: retry after 1"),
            "RESULT",
        ]
        params = {"timeout": 20, "long_polling_timeout": 20}
        assert apihelper._make_request("token", "getUpdates",
                                       params=params) == "RESULT"
        assert "timeout" in apihelper._calls[1]["params"]
        assert "long_polling_timeout" in apihelper._calls[1]["params"]
        # вызывающая сторона не должна заметить мутацию... но настоящий
        # telebot её допускает — важно, что ПОВТОР получил свои параметры
        assert params == {"timeout": 20, "long_polling_timeout": 20}


class TestConnectionRepin:
    """Поведение при ConnectionError/Timeout (перевыбор IP)"""

    def test_connection_error_repins_and_retries(self, tg):
        mod, apihelper, sleeps, picks = tg
        import requests.exceptions
        apihelper._script = [
            requests.exceptions.ConnectionError("boom"),
            "RESULT",
        ]
        assert apihelper._make_request("token", "getUpdates") == "RESULT"
        assert picks == [True]  # принудительный перевыбор IP

    def test_connection_error_retry_once_only(self, tg):
        """Второй ConnectionError подряд — уже без перевыбора, сразу raise"""
        mod, apihelper, sleeps, picks = tg
        import requests.exceptions
        apihelper._script = [
            requests.exceptions.ConnectionError("boom1"),
            requests.exceptions.ConnectionError("boom2"),
        ]
        with pytest.raises(requests.exceptions.ConnectionError):
            apihelper._make_request("token", "getUpdates")
        assert picks == [True]
        assert len(apihelper._calls) == 2
