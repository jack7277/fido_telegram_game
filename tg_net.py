# -*- coding: utf-8 -*-
"""
Обход блокировки Telegram для FIDO-бота.

Механизм взят из рабочего проекта C:\\prj\\bot-translator-memorizer
(main.py:29-172) — тот же алгоритм, адаптированный под telebot:

Проблема: DPI провайдера отдаёт через DNS заблокированный IP для
api.telegram.org, при этом IP-блокировки неравномерны — часть адресов
живая (проверено 07.12.2026: 149.154.167.220), часть мёртвая
(149.154.166.110, 149.154.175.*, 91.108.56.*).

Решение (как в memorizer):
  1. Живой IP ищем сами: прошлый рабочий -> статический резервный список
     -> свежие адреса из DoH (dns.google / cloudflare-dns.com) -> системный DNS;
  2. Зонд = TCP + TLS (SNI=api.telegram.org) + HTTP-запрос с фейковым
     токеном; живой = любой НЕ-3xx HTTP-ответ (401/404 на фейковый токен —
     норма, 3xx = редирект на core.telegram.org, не Bot API vhost);
  3. Соединяемся с IP напрямую, но Host/SNI/сертификат остаются
     api.telegram.org (проверяются как обычно);
  4. Зондаж ограничен: PICK_COOLDOWN=300 c, две попытки на IP, ранний
     стоп на первом живом. Попытки достучаться до заблокированных адресов
     вызывают у фильтра провайдера временный «штрафной блок» диапазонов
     телеграма — начинают дропаться даже живые IP (проверено в memorizer);
  5. Если задана переменная окружения PROXY (http://... или socks5://...)
     — используем прокси телебота, пиннинг не нужен.

Инъекция в telebot (pyTelegramBotAPI):
  - apihelper._get_req_session: каждая создаваемая сессия получает
    _PinnedHTTPAdapter (пул с пиннованными соединениями);
  - apihelper._make_request: при ConnectionError/Timeout — принудительный
    перевыбор живого IP и один повтор.
"""
import os
import socket
import ssl
import threading
from time import monotonic

import requests
import requests.exceptions
import urllib3
from requests.adapters import HTTPAdapter

try:
    from loguru import logger
except ImportError:  # вне контейнера/без loguru
    import logging
    logger = logging.getLogger("tg_net")

TELEGRAM_HOST = "api.telegram.org"
PROXY = os.environ.get("PROXY")  # http://... или socks5://... — обычный прокси, если есть

# Резервный список — из memorizer. 149.154.167.220 проверен живым
# (TCP+TLS с SNI) 07.12.2026; он же используется TgWsProxy для DC2/DC4.
FALLBACK_IPS = ["149.154.167.220", "149.154.166.110", "149.154.175.100",
                "149.154.175.50", "149.154.167.51", "149.154.167.91",
                "91.108.56.130"]
DOH_URLS = ["https://dns.google/resolve", "https://cloudflare-dns.com/dns-query"]

# Текущий живой IP; подменяется при сбоях
_PIN = {"ip": None}
_LOCK = threading.Lock()


class _PinnedHTTPSConnection(urllib3.connection.HTTPSConnection):
    """Соединяется с выбранным IP, но Host и SNI остаются api.telegram.org.

    urllib3 2.x: HTTPSConnection.connect() сам оборачивает сокет из
    _new_conn() в TLS с server_hostname=self.host — поэтому достаточно
    вернуть «сырой» сокет к IP, сертификат и SNI проверятся как обычно.
    """

    def _new_conn(self):
        # при работе через прокси резолвинг на стороне прокси — пиннинг не нужен
        if PROXY or self.host != TELEGRAM_HOST or not _PIN["ip"]:
            return super()._new_conn()
        from urllib3.util import connection as _urllib3_conn
        try:
            return _urllib3_conn.create_connection(
                (_PIN["ip"], self.port),
                self.timeout,
                source_address=self.source_address,
                socket_options=self.socket_options,
            )
        except OSError as e:
            raise urllib3.exceptions.NewConnectionError(
                self, f"Failed to establish a new connection: {e}") from e


class _PinnedHTTPSPool(urllib3.HTTPSConnectionPool):
    ConnectionCls = _PinnedHTTPSConnection


class _PinnedPoolManager(urllib3.PoolManager):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.pool_classes_by_scheme = {"http": urllib3.HTTPConnectionPool,
                                       "https": _PinnedHTTPSPool}


class _PinnedHTTPAdapter(HTTPAdapter):
    def init_poolmanager(self, connections, maxsize, block=False, **pool_kwargs):
        self.poolmanager = _PinnedPoolManager(
            num_pools=connections, maxsize=maxsize, block=block, **pool_kwargs)


def _fresh_ips():
    """Актуальные адреса api.telegram.org из неотравленного DNS (DoH)
    и системного DNS (порядок — как в memorizer)."""
    ips = []
    for url in DOH_URLS:
        try:
            r = requests.get(url, params={"name": TELEGRAM_HOST, "type": "A"},
                             headers={"Accept": "application/dns-json"}, timeout=8)
            ips += [a["data"] for a in r.json().get("Answer", [])
                    if a.get("type") == 1]
        except Exception:
            pass
    try:
        ips += [ai[4][0] for ai in
                socket.getaddrinfo(TELEGRAM_HOST, 443, socket.AF_INET)]
    except OSError:
        pass
    seen, ordered = set(), []
    for ip in ips:
        if ip not in seen:
            seen.add(ip)
            ordered.append(ip)
    return ordered


def _probe_ip(ip, timeout=5):
    """TCP + TLS (SNI=домен) + запрос с фейковым токеном.
    Живой = любой HTTP-ответ Bot API (401/404 на фейковый токен — норма),
    мёртвый = таймаут или редирект (значит это не Bot API vhost)."""
    try:
        ctx = ssl.create_default_context()
        with socket.create_connection((ip, 443), timeout=timeout) as s:
            with ctx.wrap_socket(s, server_hostname=TELEGRAM_HOST) as ts:
                ts.sendall(f"GET /bot123:TEST/getMe HTTP/1.1\r\n"
                           f"Host: {TELEGRAM_HOST}\r\nConnection: close\r\n\r\n".encode())
                first_line = ts.recv(64).split(b"\r\n")[0]
        parts = first_line.split(b" ")
        # живой: HTTP-ответ не из 3xx (3xx = редирект на core.telegram.org, не Bot API)
        return (first_line.startswith(b"HTTP/") and len(parts) > 1
                and not parts[1].startswith(b"3"))
    except (OSError, ssl.SSLError):
        return False


# Зондировать IP не чаще раза в PICK_COOLDOWN: попытки достучаться до
# заблокированных адресов вызывают у фильтра провайдера временный сплошной
# блок диапазонов телеграма — начинают дропаться даже живые IP (проверено).
PICK_COOLDOWN = 300
_LAST_PICK = [0.0]

# Реестр telebot-сессий с примонтированным адаптером (для закрытия пулов
# при смене IP — как _session.close() в memorizer)
_session_registry = []


def pick_api_ip(force=False):
    """Выбирает живой IP Bot API.
    Зондирует ПОСЛЕДОВАТЕЛЬНО и останавливается на первом живом.
    Порядок: прошлый рабочий, статический резервный список, свежие адреса
    из DoH/системного DNS. Повторный зондаж — не чаще PICK_COOLDOWN.
    """
    with _LOCK:
        now = monotonic()
        if not force and now - _LAST_PICK[0] < PICK_COOLDOWN:
            return _PIN["ip"]
        _LAST_PICK[0] = now

        tried = set()

        def probe(ips):
            for ip in ips:
                if not ip or ip in tried:
                    continue
                tried.add(ip)
                # две попытки: одиночный SYN иногда дропается даже на живом IP,
                # а ложный «мёртв» запускает зондаж заблокированных и штрафной блок
                if _probe_ip(ip) or _probe_ip(ip):
                    return ip
                logger.info(f"Bot API IP {ip} — недоступен")
            return None

        ip = probe([_PIN["ip"]] + FALLBACK_IPS) or probe(_fresh_ips())
        if ip:
            if _PIN["ip"] != ip:
                logger.info(f"Bot API IP: {ip}")
                # закрыть пулы старых сессий — следующий запрос пересоздаст
                # соединение под новый IP (аналог _session.close() в memorizer)
                for s in list(_session_registry):
                    try:
                        s.close()
                    except Exception:
                        pass
            _PIN["ip"] = ip
            return ip
        logger.warning("Не найден живой IP Bot API")
        return _PIN["ip"]


def install():
    """Применить пиннинг к telebot — вызвать ДО старта поллинга (run_bot)."""
    import telebot.apihelper as apihelper

    if PROXY:
        # обычный прокси: телебот сам пошлёт его в запросы (apihelper.proxy)
        apihelper.proxy = PROXY
        logger.info("tg_net: используется PROXY из окружения, пиннинг не нужен")
        return

    orig_get = apihelper._get_req_session

    def pinned_get(reset=False):
        sess = orig_get(reset)
        if not hasattr(sess, "_tg_net_pinned"):
            sess.mount("https://", _PinnedHTTPAdapter())
            sess._tg_net_pinned = True
            _session_registry.append(sess)
        return sess

    apihelper._get_req_session = pinned_get

    orig_make = apihelper._make_request

    def make_with_repin(token, method_name, method="get", params=None, files=None):
        try:
            return orig_make(token, method_name, method=method,
                             params=params, files=files)
        except (requests.exceptions.ConnectionError,
                requests.exceptions.Timeout):
            # IP умер (или прилетел штрафной блок): перевыбор и один повтор
            if pick_api_ip(force=True):
                return orig_make(token, method_name, method=method,
                                 params=params, files=files)
            raise

    apihelper._make_request = make_with_repin

    ip = pick_api_ip()
    if ip:
        logger.info(f"tg_net: Bot API запиннен на {ip}")
    else:
        logger.warning("tg_net: живой IP не найден — работаем через обычный DNS")


if __name__ == "__main__":
    # самодиагностика: python tg_net.py
    import sys
    sys.stdout.reconfigure(encoding="utf-8")
    for ip in FALLBACK_IPS:
        alive = _probe_ip(ip)
        print(f"{ip}: {'ЖИВОЙ' if alive else 'мёртвый'}")
    print(f"DNS api.telegram.org: {_fresh_ips()}")
    print(f"Текущий пин: {_PIN['ip']}")
