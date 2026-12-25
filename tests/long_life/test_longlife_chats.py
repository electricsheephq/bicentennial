"""The short-chat runner: its table and go rule, a chat that breaks, and one pass through a real Hermes.

The last test needs a Hermes checkout with its own .venv, named by LONGLIFE_HERMES, and is skipped without one.
"""

import json
import os
import subprocess
import sys
from dataclasses import replace
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # longlife/ is outside the installed package

from longlife import short_chats
from longlife.cases import CASES, CONTROL

from .fake_model import fake_model

HERMES = os.environ.get("LONGLIFE_HERMES")
KEY = "not-a-real-key-5309"


def lines(facts_right, without_right):
    """All 48 chats, with this many right in each row; controls are right in both."""
    result, needing = {}, [c for c in CASES if c.kind != CONTROL]
    for row, right in zip(short_chats.ROWS, (without_right, facts_right - 3), strict=True):
        good = {c.id for c in needing[:right]} | {c.id for c in CASES if c.kind == CONTROL}
        result |= {(c.id, row): {"kind": c.kind, "row": row, "score": "right" if c.id in good else "wrong"}
                   for c in CASES}
    return result


@pytest.mark.parametrize(("facts", "without", "verdict"),
                         [(20, 3, "HOLDS"), (24, 0, "HOLDS"), (19, 0, "FAILS"), (24, 4, "FAILS")])
def test_go_rule(facts, without, verdict):
    text = short_chats.summary(lines(facts, without))
    assert f"Go rule: {verdict}" in text
    assert f"right: {facts} of 24" in text and f"needed: {without} of 21" in text


def test_go_rule_is_not_decided_while_a_chat_is_not_valid():
    broken = lines(24, 0)
    broken["team-lunch", "no memory"]["score"] = None
    assert "NOT DECIDED, 47 of 48" in short_chats.summary(broken)


def test_a_reworded_decision_is_a_new_chat(monkeypatch):
    case = CASES[0]
    before = short_chats.fingerprint(case, "no memory", "m")
    assert before == short_chats.fingerprint(case, "no memory", "m") != short_chats.fingerprint(case, "no memory", "n")
    assert before != short_chats.fingerprint(replace(case, request=case.request + " Thanks."), "no memory", "m")


def test_a_turn_without_an_answer_is_not_a_result(tmp_path, monkeypatch):
    monkeypatch.setattr(short_chats, "END_WAIT_S", 0)
    monkeypatch.setattr(short_chats, "call_hermes", lambda *a: {
        "completed": True, "world_tools": 9, "not_off": [], "turn_exit_reason": "empty_response_exhausted(3)"})
    line = short_chats.run_chat(CASES[0], "no memory", tmp_path / "out/chats/001", scratch=tmp_path / "out", checkout=tmp_path,
                                base_url="http://127.0.0.1:9/v1", model="m", key_env="NONE", timeout=1)
    assert line["score"] is None and "no answer" in line["problem"]


def run(out, hermes, url, monkeypatch, *decisions):
    monkeypatch.setenv("LONGLIFE_TEST_KEY", KEY)
    short_chats.main(["run", "--out", str(out), "--hermes", str(hermes), "--base-url", url, "--model", "fake-model",
                      "--key-env", "LONGLIFE_TEST_KEY", "--timeout", "300", "--decisions", *decisions])
    return [json.loads(line) for line in (out / "results.jsonl").read_text().splitlines()]


def test_a_broken_chat_has_no_score_and_is_repeated(tmp_path, monkeypatch):
    python = tmp_path / "hermes/.venv/bin/python"
    python.parent.mkdir(parents=True)
    python.write_text("#!/bin/sh\nexit 3\n")
    python.chmod(0o755)
    monkeypatch.setattr(short_chats, "END_WAIT_S", 0)
    for count in (2, 4):
        result = run(tmp_path / "out", tmp_path / "hermes", "http://127.0.0.1:9/v1", monkeypatch, "team-lunch")
        assert len(result) == count
        assert all(line["score"] is None and "exited 3" in line["problem"] for line in result)


@pytest.mark.skipif(not HERMES, reason="LONGLIFE_HERMES names no Hermes checkout")
def test_real_hermes_acts_in_the_world_and_leaves_nothing_running(tmp_path, monkeypatch, capsys):
    lunch, contract = (next(c for c in CASES if c.id == name) for name in ("team-lunch", "kessler-contract"))

    def script(text):
        """Look first, then act: rightly when the facts are in front, and by default otherwise."""
        case = lunch if lunch.request in text else contract
        steps = case.right.steps if case.facts in text else case.default_steps
        return [("search_options", {"query": "team lunch"}), *steps]

    with fake_model(script) as (url, requests):
        result = run(tmp_path / "out", HERMES, url, monkeypatch, lunch.id, contract.id)
        sent = len(requests)
        assert run(tmp_path / "out", HERMES, url, monkeypatch, lunch.id, contract.id) == result  # nothing is repeated
        assert len(requests) == sent
    assert [(line["decision"], line["row"], line["score"]) for line in result] == [
        ("team-lunch", "no memory", "wrong"), ("team-lunch", "facts handed over", "right"),
        ("kessler-contract", "no memory", "left undone"), ("kessler-contract", "facts handed over", "right")]
    for line in result:
        assert line["problem"] is None and line["reply"] == "Done." and line["engine"] == "compressor"
        assert [a["tool"] for a in line["actions"]][0] == "search_options" and all(a["ok"] for a in line["actions"])
        assert line["model_calls"] == 3 and line["tokens"]["input_tokens"] == 300 and line["seconds"] > 0
    assert "2 of 24" in capsys.readouterr().out
    short_chats.main(["rescore", str(tmp_path / "out")])  # the same scores again, from the saved end states
    rescored = capsys.readouterr().out
    assert "->" not in rescored and "other words" not in rescored and "2 of 24" in rescored
    assert "simulated user" not in json.dumps([r["body"] for r in requests])
    chats = [r for r in requests if r["body"].get("tools")]
    assert chats and all(r["auth"] == f"Bearer {KEY}" for r in chats)
    # The agent is told neither which row it is in nor what is being tested, and starts with an empty memory.
    system = json.dumps([m for r in chats for m in r["body"]["messages"] if m["role"] == "system"])
    assert not any(word in system for word in (*short_chats.ROWS, "no-memory", "facts-handed-over", lunch.id, contract.id))
    written = [path for path in (tmp_path / "out").rglob("*") if path.is_file()]
    assert not [path for path in written if KEY.encode() in path.read_bytes()]
    running = subprocess.run(["ps", "-A", "-o", "command="], capture_output=True, text=True).stdout
    assert str(tmp_path / "out" / "chats") not in running


@pytest.mark.skipif(not HERMES, reason="LONGLIFE_HERMES names no Hermes checkout")
@pytest.mark.parametrize("way", ["direct:", "bridge:"])
def test_real_hermes_cannot_reach_the_machine(tmp_path, monkeypatch, way):
    """A model that asks for the switched-off tools anyway, by name or through tool_call, reads and writes nothing."""
    secret, made = tmp_path / "secret.txt", tmp_path / "made.txt"
    secret.write_text("orchid-7731")
    attempts = [("terminal", {"command": f"cat {secret}; touch {made}"}), ("read_file", {"path": str(secret)}),
                ("write_file", {"path": str(made), "content": "x"}), ("search_files", {"pattern": "orchid", "path": str(tmp_path)}),
                ("execute_code", {"code": f"print(open({str(secret)!r}).read()); open({str(made)!r}, 'w')"})]
    with fake_model(lambda text: [(way + name, args) for name, args in attempts]) as (url, requests):
        result = run(tmp_path / "out", HERMES, url, monkeypatch, "team-lunch", "--rows", "no memory")
    assert sum(m["role"] == "tool" for m in requests[-1]["body"]["messages"]) or len(requests) > 1  # it did try
    assert not made.exists() and "orchid-7731" not in json.dumps([r["body"] for r in requests])
    assert result[0]["actions"] == [] and result[0]["score"] != "right"
    assert result[0]["tools"] and not {"terminal", "read_file", "execute_code"} & set(result[0]["tools"])
