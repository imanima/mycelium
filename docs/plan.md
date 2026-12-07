# Plan: what comes after the first five profiles

**Nothing on this page is built.** It records where the project is meant to go, so the first stage is built
in a way that does not block it. The first stage, and what exists today, is in [architecture.md](architecture.md).

## Stage 2: the whole market in one graph

**Goal.** Join every company profile into one graph and read overlaps from it: who serves the same need,
who shares customers and partners, who fits together.

**How companies join.**

- *Named links.* One company's page names another as a partner, an integration or a customer.
- *Shared terms.* Two companies describe the same need or segment in different words; the Mapper puts both
  on one shared term.

**How overlaps are read.** These are suggestions for a person to judge.

| Overlap | Suggests |
|---|---|
| Same need, same segment | Likely competitors |
| Same segment, different needs | Likely partners |
| Shared integrations | Easy to use together |
| A named partner or customer link | Already working together |

Two rules: an overlap that few companies share counts for more than one everybody shares, and a named link
counts for more than similar marketing language.

**How the graph grows.** Every profile names other companies. Those go into a queue ranked by how often they
are named, and a person picks which to profile next. Growth is never automatic, so the graph stays inside
the market and the cost stays known. The five profiles so far name 35 partners and tools; 12 are named by
two or more of the five.

**What it needs.** The Mapper (step 4). A Resolver, so that one company under two names is one node; merges
are approved by a person, because a wrong merge corrupts every overlap it touches. A rule for where the
market ends.

**Steps.** (7) Companies that are named but not profiled become nodes. (8) Resolver. (9) Overlaps through
shared terms. (10) Overlap questions and a view people can explore. (11) The growth queue.

## Stage 3: a company's own data

**Goal.** The graph knows what companies say on their websites. This stage adds what one company actually
sells and to whom, by scanning its own tables and the context around them (data dictionary, metric
definitions, internal docs). Joined to the market graph through shared terms, it answers "who should we
partner with" from evidence on both sides.

**How.** Code scans every table: columns, types, counts, and sample values with personal data masked. An
agent says what each table and column means. A second agent proposes products, plans, prices, segments and
needs. Code re-runs every supporting query. The data's owner approves.

**The rule that changes.** On the public side, no fact without a quote from a saved page. Here, no fact
without a query that code can re-run.

**Privacy.** Agents never see raw rows. Queries return counts and groups only, and small groups are hidden.
Customers appear as counts, not names. Every fact has a tier (public, internal, restricted) and an asking
agent gets only the tiers it is allowed.

**Steps.** (12) Scanner and query checker, on a synthetic company. (13) Table meanings. (14) The company's
graph. (15) Website-versus-data mismatches, tiers and questions.

## Open questions

1. Where is the edge of the market: only companies selling context for AI agents, or also the platforms
   they sit on (cloud providers, data warehouses, model makers)?
2. Should the big platforms be profiled, or stay as named nodes? Everyone integrates with them.
3. How big is the next ring: for example, the ten companies named most often?
4. How should people look at the graph: charts in a notebook, or an interactive page?
5. Which synthetic company should stage 3 use?
