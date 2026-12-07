# Results

Measured runs, newest first. Each entry says what was run, how, and what the numbers do and do not show.

## 2026-12-07: first Extractor run, Zep

**What ran.** The Extractor (prompt v1) read Zep's 8 saved pages. Its facts went through the Validator and
were scored against the 33 facts collected by hand for Zep. Run label: `extractor-v1-20261207T000536`.

**How it ran, honestly.** The model was Claude's small model (`claude-haiku-5-5`), called through Claude
Code and not through the API, because no API key was in `.env`. Same instructions, same checker, same
scoring. Three differences from the designed run: cost and tokens were not measured, the output shape was
enforced by code afterwards and not by the API, and the readers had file tools, which the designed
Extractor does not.

| Measure | Result | Meaning |
|---|---|---|
| Facts proposed | 244 | 174 after removing repeats of the same fact from different pages |
| Grounding | 100% (244 of 244) | Every quote was found on the saved page, first attempt, no retries |
| Recall | 82% (27 of 33) | Share of the hand-collected facts the agent also found |
| Precision | 25% | Share of the agent's facts that are in the hand-collected list. A floor, see below |
| Cost | not measured | |

**What it missed (6).** The product "Zep SDKs and MCP", the buyer "venture-backed startups", and four
needs: governance and compliance, traceability, outdated facts, rising AI token costs. Four of six are
needs. The agent reads what a company says it sells more easily than what problem a customer has.

**What it found that the hand list lacks (184).** Mostly real: integrations (Slack, Microsoft Teams,
Google Drive, Snowflake, Databricks, Notion, Gmail, BigQuery), compliance claims (SOC 2 Type II, HIPAA
BAA), plans and prices, events. So the 25% precision says the hand list is short, not that the agent is
wrong. Nobody has reviewed these 184 yet.

**Three weaknesses this run exposed.**

1. **The quote check is too easy to pass.** A quote of one word, such as "Slack", is on the page, so it
   passes. It proves the word appears, not that the fact is true. Fix: require a quote long enough to
   carry the claim.
2. **Repeats.** The same fact from several pages is stored several times (the footer line with the
   company's legal name came back from five pages). Fix: merge repeats before scoring; that is the
   Mapper's job, which is not built.
3. **Needs are under-found.** Fix: a prompt change, which is what the Improver is for; not built.

**Not yet done.** A run through the API with a key, which gives measured cost. A person reviewing the
184 new facts. The other four companies.
