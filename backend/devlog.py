# -*- coding: utf-8 -*-
"""
개발용 로그. 화면에는 보이지 않고 backend/logs/ 폴더에 종류별 · 날짜별 파일로 쌓인다 (한 줄 = JSON 하나).

  파일                        무엇이 쌓이나                                              어디서 적나
  request_날짜.log   모든 요청: 방식 · 경로 · 응답 코드 · 걸린 시간(ms)                    RequestLog (main.py 가 붙임)
  error_날짜.log     오류: DB 접속 실패, 모델 오류, 처리 못 한 예외(traceback 포함)         books_api._guard, writing_api, RequestLog
  action_날짜.log    저장 동작: 책 만들기, 글 열기, 문장 저장 · 끼워 넣기 · 순서 바꾸기, 이야기 저장   books_api
  model_날짜.log     교정 한 번의 단계별 걸린 시간(ms)과 실행 모드                         writing_api.iter_correction
  ui_날짜.log        화면 동작: 화면 이동, 주제 고르기, 표현 선택, 다시쓰기 등              화면이 POST /log/ui 로 보냄
  server_날짜.log    서버가 켜질 때의 설정 (모델 모드, DB 설정 여부 등)                     main.py
  writing_날짜.log   검사 · 교정 · 표현 추천의 요청과 결과 (★ 아이가 쓴 문장이 그대로 들어간다)   writing_api

모든 줄의 모양: {"time": 시각, "user": 사용자 번호, "label": 이름, "data": 내용}
  user 는 그 요청을 보낸 사용자의 번호(users.id)다. 별명은 적지 않는다. 사용자를 아직 모르면 null (서버 시작 기록, DB에 닿기 전의 요청).
  요청이 들어오면 RequestLog 가 user_lookup(scope) 으로 사용자를 알아내고, 그 요청 안에서 적는 모든 로그에 같은 번호가 붙는다.
  사용자 번호는 DB 를 쓰는 /api 요청에서 서버가 토큰으로 직접 찾는다 (set_user). 이때 '토큰 해시 → 번호'를 서버 메모리에 기억해 두고(remember),
  DB 를 쓰지 않는 /validate · /correct · /suggest · /question · /log/ui 요청은 같은 토큰이면 그 번호를 붙인다 (main.py 의 user_lookup, 2026-11-30).
    · 번호는 서버가 찾은 것이라 화면이 바꿔 보낼 수 없다 (화면은 번호를 보내지 않는다)
    · 토큰이 바뀌면(새 별명) 해시가 달라 저절로 새 번호를 따라간다. 401(맞는 사용자 없음)이 나면 그 토큰의 기억을 지운다
    · 기억은 최대 MAX_KNOWN 개. 서버를 다시 켠 직후에는 그 토큰의 첫 /api 요청 전까지 null 일 수 있다

글 내용(문장)은 writing 파일에만 들어간다. 나머지 파일에는 번호와 개수만 적는다.
logs/ 는 .gitignore 에 있어 깃에 올라가지 않는다. 오래된 파일은 자동으로 지우지 않으니 필요할 때 직접 지운다.

설정 (환경변수 또는 backend/.env)
  DEV_LOG=0      로그를 전부 끈다 (기본 1)
  LOG_DIR=경로   로그 폴더를 바꾼다 (기본 backend/logs)
"""
import contextvars
import json
from collections import OrderedDict
import os
import threading
import time
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
CHANNELS = ("request", "error", "action", "model", "ui", "server", "writing")
MAX_UI_EVENT = 40          # 화면이 보내는 동작 이름 최대 글자 수
MAX_UI_DATA = 2000         # 화면이 보내는 덧붙임 자료 최대 글자 수 (JSON 으로 바꾼 길이)
_lock = threading.Lock()
MAX_KNOWN = 1000           # 기억해 두는 '토큰 해시 → 사용자 번호' 최대 개수 (넘으면 가장 오래 안 쓴 것부터 버린다)
_known = OrderedDict()     # 토큰 해시 → 사용자 번호 (서버 메모리. 다시 켜면 비어 있다)
_known_lock = threading.Lock()

# 지금 처리 중인 요청의 사용자. 요청마다 새 상자({"user": 번호})를 만들어 두고, 그 요청 안의 코드가 같은 상자를 본다
# (상자를 쓰는 이유: 요청 처리 도중 다른 스레드에서 사용자를 알아내도 같은 요청의 로그에 반영되게 하려고).
_request = contextvars.ContextVar("devlog_request", default=None)


def user_lookup(scope):
    """요청(scope) → 사용자 번호. 기본은 '모름'. main.py 가 실제 함수로 바꿔 끼운다 (토큰 해시로 remembered 를 찾는다)."""
    return None


def token_key(scope):
    """요청(scope) → 토큰 해시 (기억의 열쇠). 기본은 '없음'. main.py 가 auth 의 함수로 바꿔 끼운다."""
    return None


def remember(key, user_id) -> None:
    """토큰 해시 → 사용자 번호를 기억한다 (set_user 가 부른다)."""
    if not key or user_id is None:
        return
    with _known_lock:
        _known[key] = user_id
        _known.move_to_end(key)
        while len(_known) > MAX_KNOWN:
            _known.popitem(last=False)


def remembered(key):
    """기억해 둔 사용자 번호. 모르면 None."""
    if not key:
        return None
    with _known_lock:
        uid = _known.get(key)
        if uid is not None:
            _known.move_to_end(key)
        return uid


def forget(key) -> None:
    """그 토큰의 기억을 지운다 (401 이 났을 때)."""
    if key:
        with _known_lock:
            _known.pop(key, None)


def set_user(user_id) -> None:
    """지금 요청의 사용자를 알려 준다 (예: books_api 가 사용자를 알아낸 직후). 요청 밖에서 부르면 아무 일도 없다."""
    box = _request.get()
    if box is not None and user_id is not None:
        box["user"] = user_id
        remember(box.get("key"), user_id)              # 같은 토큰의 다른 요청(교정 · 화면 기록 등)에도 붙도록 기억한다


def current_user():
    box = _request.get()
    return box.get("user") if box else None


def enabled() -> bool:
    return os.environ.get("DEV_LOG", "1") == "1"


def log_dir() -> str:
    return os.environ.get("LOG_DIR") or os.path.join(HERE, "logs")


def write(channel: str, label: str, data=None) -> None:
    """channel 파일에 한 줄 적는다. 로그를 못 써도 서비스는 계속되어야 하므로 오류는 삼킨다."""
    if not enabled() or channel not in CHANNELS:
        return
    now = time.time()
    line = json.dumps({"time": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(now)) + ".%03d" % (now % 1 * 1000),
                       "user": current_user(), "label": label, "data": data}, ensure_ascii=False, default=str)
    try:
        with _lock:
            os.makedirs(log_dir(), exist_ok=True)
            with open(os.path.join(log_dir(), f"{channel}_{time.strftime('%Y%m%d', time.localtime(now))}.log"), "a", encoding="utf-8") as f:
                f.write(line + "\n")
    except OSError:
        pass


def error(where: str, exc: BaseException, data=None) -> None:
    """오류를 error 파일에 적는다. where 는 어디서 났는지 (예: "db", "correct", "request")."""
    write("error", where, {"type": type(exc).__name__, "message": str(exc), "info": data,
                           "traceback": "".join(traceback.format_exception(type(exc), exc, exc.__traceback__))[-4000:]})


def handle_ui(payload) -> dict:
    """화면이 보낸 동작 하나를 ui 파일에 적는다. payload: {"event": "topic_pick", "sid": "화면을 연 번호", "page": "write", "data": {...}}
    아무나 보낼 수 있는 주소라서 길이를 자른다. 문장 내용은 화면이 보내지 않는다."""
    p = payload if isinstance(payload, dict) else {}
    event = str(p.get("event") or "")[:MAX_UI_EVENT]
    if not event:
        return {"ok": False}
    data = p.get("data")
    try:
        if len(json.dumps(data, ensure_ascii=False, default=str)) > MAX_UI_DATA:
            data = {"cut": True}
    except (TypeError, ValueError):
        data = None
    write("ui", event, {"sid": str(p.get("sid") or "")[:40], "page": str(p.get("page") or "")[:20], "data": data})
    return {"ok": True}


class RequestLog:
    """모든 요청을 request 파일에 적는 미들웨어 (main.py: app.add_middleware(RequestLog)).
    경로와 응답 코드, 걸린 시간만 적는다 (요청 본문은 적지 않는다). 처리 못 한 예외는 error 파일에도 남긴다."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope.get("type") != "http":
            await self.app(scope, receive, send)
            return
        start, seen = time.perf_counter(), {"status": None}
        try:
            key = token_key(scope)
            who = user_lookup(scope)
        except Exception:                                  # 사용자를 못 알아내도 요청은 그대로 처리한다
            key, who = None, None
        token = _request.set({"user": who, "key": key})    # 이 요청 안에서 적는 모든 로그에 이 사용자가 붙는다

        async def send_and_note(message):
            if message.get("type") == "http.response.start":
                seen["status"] = message.get("status")
            await send(message)

        info = {"method": scope.get("method"), "path": scope.get("path"),
                "query": (scope.get("query_string") or b"").decode("utf-8", "replace")[:300]}
        try:
            await self.app(scope, receive, send_and_note)
        except Exception as e:
            seen["status"] = seen["status"] or 500
            error("request", e, info)
            raise
        finally:
            write("request", f"{info['method']} {info['path']}", {**info, "status": seen["status"], "ms": round((time.perf_counter() - start) * 1000, 1)})
            if seen["status"] == 401:                      # 맞는 사용자가 없는 토큰 → 기억을 지운다
                forget(key)
            _request.reset(token)


try:
    from fastapi import APIRouter, Body
except ImportError:                                        # fastapi 가 없어도 위의 함수들은 쓸 수 있다
    router = None
else:
    router = APIRouter()

    @router.post("/log/ui", include_in_schema=False)       # 화면 동작 기록 (화면이 결과를 기다리지 않고 보낸다)
    def log_ui(body: dict = Body(...)):
        return handle_ui(body)
