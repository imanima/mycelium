"""Run one step from the command line.

  python -m mycelium.marketmap.run key            save the five companies' pages and load the draft answer key
  python -m mycelium.marketmap.run graph          draw what the profiled companies share, to docs/shared-links.png
  python -m mycelium.marketmap.run extract Zep    run the Extractor on Zep's saved pages and score it
"""
import sys

from . import evals, extract, graph, key, store

if __name__ == "__main__":
    step = sys.argv[1] if len(sys.argv) > 1 else ""
    con = store.open_store()
    if step == "key":
        for company, domain in key.FIRST_FIVE.items():
            if con.execute("SELECT 1 FROM observations WHERE company = ? AND run_id = ?", (company, evals.KEY)).fetchone():
                print(f"{company:10} already loaded")
            else:
                print(f"{company:10} {key.load_draft(con, company, domain)}")
    elif step == "graph":
        g = graph.draw(con)
        print(f"{len(g['companies'])} companies name {g['named']} partners and tools; {len(g['shared'])} are named by two or more")
        print(f"direct links: {g['direct']}\nsaved {graph.OUT}")
    elif step == "extract" and len(sys.argv) > 2:
        company = sys.argv[2]
        label = extract.extract_company(con, company)
        for k, v in evals.score_extractor(con, company, label).items():
            print(f"{k:12} {v if not isinstance(v, list) else ''}")
            for item in (v if isinstance(v, list) else []):
                print(f"   {item[0]:12} {item[1]}")
    else:
        raise SystemExit(__doc__)
