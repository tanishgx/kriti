<div align="center">

```
╔══════════════════════════════════════╗
║  SYSTEM: ACTIVE                      ║
║  WELCOME, TANISH                     ║
║  KRITI.PY LOADED ████████████ 100%  ║
╚══════════════════════════════════════╝
```

<img src="assets/kriti.png" width="480" alt="Kriti — your pixel AI"/>

# ✿ kriti.py

**your personal terminal AI · life OS · mission commander**

*she knows your projects. she tracks your fund. she will not let you slack.*

---

[![Python](https://img.shields.io/badge/python-3.10+-pink?style=flat-square&logo=python&logoColor=white)](https://python.org)
[![Ollama](https://img.shields.io/badge/runs%20on-ollama-ff69b4?style=flat-square)](https://ollama.com)
[![vibe](https://img.shields.io/badge/vibe-cozy%20terminal-c8f064?style=flat-square)]()
[![voice](https://img.shields.io/badge/voice-yes%20she%20talks-magenta?style=flat-square)]()
[![knowledge](https://img.shields.io/badge/knowledge-local%20RAG-9370db?style=flat-square)]()
[![personas](https://img.shields.io/badge/personas-gated%20by%20design-orange?style=flat-square)]()

</div>

---

## ˗ˏˋ what is this? ´ˎ˗

Kriti is a **terminal-based life gamification system** with a built-in AI assistant that actually knows who you are. Complete daily missions → earn real money → save it toward your wishlist. Ask Kriti anything. She'll talk back.

No SaaS. No subscription. No cloud. Just you, your terminal, and a very opinionated AI running locally on Ollama.

She now also has a local knowledge base of your own notes, swappable personas with their own permissions, scheduled nudges, and optional live web search — all gated through the same permission system, all still fully local unless you explicitly ask her to look something up.

She can also open/close/focus apps, search and open whitelisted files, read/write your clipboard, open URLs, react to conditions (idle time, foreground app) instead of just a clock, listen for a wake word so you don't have to be sitting in the chat screen, and look at your screen via a local vision model. Same permission system throughout — voice and proactive triggers go through the exact same whitelist/persona gates as typing a request.

---

## ˗ˏˋ features ´ˎ˗

```
 ✦ missions      daily tasks with ₹ rewards, fixed + AI-generated bonus
 ✦ kriti chat    persistent AI with full context of your life & projects  
 ✦ voice i/o     she listens. she speaks. toggle with [v]
 ✦ wishlist      track savings toward real items, allocate your fund
 ✦ quests        multi-day goals with milestones + bonus rewards
 ✦ pomodoro      focus timer, auto-marks study task on completion
 ✦ history       per-day json logs + analytics + streak tracking
 ✦ journal       auto-exports daily summary to journal.md on lock
 ✦ actions       kriti can mark tasks, add habits, create quests mid-chat
 ✦ knowledge     RAG over your own notes — local embeddings, cited as [R1] [R2]
 ✦ personas      swap knowledge scope + allowed actions per persona, enforced at dispatch
 ✦ automations   scheduled OR condition-based nudges (idle time, foreground app, battery/cpu/ram)
 ✦ web search    optional live grounding, gated per-persona, rate-limited, cited as [W1] [W2]
 ✦ wake word     always-on voice — say the wake phrase from anywhere, no need to be in the chat screen
 ✦ screen sight  local vision model describes what's on your screen, on request
 ✦ live avatar    animated portrait pinned above the chat — breathes, blinks, talks,
                  reacts (thinking, listening, happy ^^ on wins, worried on errors)
 ✦ barge-in       cut her off mid-sentence: any key, or just start talking
 ✦ memory         remembers lasting facts across weeks — /memory, /forget N
 ✦ tool calling   native Ollama tools for actions, with automatic [[TAG]] fallback
 ✦ neural voice   optional local Piper voice (Settings › Voice)
```

---

## ˗ˏˋ setup ´ˎ˗

**1. install dependencies**
```bash
pip install blessed requests psutil   # psutil powers CLOSE_APP/LIST_APPS + system status

# voice support (optional but recommended)
brew install portaudio          # macOS only
pip install pyaudio SpeechRecognition

# fully offline STT (optional)
pip install faster-whisper

# natural neural voice (optional) — then Settings › [9] Voice, point it at the .onnx
pip install piper-tts
# voices: https://huggingface.co/rhasspy/piper-voices (download .onnx AND .onnx.json)

# knowledge base (RAG)
pip install sqlite-vec
ollama pull nomic-embed-text    # local embedding model, ~274MB

# scheduled automations
pip install apscheduler

# web search grounding (optional — no API key needed)
pip install ddgs

# wake word (optional — see kriti_wakeword.py docstring before relying on it)
pip install openwakeword pyaudio numpy
python3 -c "import openwakeword; openwakeword.utils.download_models()"

# screen awareness + Kriti's animated avatar (optional)
pip install Pillow numpy
ollama pull moondream    # or llava — a vision-capable model, separate from your main chat model
```

**2. start ollama with CORS open**
```bash
OLLAMA_ORIGINS=* ollama serve
```

**3. run**
```bash
python3 kriti.py
```

---

## ˗ˏˋ kriti os ´ˎ˗

A bootable, text-only operating system where Kriti *is* the shell. No desktop, no cloud: the machine starts, and you tell her what to do.

```
~ › make a folder called notes and move the txt files into it

  Run this command?
    mkdir notes
  [y/N] y
```

It's a small Ubuntu 24.04 system with the models built in, for 64-bit Intel/AMD PCs with UEFI and 16 GB of RAM.

**Get the image** in one of two ways:

- **Let GitHub build it**, the easy way from a Mac or Windows. In your copy of this repository open *Actions → Kriti OS image → Run workflow*. It builds the image and tries it out in a virtual machine, from the first start to `/install`. When it's done, download `kriti-os-lite` from the run's page and unzip it twice (`.zip`, then `.gz`). This small image has no models inside: the first start offers to connect to Wi-Fi and download them, about 10 GB. If you skip that, type `!sudo kriti-model` later.
- **Build it yourself** with Docker, models included. It needs about 70 GB free (in Docker Desktop, raise the disk limit) and 11 GB of downloads:
```bash
os/build.sh                  # → out/kriti-os.img, about 16 GB
KRITI_LITE=1 os/build.sh     # the small one, about 5 GB
```

**Try it** in a virtual machine. Without hardware virtualization for Intel/AMD, so also on an Apple Silicon Mac, it starts but is far too slow for the models:
```bash
os/run-vm.sh           # needs qemu and ovmf
```

**Install it** by writing the image to a USB stick or disk of 32 GB or more. This **erases that disk**, so check the name with `lsblk` first:
```bash
sudo dd if=out/kriti-os.img of=/dev/sdX bs=4M conv=fsync status=progress
```
On a Mac or Windows, [balenaEtcher](https://etcher.balena.io) does the same with a few clicks.

Turn off Secure Boot, boot from it, and choose a password and your time zone. The system grows to fill the disk by itself.

You can keep using it from the stick, or type `/install` to copy it, with your files and models, to the disk inside the computer. That's much faster, but it **erases that whole disk**, Windows included. It shows you the disks and what's on them, and does nothing until you've typed the disk's name and `ERASE`.

| type | what happens |
|---|---|
| anything | Kriti works it out, one step at a time |
| `!command`, `!` | run a command yourself / open bash |
| `/do TASK` | give a task straight to Opensky |
| "remind me at 6pm to…", "every Monday at 9…" | she tells you then, or at the next start if the computer was off. `/reminders` lists them |
| "set a timer for 10 minutes", "wake me up at 6:30" | the same, as a message with a beep |
| "delete old.txt", then "bring it back" | she puts things into a trash, so they can come back. `!trash --empty` frees the space |
| "how many days until 15 August?", "15% of 2340" | she calculates it exactly, without asking you |
| "make a PDF from letter.txt" | an A4 page with real text. A line that starts with `# ` becomes a heading |
| "the letters are too small" | bigger letters on the screen, also after a restart: `!kriti-letters big`, `huge` or `normal` |
| `/update` | get the newest Kriti from GitHub; your files, settings and models stay |
| `/lock` | lock the screen, until you type your password. It keeps out a passer-by, not somebody who restarts the computer |
| `/eject` | close USB sticks and memory cards before you take them out. They open by themselves when you plug them in, and she tells you where |
| `/install` | copy this system to another disk, such as the one inside the computer |
| `/life` | missions, wishlist, quests, settings |
| `/help` | the rest, including `/reboot` and `/off` |

**How she does things** — with two main actions that exist only here, never in the scheduler, the wake word or the normal chat:

- **SHELL** runs one bash command. You see the exact command and approve it, every time. Commands that delete things, use `sudo` or run a downloaded script get a red warning, but that only catches the usual ones, so do read them. Before she shows you a command that moves, changes or deletes files, she checks it against your request once more, and tells you if she isn't sure. She reads and searches the web this way too, with the text browser `w3m`. She searches only for things that change, such as news or the weather, and answers the rest from memory. A web search is shown to you first, like a command: nothing you type leaves the computer unless you allow it. (Kriti's chat screen on the Mac does search by itself, see below.)
- **OPENSKY** uses [Opensky](https://github.com/saadkamal/opensky) for graphical apps and websites. It works on a hidden virtual screen, since there's no desktop, and before it clicks or types it says where and asks you for a code. Small vision models misread screens and can say they're done when they aren't, so check results that matter. It's slow without a graphics card: on a 4-core machine, about 25 seconds for each new screen it looks at. Shell commands take 10–15 seconds a step, so Kriti prefers them. What the model has read of her instructions is kept on the disk (about 120 MB), so it needn't read them again after each start. On 16 GB the two models take turns in memory, which adds about half a minute after an Opensky task.

**Offline** — `gemma4` thinks and `qwen3-vl:4b-instruct` sees, both on your processor. The kernel blocks the model service from every address except this computer (`IPAddressDeny` in `os/rootfs/etc/systemd/system/ollama.service`). The computer itself can still go online, for updates or Opensky's browser: use a cable, or `!nmtui` for Wi-Fi. To add a model later, run `!sudo kriti-model NAME`.

**Updates** — `/update` fetches the newest `main` and only switches to it if it starts. `!sudo kriti-update --undo` goes back one version. Ubuntu's own packages, the kernel included, are separate: `!sudo apt update && sudo apt upgrade`. The kernel you're running is kept next to a new one: at the next start you can choose between them for 3 seconds, in case the new one doesn't work.

**Not included** — voice, wake word, graphics card acceleration, and installing next to Windows on the same disk.

---

## ˗ˏˋ menu ´ˎ˗

```
  ──────────────────────────────────────────────────
  TANISH.EXE  ·  Life OS         Fund: ₹2,450
  Tuesday, 01 Jul 2026
  Today: ₹55/100  [██████████████░░░░░░░░░░░░░░░░░░░░░░░░░░]
  ──────────────────────────────────────────────────
  🔥 4-day streak

  [1] Missions
  [2] Wishlist
  [3] History
  [4] Quests
  [5] Pomodoro
  [6] My Tasks
  [7] Kriti          ← the good one
  [8] Settings
  [q] Quit
```

---

## ˗ˏˋ talking to kriti ´ˎ˗

Kriti knows your active projects, your fund, every task's status, your quests, and the current time. She can also **do things** mid-conversation:

| say something like | what she does |
|---|---|
| `"done with my workout"` | marks workout ✓, plays sound |
| `"add a daily task to read 20 pages"` | creates recurring habit |
| `"create a quest to ship Prier v2"` | builds a quest with milestones |
| `"finished the OTP flow"` | marks quest milestone done |
| `"let's focus for 25 mins"` | starts pomodoro inline |
| `"close spotify"` | closes a whitelisted running app |
| `"what's running right now"` | lists currently running apps |
| `"switch to vscode"` | brings an already-open whitelisted app to front |
| `"find that resume pdf"` | searches whitelisted directories by filename |
| `"copy this to clipboard: ..."` | writes to the system clipboard |
| `"open github in the browser"` | opens a URL in your default browser |
| `"what's on my screen right now"` | screenshots + describes it via a local vision model |
| *(say the wake phrase, then speak)* | works from anywhere — no need to be in the Kriti chat screen |
| `"re-index my notes"` | rebuilds the RAG index (incremental — only new/changed files) |
| `/persona deep_work` or `[[SET_PERSONA:deep_work]]` | switches active persona mid-chat |
| anything with `"latest"`, `"current"`, `"today"`, etc. | auto-triggers a live web search (if the active persona allows it) |

**live avatar** — in a terminal of at least ~62×24 (truecolor recommended), the chat screen pins an animated Kriti and a status panel to the top while the conversation scrolls underneath. She grows with your terminal (up to 50 columns) and every frame is generated live from `assets/kriti.png` — no sprite files:

| state | what you see |
|---|---|
| online | breathing, blinking, sakura petals drifting down the edges |
| thinking | half-lidded "hmm" face, a scan line sweeping down, purple pulse |
| listening | headphones glow cyan |
| speaking | mouth moving between shapes, green pulse |
| happy | `^^` face, a little bounce and sparkles — when you finish a task, milestone or pomodoro |
| alert | worried face with a sweat drop, red frame — when something fails |

Only changed cells are redrawn (~20–25 KB/s idle). Smaller terminals fall back to the plain header. Needs `Pillow` and `numpy`.

**interrupting her** — press any key while she's replying to stop her (generation and speech both stop, and any actions in the cut-off reply are *not* run). In voice mode you can also just start talking over her; that works best with headphones, since on laptop speakers the mic can hear her own voice.

**long-term memory** — beyond the last 40 messages, she keeps short lasting facts (deadlines, preferences, people, project status) in `~/.life_missions/memories.json`. Say "remember that…" to store one explicitly; every few exchanges a background pass also picks new ones out of what *you* said (never from web results or screen text). `/memory` lists them, `/forget N` removes one.

**tool calling** — Settings › [1]: `hybrid` (default) offers actions as native Ollama tools while keeping the `[[TAG]]` instructions, so it's never worse than tags alone; `strict` swaps the tag tutorial for a short tools section (half the prompt, faster) — use it with models that reliably call tools, e.g. `llama3.2`; `off` is tags only. Models without tool support fall back to tags automatically. Tool calls go through exactly the same persona/whitelist gates as tags.

**untrusted content** — web results and screen descriptions are fenced as untrusted data in her context. On a turn that included them, actions that touch your system or send data out (open URL/app, clipboard, files, scripts, remember…) need a `y` from you first; the wake-word path simply skips them.

**voice mode** — type `v` to toggle. She listens via mic (Whisper/Google STT), speaks via macOS `say` (Tara voice by default) or a local Piper neural voice (Settings › [9] Voice). Streams sentences as they're generated so it feels live.

**memory** — chat history persists across sessions (last 40 messages). She remembers where you left off.

---

## ˗ˏˋ knowledge base (RAG) ´ˎ˗

Point Kriti at a folder of your own notes and she'll answer questions grounded in them instead of guessing.

```
Settings [8] → [4] RAG / Knowledge index
  [1] Set docs directory
  [2] Change embedding model / top-K
  [3] Run incremental re-index
  [4] Force full re-index
  [5] Clear index
```

- Supports markdown and plaintext today (PDF later).
- Chunked by heading/paragraph, embedded locally via `nomic-embed-text` through Ollama, stored in SQLite (`sqlite-vec`) — nothing leaves the machine.
- Incremental re-index only re-embeds files that changed.
- Answers cite their source chunks as `[R1]`, `[R2]`, etc.

---

## ˗ˏˋ personas ´ˎ˗

Kriti can run as different personas — each with its own system prompt, its own slice of the knowledge base, and its own allowlist of actions. A persona can only **narrow** what's normally allowed (via `whitelist.json`), never widen it.

| persona | allowed actions | knowledge scope | auto-triggers on |
|---|---|---|---|
| `general` | all actions | full index | default — not auto-inferred |
| `deep_work` | 11 actions (no `LOCK_SCREEN`, `ADD_RECURRING`) | project docs | code, prier, brain, debug, focus… |
| `brain_research` | 6 actions (`DONE`, `ADD_TASK`, `ADD_QUEST`, `QUEST_DONE`, `UNDONE`, `RAG_INDEX`) | WorldQuant BRAIN notes | brain, worldquant, alpha, iqc… |

Switch explicitly with `/persona <name>` (or `[[SET_PERSONA:name]]` mid-chat), or just talk naturally — keyword matches will transiently narrow scope for that turn without persisting a switch. Manage, edit, or create personas under **Settings [5]**.

---

## ˗ˏˋ automations ´ˎ˗

An in-process scheduler (APScheduler) lets personas fire actions on a timer or condition instead of waiting for you to ask. Defined declaratively in `automations.json` — no code changes needed to add one.

Every scheduled action goes through the **same permission gate** a manual chat message would: a persona's allowlist, intersected with `whitelist.json`. A scheduled job never has more authority than you'd have typing the same request yourself. Run history is viewable from the terminal so you can see what fired, when, and under which persona.

Trigger types: `interval`, `cron`, and `perception` (condition-based, polled every couple minutes). Perception checks: `battery_below`, `cpu_above`, `ram_above`, `idle_above` (seconds since last input), `foreground_app_is` / `foreground_app_not` (substring match on the active window). This is what makes her *proactive* instead of just scheduled — e.g. an idle-based auto-lock ships as a disabled-by-default example in `automations.json`.

Actions that need a human present to verify them (`OPEN_APP`, `CLOSE_APP`, `FOCUS_WINDOW`, `RUN_SCRIPT`, `FILE_OPEN`) are always skipped in unattended runs, logged with reason `requires_human`. Everything else — including `DESCRIBE_SCREEN` — is safe to fire on a schedule.

---

## ˗ˏˋ wake word ´ˎ˗

Always-on voice via [openWakeWord](https://github.com/dscripka/openWakeWord) (lightweight, CPU-only — no GPU needed). Say the wake phrase from anywhere, and she'll listen for your query and answer through the exact same brain, action tags, and whitelist gates as the chat screen — a wake-word exchange and a manual chat session share one continuous memory.

Off by default. Turn it on from **Settings [8]**, and **read the module docstring in `kriti_wakeword.py` first** — the exact wake-phrase model name shipped by openwakeword can vary by version, and the module logs every model name it sees the first time it runs so you can confirm/correct it.

**Known limitation:** the terminal UI (`blessed`) owns the screen. A wake-word reply prints/speaks from a background thread, so if you're mid-screen elsewhere it can visually interleave with that screen's own output. Cleanest when idling at the main menu — this is a voice channel bolted onto the existing TUI, not a full background-service rewrite.

---

## ˗ˏˋ screen awareness ´ˎ˗

`[[DESCRIBE_SCREEN]]` (or `[[DESCRIBE_SCREEN:a specific question]]`) screenshots your display and describes it via a **local** Ollama vision model — configured separately from your main chat model in **Settings [1]** (default `moondream`; `llava` also works). Runs on CPU like the rest of Ollama here, so it's slow (seconds) without a GPU — but nothing leaves the machine.

Always allowed, no whitelist needed — it only observes. The description lands in her context on the **next** turn, same delayed pattern as web search: she can't react to it in the same reply that fired the tag.

---

## ˗ˏˋ web search ´ˎ˗

Optional live grounding via DuckDuckGo (`ddgs` — no API key, no account). Off by default per-persona.

- Gated the same way as any other action: a persona needs `web_search_enabled` (and, for `brain_research`, is further restricted to `arxiv.org`, `worldquant.com`, `ssrn.com`, `quantopian.com`, `quantlib.org`).
- Auto-triggers on recency-flavored questions ("latest", "current", "today"…), or explicitly via `[[WEB_SEARCH:query]]`.
- Results are cited as `[W1]`, `[W2]` — kept visually distinct from local `[R#]` note citations so you always know what's local vs. live.
- Rate-limited. Configurable under **Settings [7]**.

---

## ˗ˏˋ file structure ´ˎ˗

**project root**
```
kriti.py                # app: state, screens, chat loop, action parsing
kriti_ui.py              # shared terminal helpers
kriti_voice.py           # TTS (Piper / say / pyttsx3), STT, barge-in, sfx, notifications
kriti_system.py          # machine perception + every whitelisted action
kriti_avatar.py          # pixel-art avatar + live HUD (blink, talk, state glow)
kriti_tools.py           # native Ollama tool definitions → [[TAG]] lines
kriti_memory.py          # long-term memory store + background fact extraction
kriti_rag.py             # knowledge base: chunker, embedder, indexer, retriever
kriti_personas.py        # persona schema, CRUD, action-gate enforcement
kriti_scheduler.py       # in-process automation scheduler
kriti_websearch.py       # DuckDuckGo search, gating, citation formatting
kriti_wakeword.py        # always-on wake-word listener (openWakeWord)
kriti_os.py              # the Kriti OS shell: SHELL and OPENSKY actions, approvals
kriti_reminders.py       # reminders for the Kriti OS shell
kriti_calc.py            # exact sums for the Kriti OS shell
os/                      # builds the bootable image (Dockerfile, services, scripts)
```

**data dir**
```
~/.life_missions/
  ├── global.json              # fund, wishlist, quests, settings
  ├── whitelist.json           # the hard ceiling — no persona can exceed this
  ├── automations.json         # scheduled jobs: trigger + persona + action(s)
  ├── websearch_config.json    # web search toggle, rate limit, safe-search level
  ├── personas/                # one JSON file per persona (general, deep_work, brain_research, …)
  ├── 2026-07-01.json          # today's tasks, completions, ai mission
  ├── 2026-06-30.json          # yesterday
  ├── ...                      # one file per day, forever
  ├── kriti_chat.json          # last 40 messages of chat history
  ├── memories.json            # long-term facts (/memory, /forget N)
  └── journal.md               # auto-appended on every day lock
```

---

## ˗ˏˋ ollama model ´ˎ˗

Default model is `gemma4`. Change in **Settings [8]** or set any model you have pulled:

```bash
ollama pull gemma4       # default, good balance
ollama pull llama3.2     # lighter, faster
ollama pull mistral      # also solid
```

---

## ˗ˏˋ perfect day = ₹100 ´ˎ˗

| task | area | ₹ |
|---|---|---|
| Complete PPL workout | Fitness | 20 |
| 2hr focused study session | Academics | 15 |
| Sleep before 1am | Habits | 10 |
| No phone first 30min after waking | Habits | 5 |
| Daily review / journal | Habits | 5 |
| AI bonus mission | varies | 10–25 |

Miss tasks → earn less. Simple.

---

## ˗ˏˋ wishlist ´ˎ˗

Pre-loaded with the actual build list:

```
PC Build  ·  Ryzen 5 7500F · MSI B850M · RTX 5060 Ti · DDR5 RAM
            Crucial T700 SSD · CM 360L Cooler · Deepcool 750W · CM Elite 490
            MSI QD-OLED 34"

Games     ·  Tekken 8 · Helldivers 2 · GTA 6

Wishlist  ·  iPhone Mini · Console
```

Every rupee you earn goes into the fund. Allocate it toward items whenever you want.

---

## ˗ˏˋ requirements ´ˎ˗

```
python      3.10+
blessed     terminal UI
requests    ollama API calls
ollama      running locally (any model)

knowledge base:
sqlite-vec          vector storage for RAG
nomic-embed-text    local embedding model (via ollama)

automations:
apscheduler         in-process scheduler

optional:
pyaudio             mic input
SpeechRecognition   STT fallback
faster-whisper      offline STT (recommended)
pyttsx3             TTS fallback (non-macOS)
ddgs                web search grounding (no API key required)

system control (OPEN_APP/CLOSE_APP/LIST_APPS always work via psutil — install it):
psutil              process listing/closing, cross-platform
pycaw, comtypes     SET_VOLUME on Windows only (pip install pycaw comtypes)
wmctrl              FOCUS_WINDOW on Linux X11 only (system package, not pip — Wayland unsupported)
xdotool             foreground-app perception on Linux X11 only (system package)
xprintidle          idle-time perception on Linux X11 only (system package)
pyperclip           CLIPBOARD_READ/CLIPBOARD_WRITE, cross-platform

wake word (optional — see kriti_wakeword.py docstring):
openwakeword        wake-phrase detection, CPU-only
pyaudio, numpy      mic streaming + audio frames

screen awareness (optional):
Pillow              screenshot capture (Windows/macOS; Linux needs grim/scrot too)
                     + a vision-capable Ollama model: ollama pull moondream
```

---

<div align="center">

```
╔══════════════════════╗
║  made with ♡         ║
║  by tanish & kriti   ║
╚══════════════════════╝
```

*₹0 in fund is a character arc, not a failure.*

</div>
