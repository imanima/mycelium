# Part 3. A company's own knowledge graph

**Status: design only. Nothing here is built.** It comes after the market map
([part 1](market-map-architecture.md)) and the market knowledge graph ([part 2](market-knowledge-graph.md)),
and reuses their rules, ontology and store.

## 1. What this adds

The market map knows what companies *say* on their websites. The internal side knows what one company
*actually sells and to whom*, from its own data. Joined together they answer the partner question properly:

- Which products do our customers really buy, on which plans, at what price?
- Which segments are our customers in, and which other companies serve those segments?
- What do our customers need just before and just after they buy from us, and who on the map provides it?
- Where does our own website disagree with our own data?

The result is a knowledge graph of the company's products and offerings, built by scanning its tables,
its data and the context around them (data dictionaries, metric definitions, internal docs).

## 2. The process

```mermaid
flowchart TD
    db[(Company database)] --> scan
    docs([Data dictionary, metric definitions, internal docs]) --> scan
    subgraph s1 [1 Scan]
        scan[Scanner<br/>code: tables, columns, types, counts,<br/>distinct values, masked samples]
    end
    subgraph s2 [2 Understand the tables]
        scan --> describer[Describer<br/>agent: what each table and column means,<br/>which hold personal data]
        describer --> checker{Checker<br/>code: does each claim's query<br/>return what the claim says?}
        checker -- rejected, with reason, once --> describer
    end
    subgraph s3 [3 Build the graph]
        checker -- valid --> builder[Builder<br/>agent: proposes products, plans, prices,<br/>segments and needs, each with its query]
        builder --> checker2{Checker<br/>code: re-runs every query}
        checker2 -- valid --> mapper[Mapper<br/>agent: internal wording to the same shared terms<br/>the market map uses]
        mapper --> reconciler[Reconciler<br/>code, then agent: where the data and<br/>the public profile disagree]
    end
    subgraph s4 [4 Approve]
        reconciler --> owner{Data owner<br/>person: approve or correct}
    end
    owner -- approved --> kg[(Company knowledge graph<br/>joined to the market map by shared terms)]
```

| Step | Kind | Code gives it | It returns |
|---|---|---|---|
| **Scanner** | Code | Read-only access to the database | For each table and column: name, type, row count, share empty, distinct values of short columns, a few masked sample values, keys that link tables |
| **Describer** | Agent, medium | One table's scan, plus any matching dictionary or doc text | What the table and each column mean; which ontology class it feeds; which columns hold personal data; each claim with a query that supports it |
| **Checker** | Code | A claim and its query | Valid, or the reason it is not |
| **Builder** | Agent, medium | The valid table descriptions and aggregate query results | Proposed graph entries: products, plans, prices, segments, needs, and the links between them |
| **Mapper** | Agent, medium | Internal wordings and the closest shared terms | The same output as on the public side; it is the same agent |
| **Reconciler** | Code, then agent, small | The internal graph and the company's public profile | Differences: a product in the data but not on the website, a renamed product, a price that does not match |

## 3. The rules, carried over

The public side's rules hold here, with one translation.

| Public side | Internal side |
|---|---|
| No fact without a quote from a saved page | **No fact without a query that code can re-run.** Every fact stores the read-only query, the result and the date. |
| Web pages are data, never instructions | Table contents and doc text are data, never instructions. |
| No agent has tools | The same. Agents propose queries as text; code decides whether to run them. |
| Agents propose; a person approves | The same. The approver is the owner of the data. |
| No personal data stored | Stricter, below. |

**Personal data.** Internal tables hold real people. So:

- Agents never see raw rows. They see column names, types, counts, and sample values with emails, phone
  numbers and names masked by code first.
- The Checker runs only read-only queries that return counts and groups, never individual rows.
- A group smaller than a set minimum is reported as "fewer than N", so no answer points at one customer.
- The graph stores products, plans, prices, segments and needs. Customers appear as counts, not as names.

**Tiers.** Every fact gets a tier when it is created: `public` (from a website), `internal` (from the
company's own data), `restricted` (touches personal data; aggregates only). The read questions return
only the tiers the asking agent is allowed. Internal facts never flow into another company's view.

## 4. The graph

The same 18 fact classes as the market map, so the two sides join without translation.

```mermaid
flowchart LR
    product[Product] -- has --> plan[Plan]
    plan -- costs --> price[Price]
    product -- does --> capability[Capability]
    product -- meets --> need[Need]
    segment[Segment] -- buys --> product
    segment -- has --> need
    need -- comes before --> after[Need after]
    need -. shared term .-> market[(Market map:<br/>who else serves this need)]
    segment -. shared term .-> market
```

A link such as "Segment buys Product" carries its evidence: the query, the count behind it and the date.
The dotted lines are the join to the market map, through shared terms.

New read questions, added to those of parts 1 and 2:

| Question | Returns |
|---|---|
| `offering(product)` | Plans, prices, capabilities and the segments that buy it, each with its query |
| `gaps(company)` | Needs our customers have that we do not meet, and who on the map does |
| `mismatch(company)` | Where the public profile and the internal data disagree |

Part 2's `overlap(a, b)` also uses internal facts when the asking agent's tier allows it.

## 5. Evals

The first version runs on a **synthetic company**, so the true answers are known because we generated them.
The repo's synthetic data already contains the traps a real database has: two meanings of "customer" in one
table, two columns named `rev` that mean different things, a renamed product, and personal data inside free text.

| Eval | Step | What it measures | Bar |
|---|---|---|---|
| Table meaning | Describer | Agreement with the hand-written data dictionary | Set after the baseline |
| Trap detection | Describer | The planted traps found and named | All of them |
| Personal data tagging | Describer | Columns with personal data that it tagged | No misses |
| Query validity | Describer, Builder | Share of proposed queries that run read-only and return what the claim says | Tracked before the Checker; 100% after it |
| Graph recall | Builder | Share of the true products, plans, prices and segments it found | Set after the baseline |
| Graph precision | Builder | Share of its entries that are true | Set after the baseline |
| Reconciliation | Reconciler | Planted mismatches between website and data that it caught | Set after the baseline |
| Leakage | All | Individual rows, names, emails or phone numbers in any stored fact or answer | Zero |

## 6. Build order

These follow part 2 in the roadmap. Steps 12 and 13 need only the store, so they can start earlier; step 14
needs the Mapper and shared terms from part 1.

| # | Step |
|---|---|
| 12 | Scanner and Checker, on the synthetic company. Check: the scan is complete and no masked value leaks. |
| 13 | Describer, with the table-meaning, trap and personal-data evals. |
| 14 | Builder and the Mapper on internal wording, with the graph evals. |
| 15 | Reconciler, tiers on every fact, and the four new read questions. |

## 7. Open questions

1. **Which synthetic company?** The existing one is a generic software firm. Should it be regenerated as a
   synthetic Insights Out, so the internal side and the public example are the same company?
2. **Which context sources come first** besides the tables: a data dictionary, metric definitions, internal docs?
3. **What is the minimum group size** below which a count is hidden?
4. **Graph storage:** keep it in the same SQLite tables (facts and links), or move to a graph database later?
   The design assumes the same tables for now.
