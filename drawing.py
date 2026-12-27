"""Native AppKit rendering shared by the desktop tile and the menu bar popover."""

import datetime as dt
import json
import math
import os
import time
from functools import lru_cache
from pathlib import Path as File

import AppKit as A

from usage import NAMES, ZONE, read, shown

CHINESE = (
    os.environ.get("AIQUOTA_LANG", A.NSLocale.preferredLanguages()[0]).lower().startswith("zh")
)


def L(zh, en):
    return zh if CHINESE else en


W, H, DETAIL = 364, 174, 460
LABELS = ("ChatGPT", "Claude", "Gemini", "Antigravity", "Fable", L("Duet 赠额", "Duet bonus"))
CENTRES = (53, 139, 225, 311)
C = A.NSColor
Path = A.NSBezierPath
Rect = A.NSMakeRect


def color(white, alpha=1):
    return C.colorWithWhite_alpha_(white, alpha)


def rgb(hexcode, alpha=1):
    return C.colorWithSRGBRed_green_blue_alpha_(
        *[int(hexcode[i : i + 2], 16) / 255 for i in (0, 2, 4)], alpha
    )


def fill(box, r, col):
    col.setFill()
    Path.bezierPathWithRoundedRect_xRadius_yRadius_(Rect(*box), r, r).fill()


def line(points, w, col):
    p = Path.bezierPath()
    p.moveToPoint_(points[0])
    for pt in points[1:]:
        p.lineToPoint_(pt)
    p.setLineWidth_(w)
    p.setLineCapStyle_(A.NSRoundLineCapStyle)
    p.setLineJoinStyle_(A.NSRoundLineJoinStyle)
    col.setStroke()
    p.stroke()


def text(word, x, y, size, weight, ink, align="center", digits=False):
    font = (
        A.NSFont.monospacedDigitSystemFontOfSize_weight_
        if digits
        else A.NSFont.systemFontOfSize_weight_
    )(size, weight)
    attr = A.NSAttributedString.alloc().initWithString_attributes_(
        word, {A.NSFontAttributeName: font, A.NSForegroundColorAttributeName: ink}
    )
    w, h = attr.size()
    x -= w * {"center": 0.5, "left": 0, "right": 1}[align]
    attr.drawAtPoint_((round(x * 2) / 2, round((y - h / 2) * 2) / 2))


def pct(x):
    if x is None:
        return "—"
    if 0 < x < 1:
        return "<1%"
    if 99 < x < 100:
        return "99%"
    return f"{math.floor(x + 0.5)}%"


def reset(row, now):
    if not row:
        return "—"
    if row[1] <= now:
        return L("待刷新", "Refresh")
    date = dt.datetime.fromtimestamp(row[1], ZONE)
    days = (date.date() - dt.datetime.fromtimestamp(now, ZONE).date()).days
    return (
        ""
        if days == 0
        else L("明天 ", "Tmr ")
        if days == 1
        else L(f"{date.month}月{date.day}日 ", f"{date.month}/{date.day} ")
    ) + date.strftime("%H:%M")


def age(d, now):
    if not d:
        return L("暂无读数", "No reading")
    if d.get("undated"):
        return L("采样时间未知", "Sample time unknown")
    mins = int(max(now - d["asof"], 0) // 60)
    if mins < 1:
        return L("刚刚", "Just now")
    if mins < 60:
        return L(f"{mins} 分钟前", f"{mins} min ago")
    t = dt.datetime.fromtimestamp(d["asof"], ZONE)
    return (
        L("昨天 ", "Yday ")
        if mins < 1440 and t.date() != dt.datetime.fromtimestamp(now, ZONE).date()
        else (f"{t.month}/{t.day} " if mins >= 1440 else "")
    ) + t.strftime("%H:%M")


def sample(now=None):
    now = now or time.time()

    def point(v, m):
        return None if v is None else [v, int(now) + m * 60]

    return [
        dict(asof=int(now), week=point(w, m), short=point(v, t))
        for w, m, v, t in [
            (82, 4621, None, 0),
            (67, 1740, 76, 125),
            (94, 4680, 46, 43),
            (41, 3300, 22, 19),
            (59, 1740, None, 0),
            (81, 3350, None, 0),
        ]
    ]


def values():
    return [read(n) for n in NAMES]


# Match the four service marks in both live and sample views.
GC = A.NSGraphicsContext
MARKS = json.loads(File(__file__).with_name("marks.json").read_text())
SIZES = (26, 25, 27, 24)


@lru_cache(maxsize=8)
def mark(i, white):
    unit = 100 if i == 1 else 24
    color = "#ffffff" if white else "#17202a"
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{SIZES[i]}" '
        f'height="{SIZES[i]}" viewBox="0 0 {unit} {unit}">'
        f'<path fill="{color}" d="{MARKS[i]}"/></svg>'
    ).encode()
    return A.NSImage.alloc().initWithData_(A.NSData.dataWithBytes_length_(svg, len(svg)))


def logo(i, x, y, white, alpha=1):
    size = SIZES[i]
    mark(i, white).drawInRect_fromRect_operation_fraction_respectFlipped_hints_(
        Rect(x - size / 2, y - size / 2, size, size),
        A.NSZeroRect, A.NSCompositingOperationSourceOver, alpha, True, None
    )


def circle(x, y, r):
    return Path.bezierPathWithOvalInRect_(Rect(x - r, y - r, 2 * r, 2 * r))


def stroke(path, w, col):
    path.setLineWidth_(w)
    path.setLineCapStyle_(A.NSRoundLineCapStyle)
    col.setStroke()
    path.stroke()


def arc(x, y, r, start, end, w, col):
    p = Path.bezierPath()
    p.appendBezierPathWithArcWithCenter_radius_startAngle_endAngle_clockwise_(
        (x, y), r, start, end, False
    )
    stroke(p, w, col)


def ring(x, y, value, tone, blank):
    r = 28.25
    if value is None:
        dotted(x, y, r, blank)
        return
    stroke(circle(x, y, r), 5.1, tone.colorWithAlphaComponent_(0.17))
    if value == 100:
        stroke(circle(x, y, r), 5.1, tone)
    elif value > 0:
        arc(x, y, r, -90, -90 + 3.6 * value, 5.1, tone)


def dotted(x, y, r, col):
    p = circle(x, y, r)
    p.setLineDash_count_phase_([0.8, 4.2], 2, 0)
    stroke(p, 1.7, col)


def wave(x, y, r, level, amp):
    # The midline follows the remaining percentage. Flatten near empty/full.
    h = y + r * (1 - level / 50)
    p = Path.bezierPath()
    p.moveToPoint_((x - r, h))
    p.curveToPoint_controlPoint1_controlPoint2_(
        (x, h), (x - r * 0.68, h - amp * 1.8), (x - r * 0.25, h - amp * 0.7)
    )
    p.curveToPoint_controlPoint1_controlPoint2_(
        (x + r, h), (x + r * 0.35, h + amp), (x + r * 0.68, h + amp * 1.7)
    )
    p.lineToPoint_((x + r, y + r + 1))
    p.lineToPoint_((x - r, y + r + 1))
    p.closePath()
    return p


def chamber(i, x, y, v, dark):
    r = 21.9
    sky = rgb("344D69" if dark else "DDEEFF")
    base = rgb("1C2D43" if dark else "F5FAFF")
    glass = circle(x, y, r)
    GC.saveGraphicsState()
    glass.addClip()
    A.NSGradient.alloc().initWithStartingColor_endingColor_(sky, base).drawInRect_angle_(
        glass.bounds(), 90
    )
    if v > 0:
        amp = min(1.9, v * 0.30, (100 - v) * 0.30)
        if v < 100:
            rgb("68CDFF", 0.60).setFill()
            wave(x, y, r, v, -amp).fill()
        water = wave(x, y, r, v, amp)
        GC.saveGraphicsState()
        water.addClip()
        blues = [rgb(c) for c in ("54C6FF", "238FFC", "056AD7")]
        A.NSGradient.alloc().initWithColors_(blues).drawInRect_angle_(water.bounds(), 90)
        GC.restoreGraphicsState()
        if v < 100:
            stroke(water, 0.6, rgb("C1F4FF", 0.83))
    arc(x, y, 18.7, 208, 268, 1.35, color(1, 0.40 if dark else 0.94))
    arc(x, y, 19.7, 21, 56, 0.75, color(1, 0.48))
    logo(i, x, y, dark)
    if v > 0 and not dark:
        water.addClip()
        logo(i, x, y, True)
    GC.restoreGraphicsState()
    stroke(glass, 0.65, rgb("91AFCE", 0.43))


def countdown(seconds):
    if not CHINESE and seconds > 0:
        if seconds < 60:
            return "<1 min"
        if seconds < 3600:
            return f"{int(seconds // 60)} min"
        days, hours = divmod(int(seconds // 3600), 24)
        return (f"{days}d " if days else "") + (f"{hours}h" if hours else "")
    if seconds <= 0:
        return L("待刷新", "Refresh")
    if seconds < 60:
        return "<1分钟"
    if seconds < 3600:
        return f"{int(seconds // 60)}分钟"
    days, hours = divmod(int(seconds // 3600), 24)
    return (f"{days}天" if days else "") + (f"{hours}小时" if hours else "")


def next_reset(d, now):
    times = [(d[key][1], key) for key in ("week", "short") if shown(d, key, now)[0] is not None]
    if not times:
        return (L("待刷新", "Refresh") if d.get("week") or d.get("short") else "—"), None
    at, key = min(times)
    return countdown(at - now), key


def only_week(i, d):
    # A weekly-only ChatGPT reading needs no 5-hour gauge. A future short
    # window automatically restores it. Never infer a percent or plan.
    return i == 0 and d.get("week") is not None and d.get("short") is None


def reset_label(x, y, label, key, ink, accent):
    if not key:
        text(label, x, y, 11.3, 0.11, ink)
        return
    font = A.NSFont.monospacedDigitSystemFontOfSize_weight_(11.25, 0.11)
    width = (
        A.NSAttributedString.alloc()
        .initWithString_attributes_(label, {A.NSFontAttributeName: font})
        .size()
        .width
    )
    cx = x - width / 2 - 1.5
    arc(cx, y, 4, 12, 325, 1.25, accent)
    line([(cx + 3.4, y - 4.6), (cx + 3.4, y - 2.1), (cx + 0.9, y - 2.1)], 1.2, accent)
    text(label, x + 6.6, y, 11.25, 0.11, ink, digits=True)


REFRESH_FRAME = (318, 5, 32, 32)


def refresh_icon(x, y, dark, pressed=False, enabled=True):
    tint = rgb("79C1FF" if dark else "006BCD", 1 if enabled else 0.52)
    fill(
        (x - 12.5, y - 12.5, 25, 25), 12.5, tint.colorWithAlphaComponent_(0.25 if pressed else 0.12)
    )
    arc(x, y + 0.4, 5.65, 14, 324, 1.65, tint)
    line([(x + 4.8, y - 6.7), (x + 4.8, y - 2.65), (x + 0.8, y - 2.65)], 1.6, tint)


def draw(data, dark, detail=False, notice="", now=None, feedback="", demo=False):
    now = time.time() if now is None else now
    ink = rgb("F7FAFE" if dark else "181F29")
    sub = ink.colorWithAlphaComponent_(0.80)
    low = ink.colorWithAlphaComponent_(0.61)
    hair = ink.colorWithAlphaComponent_(0.14)
    blank = ink.colorWithAlphaComponent_(0.26)
    green = rgb("46DF81" if dark else "19B65F")
    blue = rgb("53B3FF" if dark else "1789F6")
    weekly = rgb("56E792" if dark else "067D46")
    short = rgb("6BBAFF" if dark else "106BC8")
    text(
        L("示例余量", "Sample") if demo else L("AI 余量", "AI Quota"),
        19,
        21,
        15.3,
        0.36,
        ink,
        "left",
    )
    # The desktop has its own refresh button. The menu keeps its toolbar.
    if not detail:
        if not feedback and not demo and not any(data[:4]):
            feedback = L("点 ↻ 开始", "Click ↻ to start")
        if feedback:
            text(feedback, 94, 21, 10.5, 0.12, sub, "left")
    x = 233 if detail else 189
    arc(x, 21, 4.9, -90, 198, 2.25, green)
    text(L("每周", "Weekly"), x + 10, 21, 11.7, 0.16, sub, "left")
    x += 69
    stroke(circle(x, 21, 5.4), 1.2, blue)
    GC.saveGraphicsState()
    circle(x, 21, 5.4).addClip()
    blue.setFill()
    wave(x, 21, 5.4, 52, 0.8).fill()
    GC.restoreGraphicsState()
    text(L("5 小时", "5 hr"), x + 10, 21, 11.7, 0.16, sub, "left")
    for i, x in enumerate(CENTRES):
        d = data[i]
        y = 70
        w, ws = shown(d, "week", now)
        s, ss = shown(d, "short", now)
        single = only_week(i, d)
        ring(x, y, w, green, blank)
        if s is not None:
            chamber(i, x, y, s, dark)
        else:
            if not single:
                dotted(x, y, 21.4, blank)
            logo(i, x, y, dark, 0.5 if w is None else 1)
        if any(st in ("stale", "old", "expired") for st in (ws, ss)):
            fill((x + 18, y - 28, 7.5, 7.5), 3.75, rgb("FFAB24"))
        text(LABELS[i], x, 114, 12.2, 0.25, ink)
        wcol = weekly if ws == "fresh" else low
        scol = short if ss == "fresh" else low
        if single:
            text(pct(w), x, 133, 14.5, 0.32, wcol, digits=True)
        else:
            left, right = pct(w), pct(s)
            size = (
                12.3
                if len(left) + len(right) >= 8
                else 13.2
                if max(len(left), len(right)) == 4
                else 14
            )
            font = A.NSFont.systemFontOfSize_weight_(size, 0.30)
            lw, rw = (
                A.NSAttributedString.alloc()
                .initWithString_attributes_(v, {A.NSFontAttributeName: font})
                .size()
                .width
                for v in (left, right)
            )
            mid = x + (lw - rw) / 2
            text(left, mid - 4, 133, size, 0.30, wcol, "right")
            fill((mid - 0.4, 128, 0.8, 10), 0.4, blank)
            text(right, mid + 4, 133, size, 0.30, scol, "left")
        label, key = next_reset(d, now)
        reset_label(x, 152, label, key, sub, weekly if key == "week" else short)
    if not detail:
        return
    fill((19, 171, W - 38, 0.6), 0, hair)
    for label, x, align in [
        (L("重置 · 本地", "Local reset"), 21, "left"),
        (L("5 小时", "5 hr"), 195, "right"),
        (L("每周", "Weekly"), 341, "right"),
    ]:
        text(label, x, 191, 11.5, 0.19, low, align)
    for i, name in enumerate(LABELS):
        y = 216 + i * 30
        if i == 4:
            fill((20, y - 15, W - 40, 0.5), 0, hair)
        text(name, 21, y, 12.5, 0.16, ink, "left")
        for key, right in [("short", 195), ("week", 341)]:
            row = data[i].get(key)
            value, state = shown(data[i], key, now)
            if key == "short" and only_week(i, data[i]):
                val = L("仅周读数", "—")
            elif row and state == "old":
                val = L("待刷新", "Refresh")
            elif i >= 4 and key == "week" and value is not None:
                val = pct(value) + "  ·  " + reset(row, now)
            else:
                val = reset(row, now)
            text(val, right, y, 11.7, 0, sub if state == "fresh" else low, "right", True)
    fill((19, 383, W - 38, 0.6), 0, hair)
    stamps = [d["asof"] for d in data[:4] if d and not d.get("undated")]
    msg = (
        L("最近更新 ", "Last updated ")
        + dt.datetime.fromtimestamp(max(stamps), ZONE).strftime("%H:%M")
        if stamps
        else L("点齿轮设置数据源", "Use the gear to choose sources")
    )
    if any(
        shown(row, key, now)[1] in ("stale", "old", "expired")
        for row in data[:4]
        for key in ("week", "short")
    ):
        msg = L("部分读数待更新", "Some readings need a refresh")
    text(notice or msg, 21, 402, 11.5, 0.08, low, "left")
    text(L("数据源与协作", "Sources & sync"), 21, 433, 11.5, 0.08, sub, "left")
