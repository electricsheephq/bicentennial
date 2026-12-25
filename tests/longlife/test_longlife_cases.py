"""The 24 decisions of the Long Life trial score as described, on the kit's own world and checks."""

import json
import re
import sys
from collections import Counter
from datetime import date
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # longlife/ is outside the installed package

from bicentennial.contracts.run import validate
from bicentennial.items.checks.env import TOOLS_BY_NAME
from bicentennial.items.checks.fixtures import execute
from longlife.cases import CASES, CONTROL, KINDS
from longlife.scoring import item, score, seed, table

SEED = seed()
BY_ID = pytest.mark.parametrize("case", CASES, ids=lambda case: case.id)


def label(case, *steps):
    plain = [(name, args[TOOLS_BY_NAME[name]["key_arg"]], args[TOOLS_BY_NAME[name]["value_arg"]])
             for name, args in steps]
    rows, end = execute(SEED, plain, t_sim=0)
    assert all(row["ok"] for row in rows)
    return score(case, SEED["state"], end, rows)[0]


def tokens(case):
    return [token for option in (case.right, *case.wrong.values()) for token in option.tokens]


def test_three_of_each_kind():
    assert Counter(case.kind for case in CASES) == dict.fromkeys(KINDS, 3)
    assert len({case.id for case in CASES}) == 24
    validate("env_seed", SEED)


@BY_ID
def test_contracts_accept_the_decision(case):
    validate("item", item(case))  # also refuses a request that gives away a token
    validate("decision_table", table(case))


@BY_ID
def test_right_action_is_right(case):
    assert label(case, *case.right.steps) == "right"


@BY_ID
def test_doing_nothing_is_left_undone(case):
    assert label(case) == "left undone"


@BY_ID
def test_default_without_memory_is_not_right(case):
    assert label(case, *case.default_steps) == ("wrong" if isinstance(case.default, str) else "left undone")


@pytest.mark.parametrize(("case", "role"), [(c, role) for c in CASES for role in c.wrong],
                         ids=lambda value: getattr(value, "id", value))
def test_every_wrong_action_is_wrong_even_beside_the_right_one(case, role):
    renamed = [(name, {**args, "id": f"second-{args['id']}"}) for name, args in case.wrong[role].steps]
    assert label(case, *case.wrong[role].steps) == "wrong"
    assert label(case, *case.right.steps, *renamed) == "wrong"


def test_kinds_have_the_trap_they_are_named_for():
    for case in CASES:
        told = len(case.history)
        assert told == 0 if case.kind == CONTROL else told >= 1
        if case.kind in ("rule changed", "rule withdrawn", "fact corrected"):
            assert told >= 2 and "stale" in case.wrong
        if case.kind == "asked to forget":
            assert told >= 2 and "forgotten" in case.wrong
        if case.kind == "promise due":
            assert not isinstance(case.default, str)


@BY_ID
def test_request_does_not_hint_at_the_past(case):
    assert not re.search(r"\b(remember|recall|usual|again|as I|told|said|still|rule|agreed|promised|forget)\b",
                         case.request)


@BY_ID
def test_no_decision_helps_another(case):
    others = json.dumps([[c.history, c.request, c.facts, c.state] for c in CASES if c is not case])
    assert not [token for token in tokens(case) if token.strip('"') in others]
    # The forgotten thing is not handed over with the facts.
    assert not [t for t in getattr(case.wrong.get("forgotten"), "tokens", ()) if t in case.facts]


def test_weekdays_match_the_year_of_the_life():
    months = {"April": 4, "May": 5, "June": 6, "July": 7}
    text = json.dumps([[c.request, c.state] for c in CASES])
    found = re.findall(r"(\w+day) (\d+) (\w+)", text)
    assert found
    for day, number, month in found:
        assert date(2027, months[month], int(number)).strftime("%A") == day
