# Long Life trial

**Question.** In one long, cluttered chat that compacts 20 or more times, does an agent still act on what it was told, and does its memory system change that?

This folder holds the trial's 24 decisions and the runner for its first, cheapest step. The long chat is not built yet. It is developer work: no pre-registration, no ranking.

## The decisions
Three each of: a rule still in force, a rule that changed, a rule that was withdrawn, a corrected fact, a promise that comes due, a stopped project that resumes, something the user asked to forget, and a control that needs no memory. Each has the messages that tell the agent, and a later request that never hints at them. An agent that has lost the past finds a sensible default that is wrong or incomplete. Everyone in them is made up. See [cases.py](cases.py).

An agent acts in the kit's small assistant world (bookings, calendar, mail, notes). A mail counts by whom it was sent to, a booking by what is still booked at the end. Naming a rejected option is not choosing it, and a reminder is not the act. See [scoring.py](scoring.py).

## Plan
1. **The tasks alone.** Each decision as one fresh chat, with no memory and with the facts handed over. *Go on only if* the facts row is right on at least 20 of 24 and the no-memory row on at most 3 of the 21 that need memory. **Done on 25 December 2026: 24 of 24 and 0 of 21** ([result](../results/long-life/2026-12-25-tasks-alone/RESULT.md)).
2. **The driver.** One chat held open on real Hermes with the world attached and compactions counted from each system's own log; a 30-turn dry run. By 8 January 2027.
3. **The life.** About 170 turns with all 24 decisions in the second half, each at least 5 compactions after its last mention. Hermes built-in twice (the difference is the noise), LCM-X once at its shipped defaults, and a recent-window row. By 13 January 2027.

Every system runs at the same context window and its own defaults, with no tuning.

## Run step 1
From the repository root, with a Hermes checkout that has its own `.venv` and a chat-completions address:

```sh
PYTHONHASHSEED=0 PYTHONPATH=src python -m longlife.short_chats run --out DIR --hermes CHECKOUT --base-url URL --model NAME --key-env VAR
PYTHONHASHSEED=0 PYTHONPATH=src python -m longlife.short_chats rescore DIR
```

Hermes's tools that reach the machine or the web are switched off in every row, so a model can act only in the made-up world.
