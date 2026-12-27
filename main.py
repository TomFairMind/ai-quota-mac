"""AI 余量 — a small local AppKit status item and desktop tile."""

import json
import subprocess
import sys
import threading
import time
import traceback
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import AppKit as A
import Foundation as F
import objc
import Quartz as Q
from PyObjCTools import AppHelper

import drawing as ui
import usage
from drawing import L

R = A.NSMakeRect
W, H = ui.W, ui.H
APP_ID = "org.aiquota.mac"
TEST = "--check" in sys.argv
app = A.NSApplication.sharedApplication()
app.setActivationPolicy_(A.NSApplicationActivationPolicyAccessory)
F.NSProcessInfo.processInfo().setProcessName_("AI Quota")
prefs = F.NSUserDefaults.alloc().initWithSuiteName_(APP_ID + (".check" if TEST else ""))


def summary(i, data, now):
    def row(key):
        value, status = usage.shown(data, key, now)
        if value is None:
            return (
                L("未提供", "Unavailable") if status == "missing" else L("待刷新", "Refresh needed")
            )
        return ui.pct(value) + " · " + L("重置 ", "Resets ") + ui.reset(data.get(key), now)

    lines = [ui.LABELS[i] + "  ·  " + ui.age(data, now)]
    if not ui.only_week(i, data):
        lines.append(L("5 小时  ", "5 hr  ") + row("short"))
    lines.append(L("每周  ", "Weekly  ") + row("week"))
    return "\n".join(lines)


REFRESH_TIP = L("一次刷新所有已勾选的数据源", "Refresh all selected sources")
OPTIONS = L("数据源与协作", "Sources & sync")
LEGEND = L(
    "绿环表示每周余量，蓝色水位表示 5 小时余量。箭头颜色对应最近一次重置，橙点表示读数待更新。",
    "Green ring · weekly. Blue water · 5 hours. Arrow · next reset. Orange dot · refresh needed.",
)


class RefreshButton(A.NSButton):
    def acceptsFirstMouse_(self, event):
        return True

    def isFlipped(self):
        return True

    def drawRect_(self, rect):
        name = self.effectiveAppearance().bestMatchFromAppearancesWithNames_(
            [A.NSAppearanceNameAqua, A.NSAppearanceNameDarkAqua]
        )
        ui.refresh_icon(
            16,
            16,
            name == A.NSAppearanceNameDarkAqua,
            self.cell().isHighlighted(),
            self.isEnabled(),
        )


class MeterView(A.NSView):
    def isFlipped(self):
        return True

    def acceptsFirstMouse_(self, event):
        return True

    def mouseDownCanMoveWindow(self):
        return False

    def drawRect_(self, rect):
        if not hasattr(self, "owner"):
            return
        name = self.effectiveAppearance().bestMatchFromAppearancesWithNames_(
            [A.NSAppearanceNameAqua, A.NSAppearanceNameDarkAqua]
        )
        ui.draw(
            self.owner.data,
            name == A.NSAppearanceNameDarkAqua,
            self.detail,
            self.owner.notice,
            feedback=self.owner.feedback,
            demo=self.owner.demo,
        )

    def mouseDown_(self, event):
        pos = self.convertPoint_fromView_(event.locationInWindow(), None)
        if self.detail and pos.y > 410 and pos.x < 176:
            self.owner.settings_(self.owner.settingsButton)
        if not self.detail:
            if pos.y < 38 and event.clickCount() == 1:
                self.window().performWindowDragWithEvent_(event)
            else:
                self.owner.toggle_(self)

    def rightMouseDown_(self, event):
        self.owner.toggle_(self)

    @objc.python_method
    def reload(self):
        self.removeAllToolTips()
        now = time.time()
        desc = ["AI Quota", LEGEND]
        for i, d in enumerate(self.owner.data):
            tip = summary(i, d, now)
            desc.append(tip.replace("\n", " "))
            if i < 4:
                self.addTip(R(ui.CENTRES[i] - 42, 38, 84, 128), tip)
            if self.detail:
                self.addTip(R(18, 201 + i * 30, W - 36, 29), tip)
        if not self.detail:
            self.addTip(
                R(0, 0, 180, 38),
                L(
                    "拖动标题可移动卡片，点按圆环查看详情",
                    "Drag the header to move. Click a circle for details.",
                ),
            )
        self.addTip(R(222 if self.detail else 180, 5, 135, 32), LEGEND)
        self.setAccessibilityElement_(True)
        self.setAccessibilityLabel_("，".join(desc))
        self.setNeedsDisplay_(True)

    @objc.python_method
    def addTip(self, box, tip):
        self.addToolTipRect_owner_userData_(box, tip, None)


class QuotaController(A.NSObject):
    def applicationDidFinishLaunching_(self, n):
        try:
            self.setup()
        except Exception:
            if TEST:
                traceback.print_exc()
            sys.exit(1)

    @objc.python_method
    def setup(self):
        self.demo = TEST or "--demo" in sys.argv
        self.options = {"enabled": []} if TEST else usage.settings()
        self.data = ui.sample() if self.demo else ui.values()
        self.notice = ""
        self.feedback = ""
        self.busy = False
        self.noteUntil = 0
        self.pinned = not prefs.boolForKey_("hidden")
        self.status = A.NSStatusBar.systemStatusBar().statusItemWithLength_(
            A.NSSquareStatusItemLength
        )
        b = self.status.button()
        im = A.NSImage.imageWithSystemSymbolName_accessibilityDescription_(
            "gauge.with.dots.needle.67percent", "AI Quota"
        )
        if im:
            im.setTemplate_(True)
            b.setImage_(im)
        else:
            b.setTitle_("AI")
        b.setTarget_(self)
        b.setAction_("toggle:")
        self.large = MeterView.alloc().initWithFrame_(R(0, 0, W, ui.DETAIL))
        self.large.owner = self
        self.large.detail = True
        vc = A.NSViewController.new()
        vc.setView_(self.large)
        self.pop = A.NSPopover.new()
        self.pop.setContentViewController_(vc)
        self.pop.setContentSize_((W, ui.DETAIL))
        self.pop.setBehavior_(A.NSPopoverBehaviorTransient)
        self.pop.setAnimates_(not TEST)
        self.settingsButton = self.addButton("gearshape", OPTIONS, "settings:", 181)
        self.reloadButton = self.addButton("arrow.clockwise", REFRESH_TIP, "refresh:", 224)
        self.pinButton = self.addButton(
            "pin.fill", L("隐藏桌面卡片", "Hide desktop tile"), "pin:", 267
        )
        self.quitButton = self.addButton("power", L("退出 AI 余量", "Quit AI Quota"), "quit:", 310)
        self.small = MeterView.alloc().initWithFrame_(R(0, 0, W, H))
        self.small.owner = self
        self.small.detail = False
        b = RefreshButton.alloc().initWithFrame_(R(*ui.REFRESH_FRAME))
        b.setTitle_("")
        b.setBordered_(False)
        b.setButtonType_(A.NSButtonTypeMomentaryChange)
        b.setTarget_(self)
        b.setAction_("refresh:")
        b.setToolTip_(REFRESH_TIP)
        b.setAccessibilityLabel_(REFRESH_TIP)
        self.small.addSubview_(b)
        self.desktopRefresh = b
        visible = A.NSScreen.mainScreen().visibleFrame()
        x, y = visible.origin
        self.win = A.NSPanel.alloc().initWithContentRect_styleMask_backing_defer_(
            R(x + 24, y + 24, W, H),
            A.NSWindowStyleMaskBorderless | A.NSWindowStyleMaskNonactivatingPanel,
            A.NSBackingStoreBuffered,
            False,
        )
        w = self.win
        w.setTitle_("AI Quota")
        w.setOpaque_(False)
        w.setReleasedWhenClosed_(False)
        w.setBackgroundColor_(A.NSColor.clearColor())
        w.setHasShadow_(True)
        w.setHidesOnDeactivate_(False)
        w.setMovable_(True)
        w.setCanHide_(False)
        w.setExcludedFromWindowsMenu_(True)
        w.setLevel_(Q.CGWindowLevelForKey(Q.kCGDesktopIconWindowLevelKey) + 1)
        w.setCollectionBehavior_(
            A.NSWindowCollectionBehaviorCanJoinAllSpaces
            | A.NSWindowCollectionBehaviorStationary
            | A.NSWindowCollectionBehaviorIgnoresCycle
        )
        if hasattr(A, "NSGlassEffectView"):
            glass = A.NSGlassEffectView.alloc().initWithFrame_(R(0, 0, W, H))
            glass.setCornerRadius_(26)
            glass.setContentView_(self.small)
        else:
            glass = A.NSVisualEffectView.alloc().initWithFrame_(R(0, 0, W, H))
            glass.setMaterial_(A.NSVisualEffectMaterialPopover)
            glass.setState_(A.NSVisualEffectStateActive)
            glass.setBlendingMode_(A.NSVisualEffectBlendingModeBehindWindow)
            glass.setWantsLayer_(True)
            glass.layer().setCornerRadius_(26)
            glass.layer().setMasksToBounds_(True)
            glass.addSubview_(self.small)
        w.setContentView_(glass)
        old = prefs.stringForKey_("location")
        if old:
            pos = F.NSPointFromString(old)
            if any(
                F.NSContainsRect(s.visibleFrame(), R(pos.x, pos.y, W, H))
                for s in A.NSScreen.screens()
            ):
                w.setFrameOrigin_(pos)
        w.setDelegate_(self)
        self.render()
        if TEST:
            self.check()
            return
        self.applyPin()
        self.timer = F.NSTimer.scheduledTimerWithTimeInterval_target_selector_userInfo_repeats_(
            60, self, "tick:", None, True
        )
        self.timer.setTolerance_(8)
        F.NSDistributedNotificationCenter.defaultCenter().addObserver_selector_name_object_(
            self, "tick:", APP_ID + ".updated", None
        )
        A.NSWorkspace.sharedWorkspace().notificationCenter().addObserver_selector_name_object_(
            self, "tick:", A.NSWorkspaceDidWakeNotification, None
        )

    def windowDidMove_(self, n):
        if not TEST and n.object() == self.win:
            prefs.setObject_forKey_(F.NSStringFromPoint(self.win.frame().origin), "location")

    @objc.python_method
    def addButton(self, symbol, label, action, x):
        b = A.NSButton.buttonWithImage_target_action_(
            A.NSImage.imageWithSystemSymbolName_accessibilityDescription_(symbol, label),
            self,
            action,
        )
        b.setFrame_(R(x, 415, 35, 34))
        b.setBezelStyle_(A.NSBezelStyleAccessoryBarAction)
        b.setToolTip_(label)
        b.setAccessibilityLabel_(label)
        self.large.addSubview_(b)
        return b

    def applicationShouldHandleReopen_hasVisibleWindows_(self, sender, visible):
        if not self.pop.isShown():
            self.toggle_(sender)
        return True

    @objc.python_method
    def applyPin(self):
        title = (
            L("隐藏桌面卡片", "Hide desktop tile")
            if self.pinned
            else L("显示桌面卡片", "Show desktop tile")
        )
        self.pinButton.setImage_(
            A.NSImage.imageWithSystemSymbolName_accessibilityDescription_(
                "pin.fill" if self.pinned else "pin", title
            )
        )
        self.pinButton.setAccessibilityLabel_(title)
        self.pinButton.setToolTip_(title)
        if self.pinned:
            self.win.orderFrontRegardless()
        else:
            self.win.orderOut_(None)

    @objc.python_method
    def render(self):
        self.small.reload()
        self.large.reload()
        now = time.time()
        lines = [
            L("示例 · 每周 / 5 小时", "Sample · week / 5 hr")
            if self.demo
            else L("AI 余量 · 每周 / 5 小时", "AI Quota · week / 5 hr")
        ]
        for b in (self.reloadButton, self.desktopRefresh):
            b.setEnabled_(not self.demo and not self.busy)
        self.settingsButton.setEnabled_(not self.busy)
        for i, d in enumerate(self.data[:4]):
            week = ui.pct(usage.shown(d, "week", now)[0])
            short = ui.pct(usage.shown(d, "short", now)[0])
            values = week + L("（周）", " (week)") if ui.only_week(i, d) else week + " / " + short
            lines.append(ui.LABELS[i] + "  " + values)
        label = "\n".join(lines)
        self.status.button().setToolTip_(label)
        self.status.button().setAccessibilityLabel_(label.replace("\n", "，"))

    def toggle_(self, sender):
        if self.pop.isShown():
            self.pop.performClose_(sender)
            return
        self.tick_(None)
        b = self.status.button()
        self.pop.showRelativeToRect_ofView_preferredEdge_(b.bounds(), b, A.NSMinYEdge)

    def tick_(self, sender):
        self.data = ui.sample() if self.demo else ui.values()
        if not self.busy and time.time() >= self.noteUntil:
            self.notice = self.feedback = ""
        self.render()

    def pin_(self, sender):
        self.pinned = not self.pinned
        if not TEST:
            prefs.setBool_forKey_(not self.pinned, "hidden")
        self.applyPin()

    @objc.python_method
    def menu(self):
        m = A.NSMenu.new()
        m.setAutoenablesItems_(False)

        def item(name, action=None, enabled=True):
            v = A.NSMenuItem.alloc().initWithTitle_action_keyEquivalent_(name, action, "")
            v.setEnabled_(bool(action) and enabled)
            if action:
                v.setTarget_(self)
            m.addItem_(v)
            return v

        item(
            L("退出示例", "Exit sample") if self.demo else L("查看示例", "Try sample data"),
            "sample:",
        )
        m.addItem_(A.NSMenuItem.separatorItem())
        item(L("一键刷新的数据源", "Refresh together"))
        for i, key in enumerate(usage.NAMES[:4]):
            checked = key in self.options["enabled"]
            missing = not self.demo and key != "gemini" and not usage.find_tool(key)
            hint = (
                L(" · 未找到 ", " · Missing ") + key
                if missing
                else "…"
                if key in ("claude", "gemini") and not checked
                else ""
            )
            v = item(ui.LABELS[i] + hint, "source:", not self.demo)
            v.setTag_(i)
            v.setState_(int(checked))
        if "gemini" in self.options["enabled"]:
            item(
                L("重新设置 Gemini 扩展…", "Set up Gemini extension again…"),
                "chrome:",
                not self.demo,
            )
        m.addItem_(A.NSMenuItem.separatorItem())
        item(L("协作 · 本地 JSON", "Collaboration · local JSON"))
        item(L("导入余量…", "Import readings…"), "load:", not self.demo)
        item(L("导出最新余量…", "Export fresh readings…"), "write:", not self.demo)
        m.addItem_(A.NSMenuItem.separatorItem())
        item(L("使用说明", "Quick start"), "guide:")
        return m

    def settings_(self, sender):
        if self.busy:
            return
        if not self.pop.isShown():
            self.toggle_(sender)
        b = self.settingsButton
        self.menu().popUpMenuPositioningItem_atLocation_inView_(
            None, (0, b.bounds().size.height), b
        )

    @objc.python_method
    def alert(self, title, body, confirm=None):
        app.activateIgnoringOtherApps_(True)
        a = A.NSAlert.new()
        a.setMessageText_(title)
        a.setInformativeText_(body)
        a.addButtonWithTitle_(confirm or L("好", "OK"))
        if confirm:
            a.addButtonWithTitle_(L("取消", "Cancel"))
        return a.runModal() == A.NSAlertFirstButtonReturn

    def guide_(self, sender):
        self.alert(
            OPTIONS,
            L(
                "点齿轮勾选要刷新的服务，再按 ↻。ChatGPT 使用 codex，Claude 使用 claude，Antigravity 使用 agy，请先在本机登录相应工具。Gemini 需要另行加载 Chrome 扩展。\n\n也可以直接导入协作工具的余量 JSON。示例不读账号，也不会写入真实读数。",
                "Choose sources with the gear and click ↻. Sign in locally to codex for ChatGPT, claude for Claude, or agy for Antigravity. Gemini requires the optional Chrome extension.\n\nYou can also import a local quota snapshot without any of these tools. Sample mode never queries accounts or saves readings.",
            ),
        )

    def sample_(self, sender):
        if self.busy:
            return
        self.demo = not self.demo
        self.noteUntil = 0
        self.tick_(None)

    @objc.python_method
    def say(self, notice, feedback=""):
        self.notice = notice
        self.feedback = feedback
        self.noteUntil = time.time() + 8
        self.tick_(None)
        F.NSTimer.scheduledTimerWithTimeInterval_target_selector_userInfo_repeats_(
            8.1, self, "tick:", None, False
        )

    def chrome_(self, sender):
        if self.demo or self.busy:
            return
        if not self.alert(
            L("连接 Gemini 应用", "Connect Gemini Apps"),
            L(
                "这会在本机配置 Chrome 接收程序，并在访达中选中扩展文件夹。请在 Chrome 的扩展程序页开启开发者模式，点「加载已解压的扩展程序」，选中 GeminiUsage。登录后点 ↻，只从用量页读取余量与重置时间。",
                "This registers a local Chrome receiver and reveals the extension folder. In Chrome → Extensions, turn on Developer mode, choose Load unpacked and select GeminiUsage. Sign in before refreshing. Only usage percentages and reset times are read on the usage page.",
            ),
            L("准备扩展", "Prepare extension"),
        ):
            return
        try:
            folder = usage.prepare_chrome()
            self.enable("gemini", True)
            A.NSWorkspace.sharedWorkspace().activateFileViewerSelectingURLs_(
                [F.NSURL.fileURLWithPath_(str(folder))]
            )
        except (OSError, ValueError):
            self.alert(
                "Gemini",
                L(
                    "请先移到「应用程序」，检查可用空间后再试。",
                    "Move AI Quota into Applications and check available space.",
                ),
            )

    @objc.python_method
    def enable(self, key, on, folder=None):
        keys = set(self.options["enabled"])
        if on:
            keys.add(key)
        else:
            keys.discard(key)
        opts = dict(self.options, enabled=[k for k in usage.NAMES[:4] if k in keys])
        if folder:
            opts["claude_folder"] = folder
        if "claude" not in keys:
            opts.pop("claude_folder", None)
        usage.set_settings(opts)
        self.options = opts
        self.say(L("已保存。点 ↻ 刷新勾选项", "Saved. Click ↻ to refresh selected sources."))

    def source_(self, sender):
        if self.demo or self.busy:
            return
        k = usage.NAMES[sender.tag()]
        on = k not in self.options["enabled"]
        folder = None
        if on and k == "gemini":
            return self.chrome_(sender)
        if on and not usage.find_tool(k):
            self.alert(
                ui.LABELS[sender.tag()],
                L(
                    f"请先安装并登录 {k}，或通过齿轮导入余量文件。",
                    f"Install and sign in to {k} first, or use the gear to import readings.",
                ),
            )
            return
        if on and k == "claude":
            app.activateIgnoringOtherApps_(True)
            panel = A.NSOpenPanel.openPanel()
            panel.setCanChooseFiles_(False)
            panel.setCanChooseDirectories_(True)
            panel.setMessage_(
                L(
                    "选一个 Claude Code 已信任的文件夹，仅用于运行 /usage。",
                    "Choose a folder already trusted by Claude Code for /usage.",
                )
            )
            if panel.runModal() != A.NSModalResponseOK:
                return
            folder = str(panel.URL().path())
        try:
            self.enable(k, on, folder)
        except OSError:
            self.alert(OPTIONS, L("无法保存设置", "Unable to save settings"))

    def load_(self, sender):
        if self.demo or self.busy:
            return
        app.activateIgnoringOtherApps_(True)
        panel = A.NSOpenPanel.openPanel()
        panel.setAllowedFileTypes_(["json"])
        if panel.runModal() != A.NSModalResponseOK:
            return
        try:
            n = usage.accept_snapshot(json.loads(Path(panel.URL().path()).read_text()))
            self.say(L(f"已更新 {n} 个来源", f"Updated {n} sources"))
        except (ValueError, TypeError, OSError, OverflowError):
            self.alert(
                OPTIONS,
                L(
                    "未能导入。请选择 15 分钟内生成、尚未重置的 pools 余量文件。",
                    "Choose a valid pools file with unexpired readings from the past 15 minutes.",
                ),
            )

    def write_(self, sender):
        if self.demo or self.busy:
            return
        if not usage.export_snapshot()["pools"]:
            self.alert(
                OPTIONS,
                L(
                    "暂无 15 分钟内的有效读数，请先刷新。",
                    "Refresh first. No current readings from the past 15 minutes.",
                ),
            )
            return
        app.activateIgnoringOtherApps_(True)
        panel = A.NSSavePanel.savePanel()
        panel.setNameFieldStringValue_("ai-quota.json")
        if panel.runModal() != A.NSModalResponseOK:
            return
        try:
            packet = usage.export_snapshot()
            if not packet["pools"]:
                self.alert(
                    OPTIONS, L("读数过期，请刷新。", "Readings expired. Refresh and try again.")
                )
                return
            Path(panel.URL().path()).write_text(json.dumps(packet, indent=2) + "\n")
            self.say(L("已保存最新余量", "Exported fresh readings"))
        except OSError:
            self.alert(OPTIONS, L("无法写入文件", "Unable to save file"))

    def refresh_(self, sender):
        if self.busy or self.demo:
            return
        keys = self.options["enabled"]
        if not keys:
            return self.settings_(sender)
        self.total = len(keys)
        self.busy = True
        self.feedback = L("正在刷新…", "Refreshing…")
        self.notice = L("正在刷新勾选的服务…", "Refreshing selected sources…")
        self.render()
        threading.Thread(target=self.fetch, daemon=True).start()

    @objc.python_method
    def fetch(self):
        failed = []
        running = {}
        for key in self.options["enabled"]:
            try:
                running[key] = subprocess.Popen(
                    [sys.executable, "-IB", usage.__file__, key],
                    stdin=subprocess.DEVNULL,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    cwd="/tmp",
                )
            except OSError:
                failed.append(key)
        deadline = time.monotonic() + 30
        for key, proc in running.items():
            try:
                if proc.wait(timeout=max(0.1, deadline - time.monotonic())):
                    failed.append(key)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
                failed.append(key)
        AppHelper.callAfter(self.finished, failed)

    @objc.python_method
    def finished(self, failed):
        self.busy = False
        n = self.total - len(failed)
        label = L(f"已刷新 {n}/{self.total}", f"Updated {n}/{self.total}")
        if not failed:
            msg = L(f"已刷新 {n} 项余量", f"Updated {n} of {self.total}")
        elif failed == ["gemini"]:
            msg = L(
                "Gemini 未更新，请检查 Chrome 扩展和登录",
                "Gemini · Check Chrome extension and sign-in",
            )
        elif len(failed) == 1:
            name = ui.LABELS[usage.NAMES.index(failed[0])]
            msg = L(f"{name} 未更新，保留上次读数", f"{name} failed. Kept previous reading.")
        else:
            names = ", ".join(ui.LABELS[usage.NAMES.index(k)] for k in failed)
            msg = L("未更新 · ", "Failed · ") + names
        self.say(msg, label)

    def quit_(self, sender):
        app.terminate_(None)

    @objc.python_method
    def check(self):
        # Exercise the real views off screen. No popover, browser or provider access.
        assert (
            self.demo
            and self.desktopRefresh.target() == self
            and not self.desktopRefresh.isEnabled()
        )
        assert self.menu().numberOfItems() >= 11
        assert "ChatGPT" in self.status.button().toolTip()
        for view in [self.small, self.large]:
            rep = view.bitmapImageRepForCachingDisplayInRect_(view.bounds())
            view.cacheDisplayInRect_toBitmapImageRep_(view.bounds(), rep)
            assert rep.pixelsWide() >= W
        print("OK · desktop, popover, sample, settings", flush=True)
        AppHelper.callAfter(app.terminate_, None)


delegate = QuotaController.new()
app.setDelegate_(delegate)
AppHelper.runEventLoop(installInterrupt=False)
