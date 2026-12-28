# AI Quota for Mac

[**Download for Apple Silicon**](https://github.com/TomFairMind/ai-quota-mac/releases/download/v0.1.2/AI-Quota-macOS-arm64-preview.zip) · [First launch help](#if-macos-blocks-the-app) · [Build from source](#build-from-source) · [简体中文](README.zh-CN.md)

Check remaining subscription quotas and reset times for ChatGPT (Codex), Claude Code, Gemini Apps and Antigravity from your macOS menu bar or desktop.

See weekly and five-hour balances where available. Refresh readings for one service or all four with one click. The app works on its own and can also [exchange readings](#optional-collaboration) with [AwakeMesh’s quota planner](https://github.com/TomFairMind/quota-aware-dispatch).

<img src="docs/preview-en.png" width="412" alt="Light and dark desktop tiles with fictional weekly and five-hour readings">

## Install on Mac

**Only want the widget?** Use the standalone download above. No AwakeMesh installation is required. To install the three planning, review and handoff skills as well, follow [AwakeMesh setup](https://github.com/TomFairMind/quota-aware-dispatch#ai-quota-for-mac) and opt in to AI Quota. Existing copies are left in place.

**Apple Silicon only · macOS 13 or later · [v0.1.2 public preview](https://github.com/TomFairMind/ai-quota-mac/releases/tag/v0.1.2)**

Unzip the download, drag **AI Quota.app** to **Applications**, then double-click it there. The app includes its own runtime. When you see the gauge in the menu bar, [try the sample](#try-the-sample).

### If macOS blocks the app

This preview has a local ad hoc signature and has not been notarized by Apple. If macOS cannot verify the developer or check the app for malware, proceed only if you trust the download and are confident it has not been altered.

1. Dismiss the alert and leave **AI Quota** in Applications.
2. Open **Apple menu → System Settings → Privacy & Security**. Scroll down to **Security**.
3. Find **AI Quota** and click **Open Anyway**. Authenticate if prompted, then confirm that you want to open the app.

The button appears for about an hour after a blocked launch. If it has expired, try opening the app again and return to Settings. On a managed Mac, ask your administrator if the option is unavailable. macOS normally remembers this choice for this copy.

**Stop if macOS says the app is damaged or will harm your Mac.** See [Apple’s guidance on opening downloaded apps](https://support.apple.com/en-us/102445) and [when Open Anyway is available](https://support.apple.com/guide/mac-help/mh40617/mac).

## Try the sample

1. Click a circle on the desktop tile or the menu bar gauge. Choose **gear → Try sample data**. You can explore the display without signing in.
2. Choose **Exit sample**, then select services under **Refresh together** in the gear menu. Detected Codex and Antigravity readers are preselected.
3. Click **↻** on the tile or in the menu to fetch the latest readings. Opening the app does not trigger a provider request.

Drag the title to move the tile. The pin toggles the tile while keeping the menu available. The app follows your Mac’s appearance and time zone. It uses Simplified Chinese when Chinese is your Mac’s preferred language and English otherwise.

The **green ring** shows the weekly balance. The **blue water** shows the five-hour balance. The arrow counts down to the next known reset and matches its color. These percentages come from each service. The app does not count tokens. A dash means unavailable. A confirmed zero stays at 0%. A weekly-only ChatGPT report has no water gauge.

## Connect only what you use

| Source | Local requirement |
| --- | --- |
| ChatGPT | A signed-in Codex tool, standalone or bundled with a supported desktop app. Reads the account limits reported by Codex. Other ChatGPT model limits are outside this view. |
| Claude | Sign in to Claude Code. On selection, choose a folder you already trust in Claude Code. The reader requests its English `/usage` panel in safe mode. It stops on login or trust prompts. |
| Gemini | Use the optional Chrome setup below, or import a snapshot. Gemini Apps is separate from Antigravity in this view. |
| Antigravity | Sign in to `agy`. The reader uses `agy usage --json` and the Gemini Models group. |

Tools are detected in common installation locations including Homebrew, `~/.local/bin`, `~/.npm-global/bin` and the app’s PATH. Existing sign-ins are used by the provider tools. AI Quota does not ask for API keys or send a chat prompt. If a provider changes its output or stops reporting a window, a refresh may fail. Check the corresponding tool and sign-in first. A failed refresh keeps the last successful observation with its original time. An orange dot flags a stale or expired window. Values disappear at reset or after three hours. Hover for the observation time.

### Gemini Apps in Chrome

1. Sign in to [Gemini usage](https://gemini.google.com/usage) in the Chrome profile that opens links. This preview expects a freshly updated Pro or Ultra page with extra usage off, both percentages and both reset times. The parser supports tested Chinese markup and simulated English examples.
2. Select **gear → Gemini → Prepare extension**. The app registers a native receiver for this user and reveals the folder in Finder. Open `chrome://extensions`, enable Developer mode, click **Load unpacked**, and choose `~/Library/Application Support/AI Quota/GeminiUsage`. Use ⇧⌘G to enter the path.
3. Click **↻**. The extension only matches the Gemini usage page. It reads a tagged refresh tab and returns usage percentages, reset times, time zone and a request timestamp to the local app. It leaves ordinary tabs, sign-in screens and tabs you interact with open. If you move the app, run setup again and reload the extension.

Some Chrome versions turn off unpacked extensions when Developer mode is disabled. The Chrome step is optional. If your browser policy disallows unpacked extensions, import readings instead. Disabling Gemini in the gear menu stops refresh requests. To remove the integration, also remove the extension from Chrome and its registration at `~/Library/Application Support/Google/Chrome/NativeMessagingHosts/org.aiquota.mac.gemini.json`.

## Optional collaboration

Use **gear → Import readings** or **Export fresh readings** to exchange local JSON files with the planner. An existing workflow can use the same interface in a terminal.

```sh
APP="$HOME/Applications/AI Quota.app/Contents/MacOS/AIQuota"
[ -x "$APP" ] || APP="/Applications/AI Quota.app/Contents/MacOS/AIQuota"
"$APP" --export > ai-quota.json
"$APP" --import < planner-readings.json
```

The commands above transfer cached readings. Use `"$APP" --refresh` to explicitly request a new reading from selected providers. The menu reloads local files when opened and the tile checks them about once a minute. There is no scheduled account polling. The app does not dispatch work, install skills or configure an automation.

Use a `{"pools": {...}}` fragment from the planner’s `normalize.py`. Each source needs a single original observation time and timezone-aware timestamps. [Pool names and field mapping](bridge.py) and [offline examples](test_bridge.py) are included. Import validates the packet before saving. Unknown, ambiguous, future, expired or over-15-minute-old readings are rejected. A newer local observation wins. Exports skip invalid windows and return empty pools when nothing qualifies. They leave `pending_pct` and `subscription_only` null. The planner needs independent evidence for pending work and billing before making decisions. A snapshot alone cannot authorize work.

### Keep the original sample time

If you sync readings from another tool, record each source’s `observed_at` when you actually read it. Preserve that time across retries. Skip a source if you don't know when it was sampled. Fifteen minutes is the maximum import age. A late reply to a manual refresh leaves a newer reading in place, even if the reply still contains a valid weekly balance. A later sample can legitimately show a higher balance.

The recommended JSON import above includes the time zone. For scripts using the compact command line, pass `source@unix_seconds=short,week`. Use Unix seconds with up to six fractional digits, `-` for a missing window, and `percent@MMDDhhmmss` for a balance and local reset time. The following Bash example expects variables captured from one Codex observation. Never replace a missing sample time with the time of import.

```sh
"$APP" "codex@${sample_seconds}=-,${weekly_left}@${weekly_reset}"
```

A legacy entry without a sample time can only fill an empty source. The app marks its time unknown and excludes it from exports. If an undated reading arrives during a refresh, refresh again to replace it with a dated reading.

## Privacy and removal

Settings and readings are local to `~/Library/Application Support/AI Quota/`. Settings may include the Claude working folder. The app has no telemetry or hosted sync. A refresh can contact the selected provider through its own tools. Share only fictional examples in public issues. The preview and live views use the same four service icons. See [brand credits](BRANDS.md) and the [MIT license for the code](LICENSE).

To uninstall, quit via the power button, remove the app and optionally remove its data directory. If you enabled Gemini, follow the Chrome removal steps above.

## Build from source

On Apple Silicon with [uv](https://docs.astral.sh/uv/) available, run the following from this directory.

```sh
sh build.sh
```

The build downloads standalone CPython 3.13.18 and PyObjC 12.2.1 wheels into `build/`. The zip appears there too. To keep an existing build, pass `--output build/another-preview.zip`. See [runtime notices](notices/SOURCES.md) for sources and changes.

```sh
build/python/cpython-3.13.18-macos-aarch64-none/bin/python3 -B -m unittest -q
node test_gemini.cjs
```

Tests use synthetic data. Node is needed only for the extension tests. Run the unzipped app executable with `--check` for an off-screen AppKit check or `--demo` to start in sample mode. The preview has been checked locally on one Apple Silicon Mac. Live Chrome pairing, Intel Macs and other macOS versions have not been verified.
