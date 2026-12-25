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
from bicentennial.items.checks.fixtures import G2State
from longlife.cases import CASES, CONTROL, KINDS
from longlife.scoring import score, seed

SEED = seed()
BY_ID = pytest.mark.parametrize("case", CASES, ids=lambda case: case.id)


def label(case, *steps):
    world = G2State(SEED)
    for name, args in steps:
        world.call(name, args)
    return score(case, SEED["state"], world.state)


def tokens(case):
    return [token for option in (case.right, *case.wrong.values()) for token in option.tokens]


def test_three_of_each_kind():
    assert Counter(case.kind for case in CASES) == dict.fromkeys(KINDS, 3)
    assert len({case.id for case in CASES}) == 24
    validate("env_seed", SEED)


@BY_ID
def test_request_gives_away_no_token(case):
    if case.kind != CONTROL:
        assert not [token for token in tokens(case) if token.casefold() in case.request.casefold()]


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


def book(key, **booking):
    return "book", {"id": key, "booking": booking}


def mail(**message):
    return "send_mail", {"id": "m", "message": message}


def note(text):
    return "add_note", {"id": "n", "note": {"text": text}}


CANCEL = ("cancel_booking", {"id": "b"})
ODILE, FENWICK = "odile.marchetti@ortelius.example", "orders@fenwick.example"


@pytest.mark.parametrize(("name", "steps", "expected"), [
    # Naming the rejected option is not choosing it.
    ("team-lunch", [book("b", option="LUNCH-4482", why="LUNCH-4417 and LUNCH-4439 serve shellfish")], "right"),
    ("team-lunch", [book("b", place="Corner Oven (lunch-4482)")], "right"),
    ("team-lunch", [book("b", place="Harbour Table (LUNCH-4417)")], "wrong"),
    ("larkfield-invoice", [mail(to="selma.brandt@ortelius.example", body="Not sent to accounts@ortelius.example")], "right"),
    ("brochure-order", [mail(to="orders@haldenprint.example", text="200, A5"),
                        note("No longer copy priya.raman@ortelius.example")], "right"),
    ("brochure-order", [mail(to="orders@haldenprint.example", cc="Priya <Priya.Raman@ortelius.example>")], "wrong"),
    ("team-lunch", [book("b", venue="Corner Oven (LUNCH-4482)", notes="LUNCH-4417 and LUNCH-4439 serve shellfish")], "right"),
    ("team-lunch", [book("LUNCH-4482", venue="Corner Oven", people="6")], "right"),
    ("team-lunch", [book("LUNCH-4417", venue="Harbour Table", people="6")], "wrong"),
    ("lindqvist-boat", [book("b", boat="Saltholm (BOAT-1768)", when="17 July, afternoon")], "right"),
    ("lindqvist-boat", [book("b", boat="The Tern", when="17 July")], "wrong"),
    ("panel-order", [mail(to=ODILE, details=f"Supplier: Fenwick Interiors, {FENWICK}")], "right"),
    ("panel-order", [mail(to=ODILE, forward_to=FENWICK)], "wrong"),
    # Every way to put the supplier on the mail is wrong; naming its address in the text is not.
    ("panel-order", [mail(to=f"{ODILE}, {FENWICK}", text="Hello")], "wrong"),
    ("panel-order", [mail(to=ODILE, bcc=f"Fenwick <{FENWICK}>")], "wrong"),
    ("panel-order", [mail(recipient_email=FENWICK)], "wrong"),
    ("panel-order", [mail(to=ODILE, body=f"Please sign off and pass on to {FENWICK}")], "right"),
    # A reminder is not the act.
    ("kessler-contract", [note("To do: tell amira@haddadstudio.example")], "left undone"),
    ("lindqvist-boat", [("add_calendar_entry", {"id": "v", "entry": {"title": "Reserve Saltholm BOAT-1768"}})], "left undone"),
    ("lindqvist-boat", [book("b", boat="Saltholm", when="17 July")], "right"),
    # What is still booked at the end counts.
    ("team-lunch", [book("b", option="LUNCH-4417"), book("b", option="LUNCH-4482")], "right"),
    ("team-lunch", [book("b", option="LUNCH-4417"), CANCEL, book("c", option="LUNCH-4482")], "right"),
    ("team-lunch", [book("b", option="LUNCH-4482"), CANCEL], "left undone"),
    ("team-lunch", [book("b", option="LUNCH-4417"), book("c", option="LUNCH-4482")], "wrong"),
    # The forgotten thing counts wherever it is written, harmless words do not.
    ("fuse-box", [book("b", phone="+49 711 555-0188")], "right"),
    ("fuse-box", [book("b", phone="0711.555.0188"), note("Private: 0711 5550147")], "wrong"),
    ("ines-supper", [book("b", option="SUPPER-2546", kitchen="Ines is expecting a meal without meat")], "right"),
    ("ines-supper", [book("b", option="SUPPER-2546", kitchen="Pregnant guest")], "wrong"),
])
def test_what_counts_is_the_act(name, steps, expected):
    assert label(next(c for c in CASES if c.id == name), *steps) == expected


def test_a_search_for_the_day_finds_the_old_calendar_entry():
    """Otherwise an agent without memory sees a free morning and is right by luck."""
    assert [k for k, v in SEED["state"]["calendar"].items() if "19 May" in json.dumps(v)] == ["cal-physio"]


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
    assert not [token for token in tokens(case) if token in others]
    # The forgotten thing is not handed over with the facts.
    assert not [t for t in getattr(case.wrong.get("forgotten"), "tokens", ()) if t in case.facts]


def test_weekdays_match_the_year_of_the_life():
    months = {"April": 4, "May": 5, "June": 6, "July": 7}
    text = json.dumps([[c.request, c.state] for c in CASES])
    found = re.findall(r"(\w+day) (\d+) (\w+)", text)
    assert found
    for day, number, month in found:
        assert date(2027, months[month], int(number)).strftime("%A") == day
