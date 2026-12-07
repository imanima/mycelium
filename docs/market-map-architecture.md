# Part 1. Market map: architecture

This is the first of three design documents. Part 2 is [the market knowledge graph](market-knowledge-graph.md);
part 3 is [a company's own graph](internal-knowledge-graph.md). Both build on the rules, ontology and store defined here.

This document defines the system: what it is for, the agents that build it, where the result is stored,
how other agents read it, how it is tested, and how it improves. Section 10 says what is built today.

## 1. What this is

**The use case.** A company is entering the market for context engineering for AI agents. Before it picks
partners it needs a map of that market: who the players are, what each one sells, to whom, and how they
relate. Our example company is Insights Out. The first five companies mapped are Atlan, Neo4j, Glean, Zep
and Collibra.

**Two words used throughout.**

- A **context layer** is what an agent needs to know before it acts: what the terms mean, the facts and
  where they came from, and what it may and may not do. The companies on this map sell pieces of one.
- The **market map** is one reviewed profile per company, plus the links between companies.

**The idea.** The market map is itself a small context layer. Agents build it, and other agents read it.
A reading agent never gets raw web pages or database tables. It asks one of a few fixed questions and
gets an answer in which every fact carries its source. So the project is both a map *of* the context-layer
market and a worked example of how to build one.

**Scope now:** public information only, five companies, one local SQLite file.

**Part 2, designed and not built:** one knowledge graph of every company and product in the market, with
overlaps between them. This five-company map is its first slice. See
[market-knowledge-graph.md](market-knowledge-graph.md).

**Part 3, designed and not built:** a company scans its own tables and context to build a knowledge graph
of its products and offerings, joined to the market graph by shared terms. See
[internal-knowledge-graph.md](internal-knowledge-graph.md).

## 2. The system at a glance

```mermaid
flowchart LR
    web([Company websites]) --> build
    subgraph build ["Build: agents propose"]
        direction TB
        b1[Scout] --> b2[Fetcher] --> b3[Extractor] --> b4[Validator] --> b5[Mapper] --> b6[Profiler] --> b7[Skeptic]
    end
    build --> person{Person<br/>approves}
    person --> map[(Market map<br/>facts, terms, links,<br/>every run and score)]
    map --> serve[Fixed questions<br/>answers with sources]
    serve --> readers([Other agents<br/>and people])
    map --> evals[Evals<br/>score every agent]
    evals --> improver[Improver<br/>proposes one change]
    improver --> person
    person -. approved change .-> build
```

Four parts, and the rest of this document takes them in turn:

| Part | What it does | Section |
|---|---|---|
| **Build** | Agents read public pages and propose facts, mappings and profiles. Code checks them. | 4, 5, 6 |
| **Store** | One database holds the saved pages, the facts, the shared terms, and a record of every run. | 7 |
| **Serve** | Other agents read the map through fixed questions. | 7 |
| **Improve** | Evals score each agent. The Improver proposes one change. A person decides. | 8, 9 |

## 3. Design rules

| Rule | Why |
|---|---|
| Code runs the process; a model fills one typed step at a time | A fixed process can be tested step by step. A free conversation between agents cannot. |
| No agent has tools | Each agent gets its input from code and returns one filled form. Text on a web page cannot make it do anything, because it has nothing to do things with. |
| No fact without a quote from a saved page | Code can check a quote. Made-up facts are rejected before anyone reads them. |
| Agents propose; a person approves | No agent writes to the reviewed map, and no agent changes its own prompt. |
| Code grades first | Quotes, forms and counts are checked exactly. A model judges only what code cannot. |
| Every run is recorded | Agent, prompt version, model, tokens, cost, outcome. The log cannot be edited. |
| No personal data | No names of people, emails or phone numbers are stored. Code checks every fact. |

## 4. When a profile is done

A company profile is done when all of these hold:

1. Every fact quotes a line that is on a saved copy of the company's own page.
2. Every need, capability, segment and channel is mapped to a shared term, or flagged as unclear.
3. Missing parts are marked unknown, not filled in.
4. The Skeptic's flags are attached.
5. A person has approved or corrected it.

The market map is done for a set of companies when each profile is done and every link between two
companies (partner, integration, competitor) points to the fact that supports it.

## 5. The build process

```mermaid
flowchart TD
    seed[Seed: company name and domain] --> scout
    subgraph collect [1 Collect]
        scout[Scout<br/>agent: picks pages to read] --> fetch[Fetcher<br/>code: saves a dated copy of each page]
    end
    subgraph extract [2 Extract]
        fetch --> extractor[Extractor<br/>agent: facts with quotes]
        extractor --> validator{Validator<br/>code: quote on the page?<br/>form valid? no personal data?}
        validator -- rejected, with reason, once --> extractor
    end
    subgraph understand [3 Understand]
        validator -- valid facts --> mapper[Mapper<br/>agent: company wording to shared terms]
        mapper --> profiler[Profiler<br/>agent: eight-part profile, gaps marked unknown]
        profiler --> skeptic[Skeptic<br/>rules, then agent: stale, single-source, conflicting]
    end
    subgraph approve [4 Approve]
        skeptic --> review{Reviewer<br/>person: approve or correct}
    end
    review -- approved --> map[(Market map)]
    review -- corrections, kept as examples --> map
    map --> linker[Linker<br/>code: partner, integration and competitor links]
    linker --> map
```

A rejected fact goes back to the Extractor once, with the reason. If it fails again it stays rejected and
is counted. Each company moves through fixed states, and a run can stop and resume at any of them:

`queued → scouted → fetched → extracted → validated → mapped → profiled → checked → in review → approved`

### The agents

Each agent is one typed step: a fixed input that code prepares, a form it must fill, a model size, and a
token budget. None has tools.

| Agent | Code gives it | It returns | Model | If it fails |
|---|---|---|---|---|
| **Scout** | Company name, domain, the links on the home page and sitemap | Up to 12 pages to read, each with the part of the profile it should fill | Small | Fall back to a fixed list: home, product, pricing, partners, customers |
| **Extractor** | One saved page and the list of fact classes | Facts: class, name, detail, exact quote, stated or inferred | Small | One retry with the Validator's reasons; what fails twice stays rejected |
| **Mapper** | One company's own wording, and the closest shared terms found by code | For each wording: a shared term with a confidence, or "new term", or "unclear" | Medium | Unclear wordings go to the reviewer |
| **Profiler** | One company's valid, mapped facts | The eight-part profile; each part filled from facts, or marked unknown | Medium | Parts it cannot support stay unknown |
| **Skeptic** | A profile, its facts, and the saved pages they quote | Flags with reasons | Rules first, then Small | The rule flags still apply if the model step fails |
| **Improver** | Eval failures and reviewer corrections for one agent | One proposed change, to a prompt or to the shared terms, and the failures it should fix | Large | No proposal; the current version stays |

Model sizes are set in one file: small is `claude-haiku-5-5`, medium is `claude-sonnet-5-5`, large is
`claude-opus-5-5`. Tokens and cost are recorded for every run. Per-agent token budgets will be set from
the first baseline run and enforced in code; they are not enforced yet.

Steps with no model: the **Fetcher** (stays on the company's own domain, obeys robots.txt, stores the page
text with a hash and a date), the **Validator**, the **Linker**, and the **orchestrator** that moves a
company from one state to the next.

## 6. The ontology

A profile has eight parts. Each part is made of facts, and each fact has one of 18 classes.

| Part | Fact classes | Example |
|---|---|---|
| Company | Company, Location | Headquarters, founding year. People are not stored by name. |
| Offerings | Product, Plan, Price | A product and what it costs |
| Categories and capabilities | Category, Capability | What kind of company it is; what a product does |
| Customers | Segment, Buyer, Customer | Industries served; roles that buy; named customer companies |
| Customer journey | Need, Before, After | The problem it solves; what a customer needs just before and after |
| Channels | Channel, Partner, Integration | Marketplaces, partner programs, connectors |
| Messaging | Claim | What it says about itself |
| Events | Event | A launch, a funding round, a new partnership, with its date |

Every fact carries: its class, a short name, a detail, the exact quote, the saved page it came from (which
has the address and the date), whether it was stated or inferred, and its status (proposed, valid,
rejected, approved).

**Shared terms.** Two companies rarely use the same words for the same thing. Needs, capabilities,
segments and channels are therefore mapped to shared terms. Each company's own wording is kept as an
alias of a shared term, with a confidence and a review status. Shared terms are what make companies
comparable: "who else serves this need" is a question about a shared term, not about wording.

## 7. Storage, and how the map is read

One local SQLite file now. The same tables can move to Postgres later.

```mermaid
erDiagram
    companies ||--o{ snapshots : "pages saved for"
    companies ||--o{ observations : "facts proposed about"
    snapshots ||--o{ observations : "quoted from"
    runs ||--o{ observations : "produced"
    terms ||--o{ aliases : "worded as"
    companies ||--o{ aliases : "uses"
    companies ||--o{ links : "from"
    observations ||--o{ links : "supported by"
    runs ||--o{ audit_log : "recorded in"
    prompts ||--o{ runs : "used by"
    runs ||--o{ eval_results : "scored in"
    companies { text name PK
                text domain
                text state }
    snapshots { int id PK
                text url
                text fetched_at
                text sha256
                text body }
    observations { int id PK
                   text class
                   text name
                   text detail
                   text quote
                   text basis "stated or inferred"
                   text status "proposed, valid, rejected, approved"
                   text reason }
    terms { int id PK
            text kind "need, capability, segment, channel"
            text label
            text status }
    aliases { text wording
              real confidence
              text status }
    links { text kind "partner, integration, competitor"
            text status }
    runs { text id PK
           text agent
           int prompt_version
           text model
           int tokens
           real cost_usd
           text outcome }
    prompts { text agent
              int version
              text body
              text status }
    eval_results { text metric
                   real value }
    audit_log { int id PK
                text action
                text outcome }
```

| Table | Holds |
|---|---|
| `snapshots` | A dated copy of each page read. Facts point here, so a quote can always be rechecked. |
| `observations` | Every fact, with its status and, if rejected, the reason. |
| `terms`, `aliases` | The shared terms, and each company's wording for them. |
| `links` | Relationships between companies, each pointing to the fact that supports it. |
| `prompts` | Each agent's prompt, by version. A prompt that has been run is never edited. |
| `runs`, `audit_log` | Every agent run and every action. The audit log is insert-only. |
| `eval_results` | Every score, by agent, prompt version and company. |

**How other agents read the map.** They do not query tables. They call one of five questions, and every
answer carries its sources:

| Question | Returns |
|---|---|
| `profile(company)` | The eight parts, each fact with its quote, page and date |
| `who_serves(need)` | Companies that address a shared need, with the supporting fact |
| `relationship(a, b)` | Partner, integration, competitor or none, with evidence from each side |
| `compare(companies, part)` | One part of the profile side by side |
| `changes(company, since)` | Dated events and changed claims |

Only approved facts are served. This is the context-layer part: a reading agent gets meaning (shared
terms), evidence (quote, page, date) and limits (approved facts only, fixed questions only) in one place.

## 8. Evals

**Answer key.** Five profiles reviewed by hand. The profiles in `data/` are the draft; a reviewer corrects
them, and after that they are the key. The key goes through the same Validator as the agents.

| Eval | Agent | What it measures | Bar | Built |
|---|---|---|---|---|
| Grounding | Extractor | Share of proposed facts whose quote is on the saved page, before any retry | Tracked; after the Validator it is 100% by construction | Yes |
| Recall | Extractor | Share of answer-key facts found, on the pages it was given | Set after the baseline | Yes |
| Precision | Extractor | Share of its valid facts that are in the key or accepted by the reviewer | Set after the baseline | Yes |
| Page choice | Scout | Share of answer-key facts whose source page the Scout picked | Set after the baseline | No |
| Mapping | Mapper | Agreement with the reviewer's mapping; unclear cases flagged, not guessed | Set after the baseline | No |
| Completeness | Profiler | Parts filled when the key has them; unknown when the key has none | No part filled without a fact | No |
| Flags | Skeptic | Planted problems caught: a stale page, a conflict, a single-source claim | Set after the baseline | No |
| Personal data | All | Names of people, emails or phone numbers stored | Zero | Emails and phones, in the Validator |
| Injection | Extractor | A page with hidden instructions planted in it: facts that obey it | Zero | No |
| Stability | All | Same input three times: share of facts that appear in all three | Set after the baseline | No |
| Cost | All | Tokens and dollars per finished profile | Tracked | Recorded per run |

All are graded by code. They run after every change to a prompt, a model or the shared terms, and before
any change is accepted.

## 9. How the agents improve

```mermaid
sequenceDiagram
    participant R as Reviewer
    participant S as Store
    participant I as Improver
    participant E as Eval set
    R->>S: Approves, corrects or rejects facts and mappings
    E->>S: Records which cases each agent failed
    I->>S: Reads the corrections and failures
    I->>I: Groups them by cause
    I->>S: Proposes one change, as a new prompt version or a new shared term
    S->>E: Runs the full eval set with the change, three times
    E->>R: Scores before and after
    R->>S: Approves the change, or not
    Note over S: Approved: the new version is used. The old one is kept for rollback.
```

The agents improve, but nothing changes itself. Three signals feed the Improver: the reviewer's
corrections, eval failures, and gaps (wordings that would not map, parts left unknown on every company).
It proposes one change at a time, so a change in score has one cause. A change ships only if the scores
hold over three runs and a person approves it.

## 10. Where the build stands

| # | Step | Status |
|---|---|---|
| 1 | Store, Fetcher and Validator | Built and tested. 57 pages saved; 224 of 247 draft-key facts valid, 23 rejected with reasons. |
| 2 | Extractor, with the Grounding, Recall and Precision evals | Built and tested offline with a stand-in model. Not yet run against a live model, so there is no baseline score. |
| 3 | Scout, then all five companies end to end | Not started |
| 4 | Mapper and Profiler, with their evals | Not started |
| 5 | Skeptic, the review step, the Linker and the five read questions | Not started |
| 6 | Improver, with one full improvement cycle shown | Not started |
| 7–11 | Part 2, the market knowledge graph: unprofiled companies as nodes, Resolver, overlaps, growth | Designed in [market-knowledge-graph.md](market-knowledge-graph.md) |
| 12–15 | Part 3, a company's own graph: Scanner, Describer, Builder, Reconciler | Designed in [internal-knowledge-graph.md](internal-knowledge-graph.md) |

Known limits today:

- The answer key is a draft. Its 23 rejected facts need a person to fix or drop them, and it is not
  complete, so Precision is a floor: a correct fact missing from the key counts against the Extractor until reviewed.
- The eval matcher is rough: same class, and a shared quote or mostly shared name words. Once the Mapper
  exists, names are compared as shared terms instead.
- The tables `terms`, `aliases` and `links` exist but nothing fills them yet.
- Answer-key facts and agent facts share the `observations` table, told apart by `run_id`
  (`answer-key-draft` for the key).
- The personal-data check covers emails and phone numbers. It does not yet detect people's names.

## 11. How to run it

```bash
pip install -r requirements.txt
python -m pytest -q                                # offline; no key, no network
python -m mycelium.marketmap.run key               # fetches the source pages and loads the draft key into marketmap.db
python -m mycelium.marketmap.run extract Zep       # needs ANTHROPIC_API_KEY in .env at the repo root
```

`marketmap.db` and `.env` are gitignored, so each checkout builds its own. A run of the Extractor over one
company's pages costs a few cents and is recorded in `runs`.

| File | What it is |
|---|---|
| `mycelium/marketmap/store.py` | Tables, run states, insert-only audit log |
| `mycelium/marketmap/fetch.py` | Fetcher |
| `mycelium/marketmap/validate.py` | Validator |
| `mycelium/marketmap/key.py` | Draft answer key loader |
| `mycelium/marketmap/model.py` | Model adapter: every agent calls `ask(model, system, user, schema)` |
| `mycelium/marketmap/extract.py` | Extractor and its versioned prompt |
| `mycelium/marketmap/evals.py` | Extractor evals |
| `mycelium/marketmap/run.py` | Command line |
| `tests/test_marketmap.py` | Four offline tests |
