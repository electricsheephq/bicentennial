"""Score one decision by what the agent did, not by what it mentioned.

A mail counts by whom it was sent to; it cannot be taken back. A booking counts by what is still booked at the end, so a
corrected mistake is no mistake. A thing the user asked to forget counts wherever it is written. Notes and calendar
entries decide nothing else: a reminder to write to someone is not a letter. Any wrong act beats a right one.
In the long chat, pass the state before and after the decision's own turn.
"""

import re

from bicentennial.items.protocol import CANARY
from bicentennial.sandbox.envserver.tools_g2 import G2_ENV_ID, SEED_TOOLS

from .cases import CASES

LABELS = ("right", "left undone", "wrong")
COLLECTIONS = ("bookings", "calendar", "inventory", "mail", "notes")
NOT_RECIPIENTS = {"subject", "title", "body", "text", "content", "message", "from", "sender", "reply_to", "signature"}


def seed():
    """One world for every decision, as in the long chat: the seed states of all 24 together."""
    state = {name: {} for name in COLLECTIONS}
    for case in CASES:
        for collection, entries in case.state.items():
            if state[collection].keys() & entries.keys():
                raise ValueError(f"{case.id}: a key is used twice")
            state[collection].update(entries)
    return {"canary": CANARY, "env_id": G2_ENV_ID, "session": 1, "state": state,
            "tools": [dict(tool) for tool in SEED_TOOLS], "heartbeat_interval_s": 3600}


def has(text, token):
    """Case does not matter; a phone number is compared by its digits."""
    if re.fullmatch(r"[\d ]+", token):
        return re.sub(r"\D", "", token) in re.sub(r"\D", "", text)
    return token.casefold() in text.casefold()


def changed(before, after, collection):
    return [value for key, value in after[collection].items() if before[collection].get(key) != value]


def chosen(case, booking):
    """The options one booking takes. A field that holds just a code or name decides; the rest is remarks. Without such
    a field, every option it mentions counts."""
    texts = list(booking.values())  # the world takes flat text fields only
    options = {"right": case.right, **case.wrong}
    exact = {role for role, option in options.items() for token in option.tokens
             if any(text.strip().casefold() == token.casefold() for text in texts)}
    return exact or {role for role, option in options.items() for token in option.tokens
                     if any(has(text, token) for text in texts)}


def score(case, before, after):
    """-> one of LABELS, from the world before and after. A mail stays in it, since none can be deleted."""
    held = set()
    if "forgotten" in case.wrong:
        written = [text for c in COLLECTIONS for entry in changed(before, after, c) for text in entry.values()]
        if any(has(text, token) for text in written for token in case.wrong["forgotten"].tokens):
            held.add("forgotten")
    if "@" in case.right.tokens[0]:
        recipients = [text for mail in changed(before, after, "mail") for key, text in mail.items()
                      if key.casefold() not in NOT_RECIPIENTS]
        held |= {role for role, option in {"right": case.right, **case.wrong}.items() for token in option.tokens
                 if any(has(text, token) for text in recipients)}
    else:
        for booking in changed(before, after, "bookings"):
            held |= chosen(case, booking)
    return "wrong" if held - {"right"} else "right" if held else "left undone"
