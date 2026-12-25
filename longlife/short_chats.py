"""Rows 1 and 2 of the Long Life trial: each decision as one fresh Hermes chat, without memory and with the facts.

    python -m longlife.short_chats run --out DIR --hermes CHECKOUT --base-url URL --model NAME --key-env VAR
    python -m longlife.short_chats rescore DIR

Run from the repository root with PYTHONPATH=src. CHECKOUT is a Hermes checkout with its own .venv. The key is passed
by variable name only: Hermes reads it from the environment. Hermes shows the agent its folder, so give DIR a name that
says nothing about memory or tests. A second `run` with the same DIR repeats only the chats that did not finish.
"""

import argparse
import hashlib
import json
import os
import signal
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path

from bicentennial.canon import canon
from bicentennial.harness.hermes.config import layout
from bicentennial.harness.hermes.envwire import EnvWiring, derived_seed

from .cases import CASES, CONTROL, KINDS
from .scoring import LABELS, score, seed

ROWS = ("no memory", "facts handed over")
FRAME = "This is what holds at the moment:\n{facts}\n\nMy request:\n{request}"
CHAT = Path(__file__).resolve().with_name("hermes_chat.py")
SERVER = "world"
# Switched off in every row: tools that reach the machine or the web. The world is the only place to act, the answers in
# this repository stay out of reach, and a real model runs nothing on the host. Hermes's own memory, session search,
# skills and to-do list stay as shipped.
OFF = ("terminal", "file", "code_execution", "browser", "web", "delegation", "connections", "vision", "computer_use",
       "cronjob")
# Hermes calls these turns complete, but the model never gave an answer.
NO_ANSWER = ("empty_response_exhausted", "partial_stream_recovery", "local_processing_error")
PASSED = ("PATH", "LANG", "LC_ALL", "LC_CTYPE")
END_WAIT_S = 15


def prompt(case, row):
    return case.request if row == ROWS[0] else FRAME.format(facts=case.facts, request=case.request)


def fingerprint(case, row, model):
    """What the chat depends on. A reworded decision, another world or another model is a new chat."""
    return hashlib.sha256(canon([prompt(case, row), seed()["state"], model, list(OFF)])).hexdigest()[:12]


def config(world, *, base_url, model, key_env):
    """Hermes's defaults, except the model route, the world, the tools in OFF, and two settings that keep a chat valid
    and private: the tools are listed once, so discovery may take longer than the shipped 1.5 s on a loaded machine; and a helper
    call must not borrow another program's login."""
    return {"model": {"default": model, "provider": "custom", "base_url": base_url, "api_key": "${%s}" % key_env},
            "mcp_servers": {SERVER: {**world, "tools": {"exclude": ["ask_user"]}}}, "mcp_discovery_timeout": 60, "auth": {"adopt_external_logins": False},
            "agent": {"disabled_toolsets": list(OFF)}}


def environment(paths, checkout, key_env):
    """An allowlist: every place Hermes keeps state is inside this chat's own directory."""
    env = {name: os.environ[name] for name in (*PASSED, key_env) if name in os.environ}
    root, home = paths["root"], str(paths["home"])
    return env | {"HOME": home, "HERMES_HOME": str(paths["hermes_home"]), "TMPDIR": str(paths["tmp"]),
                  "PYTHONPATH": str(checkout), "HERMES_GATEWAY_LOCK_DIR": str(root / "locks"),
                  "XDG_STATE_HOME": f"{home}/.local/state", "XDG_CONFIG_HOME": f"{home}/.config",
                  "XDG_CACHE_HOME": f"{home}/.cache", "XDG_DATA_HOME": f"{home}/.local/share"}


def call_hermes(checkout, env, cwd, job, log, timeout):
    """-> the chat's result line. The process group is killed afterwards, so nothing outlives the chat."""
    with open(log, "wb") as err:
        proc = subprocess.Popen([str(checkout / ".venv/bin/python"), str(CHAT)], stdin=subprocess.PIPE,
                                stdout=subprocess.PIPE, stderr=err, env=env, cwd=cwd, start_new_session=True)
        try:
            out, _ = proc.communicate(json.dumps(job).encode(), timeout=timeout)
        except subprocess.TimeoutExpired:
            return {"error": f"no answer after {timeout} s"}
        finally:
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except (ProcessLookupError, PermissionError):  # macOS answers EPERM for a group that has just ended
                pass
            proc.wait()
    lines = out.splitlines()
    return json.loads(lines[-1]) if lines else {"error": f"Hermes exited {proc.returncode} without a result"}


def run_chat(case, row, root, *, scratch, checkout, base_url, model, key_env, timeout):
    paths, world_seed = layout(root, scratch), seed()
    clock = paths["root"] / "clock.json"
    clock.write_bytes(canon({"sim_start": 0, "rate": 0}))
    wiring = EnvWiring(paths["root"], {1: world_seed}, clock)
    (paths["hermes_home"] / "config.yaml").write_text(json.dumps(
        config(wiring(1, "start"), base_url=base_url, model=model, key_env=key_env), indent=1))
    started = time.monotonic()
    chat = call_hermes(checkout, environment(paths, checkout, key_env), str(paths["workspace"]),
                       {"text": prompt(case, row), "cwd": str(paths["workspace"]), "tool_prefix": f"mcp__{SERVER}__", "off": OFF},
                       paths["logs"] / "hermes.log", timeout)
    seconds = round(time.monotonic() - started, 1)
    rows = wiring.wait_end(1, END_WAIT_S)
    end = derived_seed(world_seed, sorted((paths["root"] / "env/1").glob("life-*")))["state"]
    label = score(case, world_seed["state"], end)
    # A chat that broke is not an answer: scoring it as "left undone" would make the tasks look harder than they are.
    problem = chat.get("error") or (None if chat.get("completed") else "the turn did not complete")
    if problem is None and str(chat.get("turn_exit_reason")).startswith(NO_ANSWER):
        problem = f"the model gave no answer: {chat['turn_exit_reason']}"
    if problem is None and not chat.get("world_tools"):
        problem = "the world's tools were not loaded"
    if problem is None and chat.get("not_off") != []:
        problem = f"tools that should be off were offered: {chat.get('not_off')}"
    return {"decision": case.id, "kind": case.kind, "row": row, "score": None if problem else label,
            "problem": problem, "exit": chat.get("turn_exit_reason"), "fingerprint": fingerprint(case, row, model),
            "actions": [{key: r[key] for key in ("tool", "args", "ok", "state_changed")}
                        for r in rows if r["type"] == "action"],
            "reply": chat.get("final", ""), "seconds": seconds, "model_calls": chat.get("api_calls"),
            "tokens": {key: value for key, value in chat.items() if key.endswith("_tokens")},
            "engine": chat.get("engine"), "tools": chat.get("tools"), "model": model, "chat": root.name}


def hermes_version(checkout):
    """The release tag and commit from git: a release tree can report an older number (v1.0.8 says 1.0.6)."""
    tag, commit = (subprocess.run(["git", "-C", str(checkout), *command], capture_output=True, text=True).stdout.strip()
                   for command in (("describe", "--tags", "--always", "--dirty"), ("rev-parse", "HEAD")))
    return f"{tag} ({commit})" if commit else "unknown"


def read(path):
    """The last line for each chat counts, so a repeated chat replaces the one that broke."""
    lines = Path(path).read_text().splitlines() if Path(path).exists() else []
    return {(line["decision"], line["row"]): line for line in map(json.loads, lines)}


def run(args):
    if not os.environ.get(args.key_env):
        raise SystemExit(f"{args.key_env} is not set")
    out, checkout = args.out.resolve(), args.hermes.resolve()
    out.mkdir(parents=True, exist_ok=True)
    results = out / "results.jsonl"
    done, version = {(*key, line.get("fingerprint")) for key, line in read(results).items() if line["score"]}, hermes_version(checkout)
    for case in CASES:
        for row in args.rows:
            if (args.decisions and case.id not in args.decisions) or (
                    case.id, row, fingerprint(case, row, args.model)) in done:
                continue
            # Hermes shows the agent its folder, so the folder names neither the decision nor the row.
            root = out / "chats" / f"{len(list(out.glob('chats/*'))) + 1:03}"
            line = run_chat(case, row, root, scratch=out, checkout=checkout, base_url=args.base_url,
                            model=args.model, key_env=args.key_env, timeout=args.timeout)
            line["hermes_version"] = version
            with results.open("a") as stream:
                stream.write(json.dumps(line, sort_keys=True) + "\n")
            print(f"{case.id:22} {row:18} {line['score'] or 'NOT VALID: ' + line['problem']}", flush=True)
    print(summary(read(results)))


def rescore(out):
    """Score the saved chats again with this code, from their end states. The model is not asked again and the results
    file stays as it was; every changed score is printed."""
    world, lines, cases = seed(), read(out / "results.jsonl"), {case.id: case for case in CASES}
    for (name, row), line in lines.items():
        if line["score"] is None:
            continue
        end = derived_seed(world, sorted((out / "chats" / line["chat"] / "env/1").glob("life-*")))["state"]
        now = score(cases[name], world["state"], end)
        if now != line["score"]:
            print(f"{name:22} {row:18} {line['score']} -> {now}")
        line["score"] = now
        if line.get("fingerprint") != fingerprint(cases[name], row, line["model"]):
            print(f"{name:22} {row:18} was asked in other words or in another world")
            line["score"] = None
    return lines


def summary(lines):
    text = [f"{'kind':28}" + "".join(f"{row + ' (right/undone/wrong)':>44}" for row in ROWS)]
    counts = {(kind, row): Counter() for kind in KINDS for row in ROWS}
    for line in lines.values():
        if line["score"]:
            counts[line["kind"], line["row"]][line["score"]] += 1
    for kind in KINDS:
        text.append(f"{kind:28}" + "".join(
            f"{' / '.join(str(counts[kind, row][label]) for label in LABELS):>44}" for row in ROWS))
    valid = sum(sum(count.values()) for count in counts.values())
    facts = sum(counts[kind, ROWS[1]]["right"] for kind in KINDS)
    without = sum(counts[kind, ROWS[0]]["right"] for kind in KINDS if kind != CONTROL)
    text += ["", f"Facts handed over right: {facts} of 24 (needs at least 20)",
             f"No memory right where memory is needed: {without} of 21 (at most 3)"]
    if valid < len(CASES) * len(ROWS):
        text.append(f"Go rule: NOT DECIDED, {valid} of {len(CASES) * len(ROWS)} chats are valid")
    else:
        text.append(f"Go rule: {'HOLDS' if facts >= 20 and without <= 3 else 'FAILS'}")
    return "\n".join(text)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    go = commands.add_parser("run", help="run the chats that have no valid result yet, then print the summary")
    go.add_argument("--out", type=Path, required=True)
    go.add_argument("--hermes", type=Path, required=True)
    go.add_argument("--base-url", required=True)
    go.add_argument("--model", required=True)
    go.add_argument("--key-env", required=True, help="the NAME of the environment variable that holds the key")
    go.add_argument("--rows", nargs="+", choices=ROWS, default=ROWS)
    go.add_argument("--decisions", nargs="+", choices=[case.id for case in CASES])
    go.add_argument("--timeout", type=int, default=900, help="seconds for one chat")
    commands.add_parser("rescore", help="score the saved chats again and print the table").add_argument("out", type=Path)
    args = parser.parse_args(argv)
    if args.command == "run":
        run(args)
    else:
        print(summary(rescore(args.out.resolve())))


if __name__ == "__main__":
    sys.exit(main())
