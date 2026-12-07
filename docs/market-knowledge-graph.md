# Part 2. The market knowledge graph

**Status: design only.** This is where the project is heading: one graph of every company and product in
the market, in which overlaps can be seen and asked about. The five-company market map
([market-map-architecture.md](market-map-architecture.md)) is its first slice, and a company's own data
([internal-knowledge-graph.md](internal-knowledge-graph.md)) plugs into it later.

## 1. What it is

Each company profile is already a small graph: a company has products, products do things, meet needs and
serve segments. The market knowledge graph is all the profiles joined into one, so that a question can
cross company lines:

- Which companies serve the same need, and are they rivals or do they fit together?
- Which companies share customers, partners or integrations?
- Which products connect to the same tools?
- Which needs have many providers, and which have almost none?
- Given one company, who are its closest neighbours, and why?

## 2. Nodes, links and what joins them

```mermaid
flowchart LR
    company[Company] -- sells --> product[Product]
    product -- does --> capability[Capability]
    product -- meets --> need[Need]
    company -- serves --> segment[Segment]
    company -- partners with --> other[Company]
    product -- integrates with --> other
    other2[Company] -- is a customer of --> company
    need -. same shared term .- need2[Need at another company]
    segment -. same shared term .- segment2[Segment at another company]
```

Two things join one company's part of the graph to another's:

1. **Named links.** One company's page names another: as a partner, an integration or a customer. The
   named company is the same node whoever names it.
2. **Shared terms.** Two companies describe the same need, capability or segment in different words. The
   Mapper puts both wordings on one shared term, and that term is the join.

Every node and link carries its evidence, as everywhere else in this project: the quote, the page and the date.

## 3. Overlap

An overlap is a set of things two companies have in common, with the facts behind each.

| Overlap | What it suggests |
|---|---|
| Same need, same segment | Likely competitors |
| Same segment, different needs | Likely partners: same customers, different jobs |
| One meets the need a customer has just before or after the other | Likely partners in sequence |
| Shared integrations | Easy to use together |
| Named partner or customer link | Already working together |
| Shared customers | Proof the two are bought together |

These are suggestions for a person to judge, not verdicts. Two rules keep them honest:

- **Rare beats common.** Nearly every company in this market says "trusted AI". Sharing a claim that
  everyone makes is weak evidence. An overlap is weighted by how few companies share the term.
- **Named links beat shared wording.** A page that names a partner is stronger evidence than two pages
  that happen to use similar marketing language.

New read questions, added to the five in part 1 (`who_serves(need)` there already lists every company that meets a need):

| Question | Returns |
|---|---|
| `overlap(a, b)` | What two companies share, by kind, with the evidence from each side |
| `neighbours(company)` | The companies closest to it, split into likely competitors and likely partners, with reasons |
| `white_space()` | Needs and segments with few providers |
| `hubs()` | Companies and tools that many others partner or integrate with |

## 4. How the graph grows

The graph grows along its own links. Every partner, integration and customer fact names another company.
That name is a candidate node.

```mermaid
flowchart TD
    seed[Seed companies] --> build[Build each profile<br/>Scout to Skeptic, then a person approves]
    build --> names[Collect the companies each profile names]
    names --> resolver[Resolver<br/>code, then agent: is this the same company<br/>as one we already have?]
    resolver --> queue[Candidate queue<br/>ranked by how many profiles name it]
    queue --> pick{Person<br/>picks which to add}
    pick -- added --> build
    pick -- left out --> stub[Kept as a named node with no profile]
```

- **Resolver.** "AWS" and "Amazon Web Services" are one company; a product and the company that makes it
  are not. Code handles exact and near-exact names. An agent proposes the rest, each with its evidence, and
  a person approves merges. A wrong merge corrupts every overlap that touches it, so merges are never automatic.
- **Stubs.** A company that is named but not profiled still appears, as a node with links and no profile.
  Shared partners and integrations are visible before those companies are ever read.
- **A person picks what to add.** The queue is ranked, not automatic, so the graph does not wander out of
  the market, and cost stays known.

This already shows in the draft answer key. The five profiles name 62 other companies and tools as
partners, integrations or customers. Twelve are named by two or more of the five: Databricks by all five,
Snowflake and AWS by four each.

## 5. What it needs that the five-company map does not

| Need | Why |
|---|---|
| The Mapper and shared terms | Without them, overlap can only be found through exact names. |
| The Resolver | One company under two names splits a node in two. |
| A market boundary | A rule for what belongs on the graph, so growth has an edge. |
| Freshness | Pages change. Each fact has a date; a profile is re-read on a schedule and changed facts are flagged. |
| Cost control | Each profile costs model calls. The cost per profile is recorded, and adding companies is a person's choice. |
| A graph view | A picture of the graph, filtered by need or segment, for people to explore. |

## 6. Evals

| Eval | What it measures | Bar |
|---|---|---|
| Resolution | On a hand-labelled set of names: correct merges, and wrong merges | No wrong merges |
| Link grounding | Share of links whose supporting fact has its quote on the saved page | 100% |
| Overlap agreement | On hand-judged pairs: does "likely partner" or "likely competitor" match the person's call | Set after the baseline |
| Common-claim control | A claim planted on every company must not create a strong overlap | Zero strong overlaps from it |
| Coverage | Share of named companies that have a profile, by how often they are named | Tracked |

## 7. Build order

These follow steps 1 to 6 of the market map. Step 7 needs no model and can start as soon as profiles exist.

| # | Step |
|---|---|
| 7 | Stubs: companies that are named but not profiled become nodes, so shared partners, integrations and customers across the five are visible. (The Linker itself is step 5 of part 1.) |
| 8 | Resolver, with the resolution eval |
| 9 | Overlap on shared terms (needs the Mapper), with the rarity weight and the common-claim control |
| 10 | The new read questions and a graph view |
| 11 | The growth loop: candidate queue, a person picks, the next ring of companies is profiled |

## 8. Open questions

1. **Where is the edge of the market?** Only companies that sell context for AI agents, or also the
   platforms they all sit on (cloud providers, data warehouses, model makers)?
2. **How big is the first ring?** For example, the ten companies named most often by the first five.
3. **Should the big platforms be profiled at all**, or stay as stubs? Everyone integrates with them, so
   they connect everything and say little.
4. **How should people look at it:** a notebook with charts, or an interactive page?
