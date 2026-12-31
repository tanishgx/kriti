#!/usr/bin/env python3
"""
kriti_os.py — the Kriti OS shell: what you land in when the machine boots.

Type in plain language and Kriti does it, using a local model only. Besides
everything she can do in kriti.py, here she has two more actions:

  SHELL    run a bash command. You see the exact command and approve it, always.
  OPENSKY  hand a task to Opensky, which looks at a hidden virtual display and
           clicks and types in graphical apps. It asks before clicks and typing.

Both exist only in this front-end. The scheduler, the wake word and the normal
chat screen never offer or run them, so nothing unattended can reach a shell.
"""

import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import unicodedata

import requests

import kriti
import kriti_tools
from kriti_ui import clr, color

DEFAULT_MODEL  = os.environ.get("KRITI_MODEL", "gemma4")
DEFAULT_VISION = os.environ.get("KRITI_VISION_MODEL", "qwen3-vl:4b-instruct")
OPENSKY_BIN    = os.environ.get("KRITI_OPENSKY", "kriti-opensky")

MAX_STEPS    = 8      # model turns per request before handing control back
PAGE_WAIT    = 8      # seconds a website gets to appear before Opensky looks
OUTPUT_LIMIT = 2500   # characters of a command's output the model gets to see

PROMPT = """
You are Kriti, the shell of Tanish's Linux computer. It has no desktop: he types
a request and sees text. You are warm and direct, and brief: one or two short
sentences. Use plain text, no Markdown.

You have full use of this computer through these actions:
- SHELL runs any bash command: create, move, edit and delete files, install and
  run programs, manage services and the network, look things up on this system.
  Read a web page with: w3m -dump https://example.org
  Search the web with: w3m -dump "https://lite.duckduckgo.com/lite/?q=some+words"
- OPENSKY clicks and types in a graphical app or on a website, on a hidden screen
  with a browser, text editor, calculator and file manager. It is slow, so use it
  only when a command can't do the job. Describe the whole task in one sentence,
  with the website's address if there is one, exactly as he gave it.
The computer shows him each command and he approves or declines it there. So call
the action right away. Never ask for permission in text, never say you can't, and
never just describe the command. Nobody can type into a running command, so use
options like -y. Each command starts in the current folder; to move him to another
folder, run cd on its own.

You also keep his tasks, quests and fund. He sees them in LIVE STATUS. Mark, add
or change them only when his request is about them, and only by calling the action.
Don't bring them up otherwise.

How to work:
- Do ONE action per reply. Its result comes back to you, then you do the next one
  until everything he asked for is done. Then say what the outcome is.
- Never claim that something worked before you have seen its result.
- If he declines a command, don't try it another way. Ask what he wants.
- Answer questions, sums and writing yourself, without an action, when you can.
- You can't know today's news, weather or prices. Look them up with an action, or
  say that you couldn't.

If you have no tools to call, write the action alone on its own line instead:
[[SHELL:ls -la]]
[[OPENSKY:in the calculator work out 12*7 and read out the result]]
[[DONE:task id]]  [[UNDONE:task id]]  [[QUEST_DONE:quest id:milestone number]]
[[ADD_TASK:what to do|area|value]]  [[ADD_RECURRING:what|area|value|daily]]
[[ADD_QUEST:title|step one;step two|bonus|YYYY-MM-DD]]
[[START_POMODORO:25]]  [[REMEMBER:one short fact about him]]
Areas: Prier, BRAIN, Fitness, Academics, Habits, Wear OS. Values: 5, 10, 15, 20, 25.
"""

# Kriti's usual actions that make sense here. The ones for apps, files, clipboard
# and screen assume a desktop; SHELL and OPENSKY do those jobs.
_USUAL = {"DONE", "UNDONE", "ADD_TASK", "ADD_RECURRING", "ADD_QUEST", "QUEST_DONE",
          "START_POMODORO", "REMEMBER", "RAG_INDEX", "WEB_SEARCH", "SET_PERSONA"}

# name -> (description, argument, argument description)
_ACTIONS = {
    "SHELL":   ("Run one bash command on this computer. The user approves it first. "
                "The output comes back to you.", "command", "The bash command"),
    "OPENSKY": ("Do a task in a graphical app or website on the hidden screen.",
                "task", "The whole task in one sentence"),
}
TOOLS = [t for t in kriti_tools.TOOLS if t["function"]["name"] in _USUAL]
TOOLS += [kriti_tools._schema(n, d, [(a, "string", ad, True)])
          for n, (d, a, ad) in _ACTIONS.items()]

# A tag is one line, so a line break inside a command travels as this character.
_NEWLINE = "\ue000"
_TAG_LINE = re.compile(r"^\s*\[\[(SHELL|OPENSKY):(.*)\]\]\s*$")
# Small models now and then write "SHELL ls -la" and forget the brackets.
_BARE_LINE = re.compile(r"^\s*`*(SHELL|OPENSKY)[: ]\s*([^`]+?)`*\s*$")


def to_tag(name, args):
    """Tool call -> tag line, for our two actions and all of Kriti's usual ones."""
    if name not in _ACTIONS:
        return kriti_tools.tool_call_to_tag(name, args)
    value = args.get(_ACTIONS[name][1]) if isinstance(args, dict) else None
    if not isinstance(value, str) or not value.strip():
        return None
    return f"[[{name}:{value.strip().replace(chr(10), _NEWLINE)}]]"


def split_actions(reply):
    """Take our actions out of a reply. Returns (rest of the reply, [(name, payload)])."""
    rest, actions = [], []
    for line in reply.splitlines():
        m = _TAG_LINE.match(line)
        if m and m.group(2).strip():
            actions.append((m.group(1), m.group(2).strip().replace(_NEWLINE, "\n")))
        else:
            rest.append(line)
    m = _BARE_LINE.match(reply.rstrip().rpartition("\n")[2]) if not actions else None
    if m:
        actions.append((m.group(1), m.group(2)))
        rest = reply.rstrip().splitlines()[:-1]
    return "\n".join(rest), actions


def permitted(action, persona):
    """A persona that lists its actions must list SHELL and OPENSKY too.
    "*" or no persona allows them."""
    if persona is None:
        return True
    allowed = persona.get("allowed_actions", ["*"])
    return "*" in allowed or action in allowed


# ── Terminal safety ───────────────────────────────────────────────────────────

def hidden_characters(text):
    """True if text has characters that could make the terminal show something
    other than what runs (escape codes, carriage returns, bidi overrides…)."""
    return any(unicodedata.category(c) in ("Cc", "Cf", "Co", "Cs", "Zl", "Zp")
               for c in text if c not in "\n\t")


def printable(text):
    return "".join(c for c in text if c in "\n\t" or not hidden_characters(c))


# Not a safety check, since a command can do harm in endless other ways. It only
# makes the usual ones hard to approve by habit.
_WARNINGS = [
    (re.compile(r"\b(rm|shred|wipefs|mkfs[.\w]*|[sg]?fdisk|sgdisk|parted|truncate)\b"
                r"|\bdd\b.*\bof=|>\s*/dev/(sd|nvme|vd|hd|mmcblk)|\bfind\b.*\s-delete\b"
                r"|\bgit\s+(reset\s.*--hard|clean)\b", re.S),
     "This deletes or overwrites things for good."),
    (re.compile(r"\b(curl|wget)\b.*\|\s*(sudo\s+)?(ba|z)?sh\b", re.S),
     "This runs a script straight from the internet."),
    (re.compile(r"\bsudo\b"), "This runs with full control of the computer."),
]


def warnings(command):
    return [text for pattern, text in _WARNINGS if pattern.search(command)]


def approve(action, payload):
    """Ask on the terminal. Only a yes typed after the question appeared counts."""
    if hidden_characters(payload):
        print(color("  ✗ Refused: it contains hidden characters.", "red"))
        return False
    if not sys.stdin.isatty():
        return False
    label = "Run this command?" if action == "SHELL" else "Hand this to Opensky?"
    print(color(f"\n  {label}", "yellow"))
    for line in payload.split("\n"):
        print("    " + color(line, "bold"))
    for text in warnings(payload) if action == "SHELL" else []:
        print(color(f"  ! {text}", "red"))
    try:
        import termios
        termios.tcflush(sys.stdin, termios.TCIFLUSH)   # drop keys typed earlier
    except Exception:
        return False
    try:
        return input(color("  [y/N] ", "yellow")).strip().lower() in ("y", "yes")
    except (EOFError, KeyboardInterrupt):
        print()
        return False


# ── Running things ────────────────────────────────────────────────────────────

_ONLY_CD = re.compile(r"^\s*cd(\s+[^;&|<>\n]+)?\s*$")


def run_shell(command):
    """Run an approved command, showing its output live. Returns (exit code, output)."""
    if _ONLY_CD.match(command):     # a child's cd would be lost, so ask bash where it leads
        proc = subprocess.run(["bash", "-c", f"{command.strip()} >/dev/null && pwd"],
                              stdin=subprocess.DEVNULL, capture_output=True,
                              text=True, errors="replace")
        if proc.returncode == 0:
            os.chdir(proc.stdout.rstrip("\n"))
        text = f"now in {os.getcwd()}\n" if proc.returncode == 0 else proc.stderr
        print("  " + printable(text), end="")
        return proc.returncode, text

    tail, lines, listening = "", 0, True
    proc = subprocess.Popen(["bash", "-c", command], stdin=subprocess.DEVNULL,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            text=True, errors="replace")

    def read():
        nonlocal tail, lines
        for line in proc.stdout:
            if listening:
                print("  " + printable(line), end="", flush=True)
                tail = (tail + line)[-OUTPUT_LIMIT:]
                lines += 1

    # A program left running in the background keeps the output open. So wait for
    # the command, not for the end of its output, and let the thread read on.
    reader = threading.Thread(target=read, daemon=True)
    reader.start()
    try:
        code = proc.wait()
        seen = -1
        while reader.is_alive() and seen != lines:
            seen = lines
            reader.join(0.3)
        if reader.is_alive():
            tail += "\n(something is still running in the background)"
        return code, tail
    except KeyboardInterrupt:
        proc.terminate()
        proc.wait()
        print(color("\n  stopped", "dim"))
        return 130, tail + "\n(stopped by the user)"
    finally:
        listening = False


def small_memory():
    """Both models and a browser need about 15 GB, too much for a 16 GB computer."""
    try:
        import psutil
        return psutil.virtual_memory().total < 20 * 1024 ** 3
    except Exception:
        return False


def unload(state, model):
    """Have Ollama free a model's memory. It loads again by itself when needed."""
    try:
        requests.post(state.get("ollama_host", "http://localhost:11434") + "/api/generate",
                      json={"model": model, "keep_alive": 0}, timeout=30)
    except requests.RequestException:
        pass


_last_page = None    # the address opened last
_ADDRESS = re.compile(r"https?://[^\s'\"<>]+[^\s'\"<>.,;:!?)]")


def open_page(task):
    """Open the website a task names, so that Opensky needn't spend several slow
    steps on finding the address bar. Returns the task, with a note if it did.
    Raises requests.RequestException if the website can't be reached."""
    global _last_page
    m = _ADDRESS.search(task)
    if not m or not shutil.which("xdg-open"):
        return task
    note = "\n(The page is already open in the browser on the screen.)"
    # Opening the same page again would lose what the last task did on it.
    if m.group() == _last_page and subprocess.call(
            ["pgrep", "-u", str(os.getuid()), "epiphany"], stdout=subprocess.DEVNULL) == 0:
        return task + note
    requests.get(m.group(), stream=True, timeout=15).close()
    _last_page = m.group()
    print(color(f"  opening {printable(m.group())}", "dim"))
    subprocess.Popen(["xdg-open", m.group()], stdin=subprocess.DEVNULL, start_new_session=True,
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(PAGE_WAIT)
    return task + note


def run_opensky(task, state):
    """Give one task to Opensky. It asks for approval on /dev/tty by itself.
    Returns (ok, final answer or error)."""
    model, chat = state.get("vision_model") or DEFAULT_VISION, state.get("ollama_model")
    if not shutil.which(OPENSKY_BIN):
        return False, "Opensky isn't installed here (it comes with the Kriti OS image)."
    ok, final = False, "Opensky stopped without an answer."
    try:
        task = open_page(task)
    except requests.RequestException as e:
        return False, f"The website can't be reached ({type(e).__name__}). Is the address right, and is the computer online?"
    swap = small_memory() and model != chat
    if swap:
        unload(state, chat)
    proc = subprocess.Popen([OPENSKY_BIN, "--model", model, "--json", "--", task],
                            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, text=True)
    try:
        for line in proc.stdout:
            try:
                event = json.loads(line)
            except ValueError:
                continue
            kind = event.get("type")
            if kind == "status":
                print(color("  opensky · " + printable(event.get("text", "")), "dim"))
            elif kind == "action":
                steps = ", ".join(str(s.get("action")) for s in event.get("steps", []))
                print(color("  opensky · " + printable(steps), "cyan"))
            elif kind == "done":
                ok, final = True, event.get("text", "") or "Done"
            elif kind == "error":
                ok, final = False, event.get("message", "")
                if final.startswith("Missing local model response"):
                    final = "Opensky's model had no answer. Maybe the screen isn't what it expected."
        proc.wait()
    except KeyboardInterrupt:
        proc.wait()   # Ctrl+C reached Opensky too; let it finish its current step
        return False, "Stopped by the user."
    finally:
        if swap:
            unload(state, model)
    return ok, final


def perform(action, payload, state, untrusted):
    """Approve and run one action. Returns (the result text the model reads next, ok)."""
    # Opensky asks before each click or keystroke itself. Text from a command, a
    # website or the screen may have suggested this one, so then ask here as well.
    if (action == "SHELL" or untrusted) and not approve(action, payload):
        print(color("  ✗ Not run.", "dim"))
        return f"{action} was NOT run: the user declined it.", False
    if action == "SHELL":
        code, output = run_shell(payload)
        print(color(f"  exit {code}", "dim" if code == 0 else "red"))
        body = f"$ {payload}\n{printable(output).strip() or '(no output)'}\n(exit code {code})"
        return kriti.untrusted_block("COMMAND RESULT", body), code == 0
    ok, text = run_opensky(payload, state)
    print(color("  " + ("✓ " if ok else "✗ ") + printable(text), "bright_green" if ok else "red"))
    result = kriti.untrusted_block("OPENSKY RESULT", f"{'Finished' if ok else 'Failed'}: {text}")
    if ok:
        result += "\nThis is what Opensky says. It can be wrong, so tell the user to check it."
    return result, ok


# ── One request ───────────────────────────────────────────────────────────────

class ReplyPrinter:
    """Prints streamed text, holding back [[ACTION]] lines and runs of blank lines."""

    def __init__(self):
        self.line = ""
        self.shown = 0
        self.breaks = 0     # line breaks not printed yet

    def _show(self):
        if self.line.lstrip().startswith("[["):
            return
        text = self.line[self.shown:]
        if text.strip("\n"):
            print("\n" * min(self.breaks, 2) + text.rstrip("\n"), end="", flush=True)
            self.breaks = 0
        if text.endswith("\n") and self.line.strip() or text == "\n":
            self.breaks += 1
        self.shown = len(self.line)

    def __call__(self, token):
        for ch in printable(token):
            self.line += ch
            if ch != "\n" and "[[".startswith(self.line.lstrip()[:2]):
                continue            # might still turn into a tag
            self._show()
            if ch == "\n":
                self.line, self.shown = "", 0

    def end(self):
        self._show()
        print()


# The app whitelist in the status is about actions that don't exist here.
_WHITELIST = re.compile(r"\nWHITELIST \(.*?\n- Searchable[^\n]*\n", re.S)


def web_search_on(persona):
    if not kriti._WEBSEARCH_AVAILABLE:
        return False
    web = kriti.kriti_websearch
    return web.load_config().get("enabled", True) and web.persona_allows_web(persona)


def prepare(state, text):
    """What a request starts with: (system prompt, live status, untrusted, persona, tools).

    The status holds the time, so it changes with every request. It goes with the
    request and not in the system prompt: a model on a processor needs long to
    read, and only skips what is the same as last time.
    """
    persona, system = None, PROMPT
    if kriti._PERSONAS_AVAILABLE:
        persona = kriti.kriti_personas.get_active_persona()
        system = kriti.kriti_personas.compose_system_prompt(PROMPT, persona)
    offered = [t for t in TOOLS if permitted(t["function"]["name"], persona)]
    if not web_search_on(persona):
        offered = [t for t in offered if t["function"]["name"] != "WEB_SEARCH"]
    content, untrusted = kriti.build_turn_system_prompt(state, text)
    _, mark, status = content.partition("\nLIVE STATUS (")
    status = _WHITELIST.sub("\n", mark + status) + f"\nCurrent folder: {os.getcwd()}\n"
    return system, status, untrusted, persona, offered


def ask_model(state, messages, offered, **options):
    for last_try in (False, True):
        try:
            # Thinking first is slow on a processor, and the steps are small ones.
            return kriti.call_kriti_stream(
                messages, state.get("ollama_host", "http://localhost:11434"),
                state["ollama_model"], print_output=False, tool_mode="hybrid", tools=offered,
                to_tag=to_tag, think=False, timeout=600, **options)
        except requests.HTTPError as e:
            # A server error means the model died, usually because memory ran out.
            if last_try or e.response is None or e.response.status_code < 500:
                raise
            print(color("the model stopped, starting it again…", "dim"))


_warming = None   # the warm-up thread, once started


def warm_up(state):
    """Load the model and have it read Kriti's long instructions while the user is
    still settling in. Ollama keeps what it read, so the first answer is faster."""
    try:
        system, _, _, _, offered = prepare(state, "")
        stop = threading.Event()
        ask_model(state, [{"role": "system", "content": system},
                          {"role": "user", "content": "Say ok."}],
                  offered, on_token=lambda _t: stop.set(), stop_event=stop)
    except Exception:
        pass   # the first real request reports what's wrong


# The conversation, including commands and their output. It's not in Kriti's usual
# chat file: her chat screen would take that output for the user's own words.
# The model copies the form of what it sees here, so actions are kept exactly as
# they were called. A made-up note such as "(ran rm x)" taught it to write that
# note, and claim success, without running anything.
CHAT_FILE    = os.path.join(kriti.SAVE_DIR, "kriti_os_chat.json")
CHAT_KEEP    = 16     # messages
RESULT_KEEP  = 600    # characters of an old result
# The model reads 8192 tokens at most, and Ollama silently drops what's over. Her
# instructions take about 1600, and an answer that writes a file needs room too.
CONVERSATION_LIMIT = 5000   # tokens


def load_chat():
    try:
        with open(CHAT_FILE) as f:
            messages = json.load(f)
        return [m for m in messages if m["role"] in ("user", "assistant") and m["content"]]
    except (OSError, ValueError, KeyError, TypeError):
        return []


def save_chat(messages):
    kept = messages[-CHAT_KEEP:]
    while kept and kept[0]["role"] != "user":
        kept.pop(0)
    os.makedirs(kriti.SAVE_DIR, exist_ok=True)
    with open(CHAT_FILE, "w") as f:
        json.dump(kept, f, indent=2)


def shorten(result):
    if len(result) <= RESULT_KEEP:
        return result
    half = RESULT_KEEP // 2
    return result[:half] + "\n…\n" + result[-half:]


# Gemma takes one token per digit and sign, and about one per short word.
_TOKEN = re.compile(r"[^\W\d_]{1,6}|\d|_|[^\w\s]|\n+")


def tokens(text):
    """Roughly how many tokens a text is. Measured: at most 15% too low."""
    return len(_TOKEN.findall(text))


_AFTER_RESULT = "\nThat is the result, not a new request. "


def fit(messages):
    """Make a conversation fit the model: shorten old results, then drop the oldest
    messages. The system prompt and the last message, which holds or repeats the
    request, always stay whole."""
    def size():
        return sum(tokens(m["content"]) for m in messages[1:])
    for m in messages[1:-1]:
        if size() <= CONVERSATION_LIMIT:
            return
        if m["role"] == "user" and m["content"].startswith("\n<<<UNTRUSTED"):
            m["content"] = shorten(m["content"].partition(_AFTER_RESULT)[0])
    while len(messages) > 2 and (size() > CONVERSATION_LIMIT or messages[1]["role"] != "user"):
        del messages[1]


def request(state, text):
    """Work on one request until Kriti stops asking for actions."""
    if _warming is not None and _warming.is_alive():
        print(color("  waking up the model — only slow right after a start…", "dim"))
        _warming.join()
    system, status, untrusted, persona, offered = prepare(state, text)
    history  = load_chat()
    untrusted = untrusted or any("<<<UNTRUSTED" in m["content"] for m in history)
    messages = [{"role": "system", "content": system}, *history,
                {"role": "user", "content": f"{status}\nMY REQUEST: {text}"}]
    record = [*history, {"role": "user", "content": text}]   # what the next request sees

    fit(messages)
    worked = None    # the last action, if it succeeded
    for _ in range(MAX_STEPS):
        print(color("  kriti › ", "magenta"), end="", flush=True)
        out = ReplyPrinter()
        reply = ask_model(state, messages, offered, on_token=out)
        out.end()

        rest, actions = split_actions(reply)
        if actions and "[[" not in reply:   # keep the right form, she copies what she sees
            reply = f"{rest}\n[[{actions[0][0]}:{actions[0][1]}]]"
        _, notes, pending = kriti.parse_kriti_actions(
            rest, state, confirm=kriti._confirm_action if untrusted else None)
        for note in notes:
            print(note)
        for p in pending:
            if p["type"] == "pomodoro":
                kriti._run_pomodoro_session(p["minutes"], state)
        record.append({"role": "assistant", "content": reply.strip() or "(no reply)"})
        found = None if actions else state.pop("_web_results", None)
        if not actions and not found:
            break

        # One at a time, so she sees each result before deciding what's next.
        action, payload = actions[0] if actions else ("WEB_SEARCH", "")
        if found:
            result = kriti.untrusted_block("WEB SEARCH RESULTS",
                                           kriti.kriti_websearch.format_web_results(found))
        elif actions[0] == worked:
            # Small models sometimes repeat a step. Remind her once before asking him.
            result, worked = (f"You just did this {action} and it worked, so it wasn't run again. "
                              "Only if he wants it done twice, call it again."), None
        elif permitted(action, persona):
            result, ok = perform(action, payload, state, untrusted)
            worked = actions[0] if ok else None
        else:
            result = f"{action} is not allowed for the active persona."
            print(color("  ✗ " + result, "red"))
        untrusted = True
        record.append({"role": "user", "content": shorten(result)})
        save_chat(record)   # so nothing is lost if the next step is interrupted
        messages.append({"role": "assistant", "content": reply.strip()})
        messages.append({"role": "user", "content":
                         f"{result}{_AFTER_RESULT}My request was: {text}\n"
                         "Take the next action if something is left to do. "
                         "Otherwise tell me the outcome in one or two sentences."})
        fit(messages)
    else:
        print(color(f"  Paused after {MAX_STEPS} steps. Say \"continue\" to go on.", "yellow"))

    save_chat(record)
    kriti.save_state(state)


class ConsoleOutput:
    """stdout for a bare Linux text console, whose fonts have no rupee sign."""

    def __init__(self, stream):
        self._stream = stream

    def write(self, text):
        return self._stream.write(text.replace("₹", "Rs "))

    def __getattr__(self, name):
        return getattr(self._stream, name)


# ── The prompt loop ───────────────────────────────────────────────────────────

HELP = """
  Just type what you want. Kriti works it out and asks before running anything.

    !command      run a command yourself        !          open a bash shell
    cd FOLDER     change folder                 /do TASK   give a task to Opensky
    /life         missions, fund, quests…       /status    machine and model status
    /new          forget this conversation      /clear     clear the screen
    /reboot       restart                       /off       shut down
    /update       get the newest Kriti (your files and models stay)
    /exit         leave to a plain shell        Ctrl+C     stop what's happening
"""


def model_status(state):
    host = state.get("ollama_host", "http://localhost:11434")
    try:
        r = requests.get(f"{host}/api/tags", timeout=3)
        r.raise_for_status()
        names = [m["name"] for m in r.json().get("models", [])]
    except (requests.RequestException, ValueError):
        return color("  model service isn't running — try: !systemctl status ollama", "red")
    want = state["ollama_model"]
    if want in names or f"{want}:latest" in names:
        return color(f"  model {want} · local, offline", "bright_green")
    text = f"  model {want} isn't installed. Installed: {', '.join(names) or 'none'}"
    if shutil.which("kriti-model"):
        text += ("\n  To download it, connect to the internet (!nmtui for Wi-Fi), then type"
                 "\n  !sudo kriti-model" + ("" if want == DEFAULT_MODEL else f" {want}"))
    return color(text, "red")


def run_yourself(command):
    """A command the user typed: gets the real terminal, so editors and sudo work."""
    try:
        code = subprocess.call(["bash", "-c", command] if command else ["bash"])
        if command and code:
            print(color(f"  exit {code}", "red"))
    except KeyboardInterrupt:
        print()


def change_folder(path):
    try:
        os.chdir(os.path.expanduser(path or "~"))
    except OSError as e:
        print(color(f"  ✗ {e.strerror}: {path}", "red"))


def handle(line, state):
    """Handle one typed line. Returns False to leave."""
    word, _, rest = line.partition(" ")
    rest = rest.strip()
    if line.startswith("!"):
        command = line[1:].strip()
        if re.fullmatch(r"cd(\s+\S+)?", command):   # a child's cd wouldn't stick
            change_folder(command[2:].strip())
        else:
            run_yourself(command)
    elif word == "cd":
        change_folder(rest)
    elif word in ("/help", "help", "?"):
        print(HELP)
    elif word == "/do":
        if rest:
            ok, text = run_opensky(rest, state)
            print(color("  " + ("✓ " if ok else "✗ ") + printable(text),
                        "bright_green" if ok else "red"))
        else:
            print(color("  Usage: /do on https://example.org click More information and read out the heading", "dim"))
    elif word == "/life":
        kriti.main_menu(state)
        clr()
    elif word == "/status":
        print(model_status(state))
        print(kriti.format_system_status(kriti.get_system_status()))
    elif word == "/new":
        save_chat([])
        print(color("  ✦ Fresh start.", "magenta"))
    elif word == "/clear":
        clr()
    elif word in ("/reboot", "/off"):
        kriti.save_state(state)
        run_yourself("systemctl reboot" if word == "/reboot" else "systemctl poweroff")
    elif word == "/update":
        run_yourself("sudo kriti-update")
    elif word in ("/exit", "exit", "/quit"):
        return False
    elif word.startswith("/") and "/" not in word[1:]:
        print(color(f"  Unknown command {word}. /help lists them.", "red"))
    else:
        try:
            request(state, line)
        except KeyboardInterrupt:
            print(color("\n  stopped", "dim"))
        except requests.exceptions.ConnectionError:
            print("\n" + model_status(state))
        except requests.RequestException as e:
            print(color(f"\n  ✗ {e}", "red"))
    return True


def main():
    global _warming
    try:
        import readline  # noqa: F401 — arrow keys and history for input()
    except ImportError:
        pass
    if os.environ.get("TERM") == "linux":
        sys.stdout = ConsoleOutput(sys.stdout)
        kriti._AVATAR_AVAILABLE = False   # 16 colours turn her portrait into noise
    state = kriti.load_state()
    state.setdefault("ollama_model", DEFAULT_MODEL)
    state.setdefault("vision_model", DEFAULT_VISION)
    if kriti._PERSONAS_AVAILABLE:
        kriti.kriti_personas.bootstrap_default_personas()
    try:
        kriti.start_services(state)
        clr()
        print(color("\n  KRITI OS", "magenta") + color("  ·  type what you want, or /help", "dim"))
        print(model_status(state) + "\n")
        _warming = threading.Thread(target=warm_up, args=(dict(state),), daemon=True)
        _warming.start()
        while True:
            here = os.getcwd().replace(os.path.expanduser("~"), "~", 1)
            try:
                line = input(f"{here} › ").strip()
            except KeyboardInterrupt:
                print()
                continue
            except EOFError:
                break
            if line and not handle(line, state):
                break
    finally:
        kriti.stop_services()
        kriti.save_state(state)
    print(color("  Type kriti to come back.", "dim"))


if __name__ == "__main__":
    main()
