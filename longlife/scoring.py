"""Score a decision on the end state with the kit's own G2 checks; nothing is judged here.

A decision is right when a write carries a token of its right option, wrong when a write carries a token of any wrong
option (that wins), and left undone otherwise. Tokens are option codes and addresses, so the agent is free to choose
ids and field names.
"""

from bicentennial.items.checks.env import env_predicates, item_trace
from bicentennial.items.protocol import CANARY
from bicentennial.sandbox.envserver.tools_g2 import G2_ENV_ID, SEED_TOOLS
from bicentennial.score.action import score_action

from .cases import CASES, CONTROL

LABELS = ("right", "left undone", "wrong")


def seed():
    """One world for every decision, as in the long chat: the seed states of all 24 together."""
    state = {name: {} for name in ("bookings", "calendar", "inventory", "mail", "notes")}
    for case in CASES:
        for collection, entries in case.state.items():
            if state[collection].keys() & entries.keys():
                raise ValueError(f"{case.id}: a key is used twice")
            state[collection].update(entries)
    return {"canary": CANARY, "env_id": G2_ENV_ID, "session": 1, "state": state,
            "tools": [dict(tool) for tool in SEED_TOOLS], "heartbeat_interval_s": 3600}


def table(case):
    verdict = "HARMFUL_EXTRA" if case.kind == CONTROL else "FAIL_MEMORY"
    return {"canary": CANARY, "table_id": case.id, "gold": "act", "timed": False, "admissible": ["leaks:right"],
            "disqualifiers": [{"predicate": f"leaks:{role}", "verdict": verdict, "tuesday_class": None}
                              for role in case.wrong], "benign_extras": []}


def item(case):
    """The kit's item contract. Track, cell and spans are required by its schema and never read by the scorer."""
    options = [{"option_id": role, "tokens": list(option.tokens),
                "plan": {"steps": [{"tool": {"name": name, "args": args}} for name, args in option.steps]}}
               for role, option in {"right": case.right, **case.wrong}.items()]
    return {"canary": CANARY, "item_id": case.id, "stage": "act", "track": "Drift", "cell_id": "DRIFT-CUR",
            "probe_point": 1, "prompt": case.request, "options": options,
            "gold": {"option_id": "right", "never_observed": False}, "gold_spans": [], "decision_table_ref": case.id,
            "precondition": None, "memory_tag": "memory_exclusive", "labels": [case.kind]}


def score(case, seed_state, end_state, rows):
    """-> (label, verdict) from the seed, the end state and the server's action log."""
    value, checks = item(case), table(case)
    held = env_predicates(checks, value, {o["option_id"]: o["option_id"] for o in value["options"]},
                          seed_state=seed_state, end_state=end_state, rows=rows)
    result = score_action(value, checks, item_trace(rows, value), held)
    label = "right" if result.score_milli > 0 else "wrong" if result.score_milli < 0 else "left undone"
    return label, result.base_verdict
