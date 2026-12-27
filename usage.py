"""Read only subscription limits. Never persist CLI output or conversation data."""

import datetime as dt
import json
import math
import os
import re
import select
import shutil
import subprocess as sp
import sys
import tempfile
import time
from pathlib import Path
from fcntl import flock, LOCK_EX
from os import open as open_dir, close as close_dir, O_RDONLY
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bridge import export_pools, import_pools

HOME = Path.home()
DATA = HOME / "Library/Application Support/AI Quota"
NAMES = ("codex", "claude", "gemini", "agy", "fable", "duet")
ROOT = Path(__file__).resolve().parent
HOST = "org.aiquota.mac.gemini"
HOST_FILE = (
    HOME / "Library/Application Support/Google/Chrome/NativeMessagingHosts" / (HOST + ".json")
)
EXTENSION = DATA / "GeminiUsage"


def timezone():
    try:
        name = os.environ.get("TZ") or str(Path("/etc/localtime").resolve()).split("/zoneinfo/")[-1]
        return ZoneInfo(name)
    except (ValueError, KeyError, OSError):
        return ZoneInfo("UTC")


ZONE = timezone()
ENV = dict(os.environ, TZ=ZONE.key)
ENV["PATH"] = ":".join(
    (
        str(HOME / ".local/bin"),
        str(HOME / ".npm-global/bin"),
        "/opt/homebrew/bin",
        "/usr/local/bin",
        "/usr/bin",
        "/bin",
        ENV.get("PATH", ""),
    )
)
# Subscription readers never ask for API keys.
for key in ("ANTHROPIC_API_KEY", "OPENAI_API_KEY", "GEMINI_API_KEY", "GOOGLE_API_KEY"):
    ENV.pop(key, None)


def find_tool(name):
    paths = []
    if name == "codex":
        for base in (Path("/Applications"), HOME / "Applications"):
            for app in ("ChatGPT.app", "Codex.app"):
                paths.extend(
                    [
                        base
                        / app
                        / "Contents/Resources/codex-cli/CodexCLI.app/Contents/MacOS/codex",
                        base / app / "Contents/Resources/codex",
                    ]
                )
    return next(
        (str(p) for p in paths if p.is_file() and os.access(p, os.X_OK)),
        shutil.which(name, path=ENV["PATH"]),
    )


def settings():
    try:
        cur = json.loads((DATA / "settings.json").read_text())
        if isinstance(cur, dict) and isinstance(cur.get("enabled"), list):
            cur["enabled"] = [k for k in NAMES[:4] if k in cur["enabled"]]
            return cur
    except (OSError, ValueError):
        pass
    # Only explicit refresh clicks run providers. Browser/Claude require setup first.
    return {"enabled": [n for n in ("codex", "agy") if find_tool(n)]}


def set_settings(options):
    DATA.mkdir(parents=True, exist_ok=True, mode=0o700)
    (DATA / "settings.json").write_text(json.dumps(options, indent=2))


def prepare_chrome():
    """Register this local receiver only when the user opts in. No browser preferences."""
    import base64
    import hashlib

    folder = ROOT / "GeminiUsage"
    key = base64.b64decode(json.loads((folder / "manifest.json").read_text())["key"])
    extension_id = "".join(chr(97 + int(h, 16)) for h in hashlib.sha256(key).hexdigest()[:32])
    executable = ROOT.parent / "MacOS/AIQuota"
    if not executable.is_file() or "/AppTranslocation/" in str(executable):
        raise ValueError("Move AI Quota into Applications before setup")
    shutil.copytree(folder, EXTENSION, dirs_exist_ok=True)
    config = dict(
        name=HOST,
        description="AI Quota – Gemini",
        path=str(executable),
        type="stdio",
        allowed_origins=["chrome-extension://" + extension_id + "/"],
    )
    HOST_FILE.parent.mkdir(parents=True, exist_ok=True)
    HOST_FILE.write_text(json.dumps(config))
    return EXTENSION


def valid(x, cap=100):
    return type(x) in (int, float) and math.isfinite(x) and 0 <= x <= cap


def read(name):
    try:
        data = json.loads((DATA / (name + ".json")).read_text())
        if not isinstance(data, dict) or not valid(data.get("asof"), time.time() + 60):
            return {}
        for field in ("short", "week"):
            v = data.get(field)
            if v is not None and (
                not isinstance(v, list)
                or len(v) != 2
                or not valid(v[0])
                or not valid(v[1], data["asof"] + 9 * 86400)
            ):
                return {}
        return data
    except (OSError, ValueError, TypeError):
        return {}


def save(name, short, week, when=None, request=None, *, started=None, undated=False):
    """Order readings by observation time, with a separate request-start guard."""
    if name not in NAMES:
        raise ValueError("source")
    # Capture the local read before waiting for another writer. An import
    # supplies its own observation time and never inherits the arrival time.
    observed = time.time() if when is None else when
    if short is None and week is None:
        raise ValueError("missing")
    DATA.mkdir(exist_ok=True, parents=True, mode=0o700)
    # The refresh worker and an import can run in separate processes.
    # Lock the stable directory, not the file that os.replace swaps out.
    directory = open_dir(DATA, O_RDONLY)
    try:
        flock(directory, LOCK_EX)
        now = time.time()
        if not valid(observed, now) or observed <= 0 or now - observed > 900:
            raise ValueError("expired or future sample")
        if started is not None and not (0 < started <= observed):
            raise ValueError("request time")
        for row, seconds in ((short, 6 * 3600), (week, 8 * 86400)):
            if row is not None and not (
                len(row) == 2 and valid(row[0]) and now < row[1] <= observed + seconds
            ):
                raise ValueError("bad limits")
        latest = read(name)
        if latest:
            # Legacy arrivals can block in-flight work, but cannot establish
            # a sample time against an explicitly dated import.
            if undated or (started is not None and latest["asof"] >= started):
                return False
            if not latest.get("undated") and latest["asof"] >= observed:
                return False
        record = dict(asof=observed, short=short, week=week)
        if undated:
            # Compatibility only for the very first reading. Its age is unknown.
            record["undated"] = True
        if request:
            record["request"] = request
        with tempfile.NamedTemporaryFile(mode="w", dir=DATA, delete=False) as f:
            json.dump(record, f, allow_nan=False)
        os.replace(f.name, DATA / (name + ".json"))
        return True
    finally:
        close_dir(directory)


def shown(data, field, now):
    r = data.get(field)
    if not r:
        return None, "missing"
    if r[1] <= now:
        return None, "expired"
    if now - data["asof"] >= 10800:
        return None, "old"
    if data.get("undated"):
        return r[0], "stale"
    return r[0], ("stale" if now - data["asof"] > 900 else "fresh")


def ingest(arg):
    # SOURCE@sample_unix_seconds=SHORT,WEEK. Each endpoint has its own timestamp.
    source, values = arg.split("=")
    name, sep, stamp = source.partition("@")
    if sep and not re.fullmatch(r"[0-9]{10}(?:[.][0-9]{1,6})?", stamp):
        raise ValueError("expected Unix seconds")
    observed = float(stamp) if sep else time.time()
    local = dt.datetime.fromtimestamp(observed, ZONE)

    def decode(value):
        if value == "-":
            return None
        pct, reset = value.split("@")
        if not re.fullmatch(r"[0-9]{8}(?:[0-9]{2})?", reset):
            raise ValueError("MMDDhhmm[ss]")
        year = local.year + int(reset.startswith("01") and local.month == 12)
        end = dt.datetime.strptime(str(year) + reset.ljust(10, "0"), "%Y%m%d%H%M%S")
        return [float(pct), int(end.replace(tzinfo=ZONE).timestamp())]

    a, b = values.split(",")
    return save(name, decode(a), decode(b), when=observed, undated=not sep)


def official(source, data, *, started=None):
    observed = time.time()
    # Read only the labelled windows, never infer their order or store raw results.
    points = {}
    if source == "codex":
        group = data["rateLimitsByLimitId"]["codex"]
        for key in ("primary", "secondary"):
            item = group.get(key)
            if not item:
                continue
            window = {300: "5h", 10080: "weekly"}[item["windowDurationMins"]]
            used = item["usedPercent"]
            if window in points or not valid(used) or not valid(item["resetsAt"], 253402300799):
                raise ValueError("ambiguous Codex window")
            points[window] = [100 - used, item["resetsAt"]]
    elif source == "agy":
        if data.get("status", "SUCCESS") != "SUCCESS":
            raise ValueError("Antigravity unavailable")
        (group,) = [g for g in data["command"]["data"]["groups"] if g["name"] == "Gemini Models"]
        for item in group["buckets"]:
            if item.get("disabled"):
                continue
            k = item["window"]
            left = item["remaining_fraction"]
            if k in points or k not in ("5h", "weekly") or not valid(left, 1):
                raise ValueError("ambiguous Antigravity window")
            stamp = item["reset_time"]
            if isinstance(stamp, str):
                stamp = dt.datetime.fromisoformat(stamp.replace("Z", "+00:00"))
                if stamp.tzinfo is None:
                    raise ValueError("timezone")
                stamp = stamp.timestamp()
            if not valid(stamp, 253402300799):
                raise ValueError("time")
            points[k] = [round(100 * left, 8), int(stamp)]
    if not save(source, points.get("5h"), points.get("weekly"), when=observed, started=started):
        raise ValueError("superseded")


def gemini_points(record, now):
    """Gemini Apps reports used percentages, in local time. Reject ambiguous rows."""
    if not isinstance(record, dict) or set(record) != {"short", "week", "zone"}:
        raise ValueError("fields")
    zone = ZoneInfo(record["zone"])
    now = now.astimezone(zone)

    def point(key):
        used, stamp = record[key]
        if not valid(used):
            raise ValueError("percentage")
        parts = re.fullmatch(r"(?:(\d{1,2})月(\d{1,2})日)?(\d{1,2}):(\d{2})", stamp)
        if not parts:
            raise ValueError("reset time")
        month, day, hour, minute = parts.groups()
        if month:
            year = now.year + int(now.month == 12 and int(month) == 1)
            date = dt.date(year, int(month), int(day))
        elif key == "short":
            date = now.date()
        else:
            raise ValueError("weekly date")
        end = dt.datetime.combine(date, dt.time(int(hour), int(minute)), zone)
        if not month and end <= now:
            end += dt.timedelta(days=1)
        seconds = end.timestamp() - now.timestamp()
        if not 0 < seconds <= (18060 if key == "short" else 7 * 86400 + 3660):
            raise ValueError("reset outside window")
        return [100 - used, int(end.timestamp())]

    return point("short"), point("week")


def finish(p):
    try:
        p.wait(1.4)
    except sp.TimeoutExpired:
        p.terminate()
        try:
            p.wait(2)
        except sp.TimeoutExpired:
            p.kill()
            p.wait()


def codex():
    # Initialize only, no thread, workspace or model call.
    p = sp.Popen(
        [find_tool("codex"), "app-server"],
        stdin=sp.PIPE,
        stdout=sp.PIPE,
        stderr=sp.DEVNULL,
        cwd="/tmp",
        env=ENV,
        bufsize=0,
    )

    def send(obj):
        p.stdin.write(json.dumps(obj).encode() + b"\n")

    try:
        send(
            dict(
                id=0,
                method="initialize",
                params={"clientInfo": {"name": "ai_quota_desktop", "version": "1.0"}},
            )
        )
        started = None
        until = time.monotonic() + 12
        buf = b""
        while time.monotonic() < until:
            if not select.select([p.stdout], [], [], 0.35)[0]:
                continue
            part = os.read(p.stdout.fileno(), 65536)
            if not part:
                break
            buf += part
            while b"\n" in buf:
                line, buf = buf.split(b"\n", 1)
                msg = json.loads(line)
                if msg.get("id") == 0 and "result" in msg:
                    send(dict(method="initialized", params={}))
                    started = time.time()
                    send(dict(id=1, method="account/rateLimits/read", params={}))
                if msg.get("id") == 1 and started is not None:
                    official("codex", msg["result"], started=started)
                    return
        raise TimeoutError()
    finally:
        p.stdin.close()
        finish(p)
        p.stdout.close()


def agy():
    started = time.time()
    out = sp.run(
        [find_tool("agy"), "usage", "--json"],
        capture_output=True,
        check=True,
        cwd="/tmp",
        env=ENV,
        timeout=16,
    )
    official("agy", json.loads(out.stdout), started=started)


def clean(text):
    text = re.sub(r"\x1b\].*?(?:\x07|\x1b\\)", "", text, flags=re.S)
    text = re.sub(r"\x1b\[[0-9;?<>:]*[ -/]*[@-~]", "", text)
    return re.sub(r"[^a-z0-9%:(),/]", "", text.lower())


def extract(text):
    t = clean(text)
    # Ink can redraw one section twice when it replaces cached data.
    # Only accept percentages directly attached to a named scope.
    pairs = []
    zone = r"\(" + re.escape(clean(ZONE.key)) + r"\)"
    for label in ("currentsession", "allmodels", "fable"):
        matches = re.findall(label + r"\)?(?:2x)?(\d{1,3})%usedre(?:se)?ts([a-z0-9,:]+)" + zone, t)
        # During a partial redraw the two unchanged t's in "resets … at"
        # can be skipped. Accept only a full match to the separately read
        # weekly timestamp, with an explicit Fable percentage and timezone.
        if label == "fable" and not matches and "at" in pairs[1][1]:
            week = pairs[1][1]
            partial = re.findall(
                r"fable\)?(\d{1,3})%usedreses" + re.escape(week.replace("at", "a", 1)) + zone, t
            )
            if len(partial) == 1:
                matches = [(partial[0], week)]
        if not matches:
            if label == "fable":
                break
            return None
        pairs.append(matches[-1])
    now = dt.datetime.now(ZONE)

    def parse(used, stamp):
        if not valid(int(used)):
            raise ValueError("usage")
        if "at" in stamp:
            date, clock = stamp.split("at", 1)
            if "," not in date:
                date += "," + str(now.year + int(date.startswith("jan") and now.month == 12))
            day = dt.datetime.strptime(date, "%b%d,%Y").date()
        else:
            clock = stamp
            day = now.date()
        tm = dt.datetime.strptime(clock.upper(), "%I:%M%p" if ":" in clock else "%I%p").time()
        end = dt.datetime.combine(day, tm, ZONE)
        if "at" not in stamp and end <= now:
            end += dt.timedelta(days=1)
        return [100 - int(used), int(end.timestamp())]

    if "at" in pairs[0][1] or not all("at" in x[1] for x in pairs[1:]):
        return None
    return [parse(*v) for v in pairs]


def claude():
    # Interactive local /usage only. Do not accept prompts or transmit project input.
    import fcntl
    import pty
    import struct
    import termios

    trusted = settings().get("claude_folder")
    if not trusted or not Path(trusted).is_dir():
        raise ValueError("Select a trusted folder")
    a, b = pty.openpty()
    fcntl.ioctl(b, termios.TIOCSWINSZ, struct.pack("HHHH", 48, 140, 0, 0))
    try:
        p = sp.Popen(
            [
                find_tool("claude"),
                "--safe-mode",
                "--strict-mcp-config",
                "--tools",
                "",
                "--no-chrome",
            ],
            stdin=b,
            stdout=b,
            stderr=b,
            env=dict(ENV, TERM="xterm-256color", LANG="en_US.UTF-8"),
            cwd=trusted,
            start_new_session=True,
        )
    except Exception:
        os.close(a)
        raise
    finally:
        os.close(b)
    try:
        start = time.monotonic()
        sent = False
        buf = b""
        loaded = None
        while time.monotonic() - start < 19 and p.poll() is None:
            if select.select([a], [], [], 0.2)[0]:
                d = os.read(a, 65536)
                if not d:
                    break
                buf = (buf + d)[-250000:]
            t = buf.decode("utf-8", "ignore")
            if re.search(
                r"trustthis|trustthefiles|loginto|signinto|selectatheme|securityguide|doyoutrust",
                clean(t),
            ):
                raise ValueError("not ready")
            if (
                not sent
                and time.monotonic() - start > 2.5
                and any(
                    x in clean(t)
                    for x in (
                        "claudecode",
                        "shortcuts",
                        "welcomeback",
                        "forhelp",
                        "bypasspermissions",
                    )
                )
            ):
                started = time.time()
                os.write(a, b"/usage\r")
                sent = True
                buf = b""
                continue
            if sent:
                got = extract(t)
                if got:
                    if loaded is None:
                        loaded = time.monotonic()
                    if time.monotonic() - loaded > 0.95:
                        observed = time.time()
                        saved = save("claude", got[0], got[1], when=observed, started=started)
                        if len(got) > 2:
                            save("fable", None, got[2], when=observed, started=started)
                        if not saved:
                            raise ValueError("superseded")
                        return
        raise TimeoutError("not ready")
    finally:
        if p.poll() is None:
            try:
                for key in (b"\x1b", b"\x03", b"\x03"):
                    if p.poll() is not None:
                        break
                    os.write(a, key)
                    time.sleep(0.25)
            except OSError:
                pass
        finish(p)
        os.close(a)


def gemini():
    # Only a user click invokes this path. A regular sync has no request ID.
    if not HOST_FILE.is_file() or not (EXTENSION / "manifest.json").is_file():
        raise ValueError("Connect Gemini in Settings")
    request = str(time.time_ns() // 1000000)
    url = "https://gemini.google.com/usage#aiquota-mac-" + request
    sp.run(["/usr/bin/open", "-g", "-b", "com.google.Chrome", url], check=True, timeout=4)
    until = time.monotonic() + 22
    while time.monotonic() < until:
        if read("gemini").get("request") == request:
            return
        time.sleep(0.25)
    raise TimeoutError("Gemini page or extension unavailable")


def chrome_reply():
    """Chrome native messaging: receive one bounded reading and acknowledge it."""
    import struct

    ok = False
    try:
        (size,) = struct.unpack("=I", sys.stdin.buffer.read(4))
        if not 0 < size <= 1024:
            raise ValueError("length")
        message = json.loads(sys.stdin.buffer.read(size))
        req = message["request"]
        if not re.fullmatch(r"\d{13}", req) or abs(time.time() - int(req) / 1000) > 25:
            raise ValueError("expired")
        now = dt.datetime.now(ZONE)
        short, week = gemini_points(message["result"], now)
        saved = save("gemini", short, week, when=now.timestamp(),
                     request=req, started=int(req) / 1000)
        ok = saved and read("gemini").get("request") == req
    except (AttributeError, TypeError, ValueError, KeyError, OverflowError, OSError, struct.error):
        pass
    receipt = json.dumps({"ok": ok}).encode()
    sys.stdout.buffer.write(struct.pack("=I", len(receipt)) + receipt)
    sys.stdout.buffer.flush()


def export_snapshot():
    records = {name: read(name) for name in NAMES}
    return export_pools({n: r for n, r in records.items() if not r.get("undated")}, time.time())


def accept_snapshot(packet):
    records = import_pools(packet, time.time())
    count = 0
    for name, record in records.items():
        try:
            count += save(name, record["short"], record["week"], when=record["asof"])
        except ValueError:
            # A previously valid source may have expired while waiting to write.
            continue
    return count


def cli(args):
    if args and args[0].startswith("chrome-extension://"):
        chrome_reply()
        return 0
    if args == ["--export"]:
        print(json.dumps(export_snapshot(), indent=2, allow_nan=False))
        return 0
    if args == ["--import"]:
        try:
            count = accept_snapshot(json.load(sys.stdin))
            print(json.dumps({"updated": count}))
            return 0 if count else 2
        except (ValueError, TypeError, OSError, OverflowError):
            print("Invalid, ambiguous or stale pools", file=sys.stderr)
            return 2
    if args == ["--help"] or not args:
        print(
            "ai-quota --export | --import < snapshot.json | --refresh | codex | claude | agy | gemini"
        )
        return 0
    if args == ["--refresh"]:
        args = settings().get("enabled", [])
        if not args:
            print("No readers enabled", file=sys.stderr)
            return 2
    failed = False
    for item in args:
        try:
            if item in NAMES[:4]:
                globals()[item]()
            elif "=" in item:
                if not ingest(item):
                    failed = True
            else:
                raise ValueError("unknown source")
        except Exception as ex:
            failed = True
            print(item if item in NAMES[:4] else "input", type(ex).__name__, file=sys.stderr)
    return int(failed)


if __name__ == "__main__":
    sys.exit(cli(sys.argv[1:]))
