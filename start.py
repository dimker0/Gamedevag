#!/usr/bin/env python3
"""Единая точка запуска game-agent.

  python start.py            веб-интерфейс (по умолчанию)
  python start.py --web      то же самое
  python start.py --cli      консольный режим
  python start.py --check    проверить окружение и выйти

При первом запуске создаёт .venv, ставит библиотеки и .env. Установка повторяется только
если requirements.txt изменился. Веб-сервер запускается внутри .venv, где есть Flask.
"""
import os
import re
import shutil
import subprocess
import sys
import venv
from pathlib import Path

ROOT = Path(__file__).resolve().parent
VENV = ROOT / ".venv"
REQ = ROOT / "requirements.txt"
ENV = ROOT / ".env"
ENV_EXAMPLE = ROOT / ".env.example"
STAMP = VENV / ".deps_ok"
MIN_PY = (3, 9)
API_KEY_HELP = """Как задать ключ (один раз):
  Windows, затем откройте НОВОЕ окно терминала:
      setx LLM_API_KEY ваш_ключ
  Linux или macOS: добавьте строку в ~/.profile, затем откройте новый сеанс:
      export LLM_API_KEY=ваш_ключ
Ключ нужен только облачной модели (DeepSeek). Для Ollama и LM Studio ключ не требуется."""
INNER_WEB = "--inner-web"  # внутренний флаг: процесс уже работает в .venv
INNER_CLI = "--inner-cli"


def say(msg: str) -> None:
    print(f"[game-agent] {msg}", flush=True)


def venv_python() -> Path:
    return VENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def in_venv() -> bool:
    try:
        return Path(sys.prefix).resolve() == VENV.resolve()
    except OSError:
        return False


def check_python() -> None:
    if sys.version_info < MIN_PY:
        sys.exit(f"Нужен Python {MIN_PY[0]}.{MIN_PY[1]} или новее, у вас {sys.version.split()[0]}. "
                 "Установите с python.org и отметьте «Add python.exe to PATH».")


def configure_local_model() -> None:
    """Без сетевых проверок: запуск не ждёт Ollama и LM Studio. Поиск локальной модели
    выполняется в фоне веб-сервером (или агентом в консольном режиме) и печатает результат."""
    env_text = ENV.read_text(encoding="utf-8", errors="replace") if ENV.exists() else ""
    if os.environ.get("LLM_BASE_URL") or re.search(r"^\s*LLM_BASE_URL\s*=", env_text, re.M):
        say(".env задаёт адрес модели: автоопределение не нужно.")
    else:
        say("автоопределение локальной модели запустится в фоне вместе с агентом.")


def check_api_key() -> None:
    """Ключ хранится в переменной окружения или вводится в веб-интерфейсе. В .env его быть не должно."""
    env_text = ENV.read_text(encoding="utf-8", errors="replace") if ENV.exists() else ""
    if re.search(r"^\s*LLM_API_KEY\s*=", env_text, re.M):
        say("ВНИМАНИЕ: LLM_API_KEY найден в .env и будет проигнорирован. Перенесите ключ в переменную окружения или введите его в ⚙️ Настройках.")


def ensure_venv() -> None:
    if not venv_python().exists():
        say("создаю окружение .venv (один раз)…")
        venv.create(VENV, with_pip=True)


def ensure_deps() -> None:
    if STAMP.exists() and STAMP.stat().st_mtime >= REQ.stat().st_mtime:
        return
    say("устанавливаю библиотеки (первый раз может занять несколько минут)…")
    r = subprocess.run([str(venv_python()), "-m", "pip", "install", "-q", "-r", str(REQ)])
    if r.returncode != 0:
        sys.exit("Не удалось установить библиотеки. Проверьте интернет и запустите ещё раз.")
    STAMP.write_text("ok", encoding="utf-8")


def ensure_env() -> None:
    if not ENV.exists() and ENV_EXAMPLE.exists():
        shutil.copy(ENV_EXAMPLE, ENV)
        say("создан файл .env. Укажите в нём модель: Ollama, LM Studio или DeepSeek (ключ).")


def check() -> None:
    say(f"Python {sys.version.split()[0]}: OK")
    say(f"окружение .venv: {'есть' if venv_python().exists() else 'нет (создастся при запуске)'}")
    say(f"библиотеки: {'установлены' if STAMP.exists() else 'не установлены (поставятся при запуске)'}")
    say(f"файл .env: {'есть' if ENV.exists() else 'нет (создастся при запуске)'}")


def banner(info: dict) -> None:
    print("✅ Веб-интерфейс запущен!", flush=True)
    print(f"🔒 PIN-код: {info['pin']}", flush=True)
    print(f"🌍 Локально: {info['local']}", flush=True)
    print(f"🌍 В сети Wi-Fi: {info['lan']}", flush=True)
    if info["tunnel"]:
        print(f"🌍 Туннель: {info['tunnel']}", flush=True)
    else:
        print("🌍 Туннель: недоступен (с телефона открывайте адрес Wi-Fi)", flush=True)


def run_web_inside_venv() -> int:
    from web import server  # импорт возможен только в .venv
    try:
        server.serve(on_ready=banner)
    except KeyboardInterrupt:
        pass
    return 0


def run_child(args) -> int:
    try:
        return subprocess.call([str(venv_python()), str(ROOT / "start.py"), *args])
    except KeyboardInterrupt:
        return 0


def main() -> int:
    if sys.platform == "win32":
        try:  # эмодзи в консоли Windows
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass
    args = sys.argv[1:]
    if INNER_WEB in args:
        return run_web_inside_venv()
    if INNER_CLI in args:
        return _cli()

    check_python()
    configure_local_model()
    check_api_key()
    if "--check" in args:
        check()
        return 0
    ensure_venv()
    ensure_deps()
    ensure_env()

    if "--cli" in args:
        return run_child([INNER_CLI])
    say("запускаю веб-интерфейс. Остановить: Ctrl+C.")
    return run_child([INNER_WEB])


def _cli() -> int:
    import runpy
    runpy.run_path(str(ROOT / "core" / "agent.py"), run_name="__main__")
    return 0


if __name__ == "__main__":
    sys.exit(main())
