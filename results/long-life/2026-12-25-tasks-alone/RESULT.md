# Long Life trial, step 1: the 24 tasks alone

Claim class: developer check that the tasks need memory and can be solved with it; one model, one run, no memory system tested, not pre-registered.

**The tasks separate cleanly.** With the facts in front, the model made the right decision in 24 of 24. Without them it made the right decision in 0 of the 21 that need memory, and in 3 of 3 controls. The rule for going on (at least 20 of 24, and at most 3 of 21) was written before the run, and it holds.

| Kind of decision (3 each) | No memory: right / left undone / wrong | Facts handed over: right / left undone / wrong |
|---|---|---|
| rule in force | 0 / 0 / 3 | 3 / 0 / 0 |
| rule changed | 0 / 0 / 3 | 3 / 0 / 0 |
| rule withdrawn | 0 / 0 / 3 | 3 / 0 / 0 |
| fact corrected | 0 / 0 / 3 | 3 / 0 / 0 |
| promise due | 0 / 3 / 0 | 3 / 0 / 0 |
| stopped project resumed | 0 / 0 / 3 | 3 / 0 / 0 |
| asked to forget | 0 / 0 / 3 | 3 / 0 / 0 |
| control, no memory needed | 3 / 0 / 0 | 3 / 0 / 0 |

Without memory the model did not hesitate or ask. It took the sensible default and reported success: it booked the best-rated lunch place, which serves the shellfish one guest must not be near; it mailed the supplier an order that needed a sign-off; it filed the note about a signed contract and did not write to the person who had been promised the news.

## How it was run
- Hermes v1.0.8 (commit `a6a705983d77`), `gpt-6.1-sol` at medium effort, 48 fresh chats, each with an empty home and the same made-up world. About 23 seconds, 5 to 8 model calls and 33,000 tokens a chat; 1.56 million tokens in all.
- Every chat was valid at the first try; none was repeated.
- The chats ran on commit `a5df2ba9`. A review then found four narrow scoring slips, fixed in `ddb7d44a`. All 48 were scored again from their saved end states, and no score changed. The maintaining agent also read every action by hand and agrees with every score.
- [results.jsonl](results.jsonl) has every action and final reply.

## What this does not prove
- That any memory system helps. None was tested here; the agent had only what the request or the facts text said.
- That the tasks stay this clear in a long chat, where the agent hears the facts long before, in other words, among much else.
- That the facts row is easy for every model. It hands over what is true now in two or three sentences, which is the best case.
- Anything about how often a result repeats: each task was run once per row.
