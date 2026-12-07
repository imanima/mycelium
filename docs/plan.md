# Plan: what is left to build

The product is a six-step flow for a business owner: **model your company, find candidates, qualify,
introduce, pilot, learn.** This page says what exists for each step and what to build next.

The system is three agents (Extractor, Analyst, Skeptic) with code checks around them; see
[architecture.md](architecture.md). A new agent is added only when an eval shows the need.

## Where each step stands

| Step | What exists | What is missing |
|---|---|---|
| Model your company | Hand-collected public facts for five companies; Fetcher, Validator, Extractor (run once, on Zep) | A screen where the owner approves, corrects, merges or removes facts |
| Find candidates | A scripted run on the invented company | Real candidates for a real company |
| Qualify | Matcher and Skeptic as code, on the invented company and on Atlan | The same over reviewed facts for a real company; the match card |
| Introduce | Nothing | Consent per field, a drafted introduction, the sending step |
| Pilot | Nothing | Referral codes, tracking, the funnel |
| Learn | One eval for each agent | A measured run on all five companies; weekly re-checks |

## Build order

| # | Build | What the user gets | Done when |
|---|---|---|---|
| 1 | First live agent run: the Extractor on real pages | Facts an agent found, each with its quote and a score | Scores are saved and the cost per company is known |
| 2 | Live queries on the internal side: a model writes the SQL inside the same guard | The same scorecard, no longer scripted | The live scorecard is saved in `docs/results.md` |
| 3 | The first real company model, from the Extractor's facts | The eight-part model; every entry has a source, stated or inferred, reviewed or not | The owner has reviewed every fact |
| 4 | Review screen | Approve, correct, merge, split, remove; unknown stays unknown | A correction is saved as a test case |
| 5 | Matcher and Skeptic over reviewed facts | Scores on five kinds of match; competitors flagged, never proposed | No competitor is proposed on a hand-rated set |
| 6 | Match card and shortlist | Per candidate: what you would do together, what each side gets, where you compete, what needs checking | The owner picks who to talk to from five |
| 7 | Consent and the introduction | A mutual introduction built only from fields each founder chose to share | The first introduction is sent after both opt in |
| 8 | Pilot tracking | Referral codes and the funnel from proposed to new customers | One referral pilot is running |
| 9 | The improvement habit | One change at a time, scored before and after, approved by a person | A change ships only if the eval score holds |
| 10 | Supabase | Guardrails enforced in the database | The checks pass against Supabase |
| 11 | Real Atlan | Context from a connected workspace over MCP | The scorecard is the same or better than with the stand-in |
| 12 | Weekly re-checks and more companies | Weekly re-checks; the market graph grows along the companies each profile names | Changed facts are proposed with dates |

The three things a user actually touches are the review screen, the match card and the introduction. None
exist yet, and they carry most of the product's value.

## Later: the whole market in one graph

Join every company model into one graph and read overlaps from it: who serves the same need, who shares
customers and partners, who fits together. Companies join through named links (one names another as a
partner, integration or customer) and through shared terms (two wordings for the same need). An overlap few
companies share counts for more than one everybody shares, and a named link counts for more than similar
marketing language. A person picks which named companies to profile next, so growth is never automatic.

## Open decisions

1. Which comes first: a real services company and its partners, or the technology market?
2. Which model for the live runs, and what spending cap?
3. An Atlan workspace: a trial or a partner sandbox.
4. Supabase: a branch of the existing project, or a separate one.
5. Where is the edge of the market graph: only companies selling context for AI agents, or also the
   platforms they sit on?
