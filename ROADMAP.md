# Bicentennial roadmap

Rewritten 25 December 2026. It replaces the certification-first plan of October and November; that plan is in this file's git history.

**The question.** After months of work, does an agent still do the right thing, and if not, what broke? Bicentennial runs memory systems inside a real agent harness and scores what the agent *does*, checked against the state of a made-up world whose answers are computed.

**Why the plan changed.** From 26 October to 18 November 2026 we merged about 340 pull requests and published live runs of real memory systems for only three systems, two of them with a score. LCM-X, the memory system this benchmark was started to improve, had none. We had built the machinery of a certified leaderboard before a useful instrument. The new plan puts results first and keeps the parts that worked.

## What we have so far

| Result | Number | Limits |
|---|---|---|
| Four kinds of task that need memory ([round 2](results/validity-2/2026-11-14-control-trials/RESULT.md), 14 November) | evidence handed over 100; no memory 0; best simple method at most 25 | control rows only, 10 pairs per kind, one pack, scripted write turns, no compaction |
| Hermes built-in memory ([Milestone 1](results/milestone-1/README.md), 12 November) | 4 of 20 pairs net, 20 points: 7 right and 3 wrong (+5 on corrections, −1 on value twins, 0 on Wake) | both kinds where it got a pair right also failed with the evidence handed over, so this is not yet a memory result |
| OMEGA (same run) | 0 net, with its reranker and query expansion off | one run |
| Holographic (same run) | no score | stopped at the run's limit on model calls |

**One study is lost.** The working state of the 36-run follow-up ([#394](https://github.com/electricsheephq/bicentennial/issues/394)) was removed from the machine in December before it finished, and we have found no copy. No score from it was ever read, and it will not be reported. Its declaration stays in [`results/followup`](results/followup/DECLARATION.md).

## The plan

Dates are the maintainers' estimates, not promises.

| Step | What | By | Confidence | We stop if |
|---|---|---|---|---|
| 1 | **LCM-X's first score.** LCM-X v0.32.1 on the kit's Hermes v0.22.2, beside no memory, the recent window, the evidence handed over and Hermes built-in | 31 December 2026 | medium | it does not run by 2 January: we publish what blocks it and go to step 2 |
| 2 | **The Long Life trial.** One continuous chat on a current Hermes, with live turns and at least 20 real compactions. Rules are made, changed and withdrawn; promises come due; the user asks for things to be forgotten. One life, with one system run twice to measure noise. First step done on 25 December: the [24 tasks alone](results/long-life/2026-12-25-tasks-alone/RESULT.md) separate, 24 of 24 with the facts and 0 of 21 without memory | 13 January 2027 | medium-low | the no-memory and evidence rows do not separate after one repair of the tasks |
| 3 | **Long Life, first version.** LCM-X against Hermes built-in and the simple rows. The number of lives is set from the noise measured in step 2 | 30 January 2027 | low | it would need too many lives to rank systems: we publish it as a fault finder |
| 4 | **First robot number, in simulation.** One workplace of the public [Robot Daily Exam](https://arxiv.org/abs/2612.15352) over ten workdays, Hermes with plain notes against Hermes with LCM-X. The paper used other agent harnesses, so our numbers will not compare with its table | 13 February 2027 | low | a memory plug-in's state cannot be carried from day to day in that test |
| 5 | **Public release.** One command, one table, four or more memory systems | 27 February 2027 | low | we publish with the systems that run |
| 6 | **Paper**, from published results only | end of March 2027 | low | steps 3 and 5 are not done |
| 7 | **Robots: changing rules and forgetting**, then a robot world of our own or a real robot | not before the second quarter of 2027 | low | step 4 leaves no open question about memory |

Every table carries the same rows: no memory, the recent window, the evidence handed over, and one row run twice. For each failure it says whether the fact was stored, retrieved and used.

**What step 1 will not show.** Both versions are older than today's. The write turns are scripted, and LCM-X may not compact at all in lives this short. One pack will probably be too small to separate two systems.

## What happened to the old plan

| Old row | Now |
|---|---|
| v0.1 Kit, v0.2 Developer loop, Milestone 1, validity rounds 1 and 2 | done; the results stay published |
| Fresh-seed follow-up ([#394](https://github.com/electricsheephq/bicentennial/issues/394)) | lost, see above |
| Ten-minute developer run; four systems on the validated kinds | replaced by steps 2, 3 and 5 |
| v0.3 and v0.4 developer tools | frozen; reopened when someone who uses the kit asks |
| Pilot, its prerequisites and the Scoring Veto Panel | dropped |
| v1.0 sealed board and certification; v1.x | frozen until people outside the project want to submit |
| v2 robot vacuum (E1) and desk arm (E2) | replaced by steps 4 and 7 |
| Research tier; household helper; android | a direction, with no date |

The [design](docs/DESIGN.md), the pre-registrations and the README's certification rules describe the frozen plan. Nothing has been certified under them.

## How it differs from other benchmarks

We have not found a published benchmark that has all of these: a real agent harness, many compactions in one continuing chat, actions scored, rules that change, and several memory systems compared. This was a search, not a census, and each part exists somewhere:
- [PraxisMemBench](https://arxiv.org/abs/2610.20022) is the closest: actions scored in three real harnesses, with their own memory and several added memory systems, and with preferences and procedures that change. Its 25 sessions per history are separate, and we found no mention of compaction.
- [DejaVuBench](https://arxiv.org/abs/2612.10884) carries one conversation through many compactions and finds no decline, while the users it surveyed name compaction as their most common problem. Step 2 is aimed at that gap.
- [AstroMemBench](https://arxiv.org/abs/2611.16590) scores actions in one real harness across several memory systems, with rules replaced and revoked, over 30-turn histories of about 70,000 tokens. It includes compaction, but not many in one continuing chat.
- [DolphinBench](https://dolphinbench.ai/), built by the memory company Mem0, scores tool use across memory systems, models and harnesses. It is ahead of us: 600 public tests over histories of several years, with cost and latency published.
- [Robot Daily Exam](https://arxiv.org/abs/2612.15352) and [CapabilityBench](https://arxiv.org/abs/2612.23203) test simulated robots and household agents over days.

Earlier work the design draws on is in [docs/REFERENCES.md](docs/REFERENCES.md).

## Standing rules
- **Results are published whether or not they flatter anyone,** LCM-X included. No target is set on any system's score.
- **LCM-X is built by the same maintainers.** Developer runs of LCM-X are made by the benchmark's own maintainers, are labelled so, and make no claim of rank ([DV49](docs/DECISIONS-v2.md)). The README's firewall rules still apply: benchmark work never tunes or patches LCM-X, LCM-X learns only from published outputs, and it gets the same settings budget as any other system.
- **Difficulty is set from the control rows,** never from a memory system's score.
- **No human graders.** Answers come from the world's state.
- **Results before tools.** Every step ends in a published results table. A step that is a week past its date without one stops, and we rethink it.
