# Approach

## Step 1: the engine

- I started with tests, not with the refactor. The old code had no real tests, so first I locked what it does today: an approval test that runs the fixture items for 30 days, and unit tests for every rule and its edge cases (sell by day, quality 0 and 50, the backstage pass thresholds, the last day before the concert).
- Then I refactored update_quality into one block per item type, so each block matches one rule in the requirements. The approval test passed without changing its approved output, which shows the behavior stayed the same.
- Added the Conjured rule in a separate commit, after the refactor. The fixture has a Conjured Mana Cake, so the approval output had to change, and I checked that only the Mana Cake lines changed before I approved it.
- Conjured items are recognised by a name that starts with "Conjured". That is an assumption, explained in docs/decisions/0001-conjured-recognition.md.

## Step 2: the data

- I profiled data/ starting from the rules in the data dictionary and the requirements (quality between 0 and 50, Sulfuras always 80, one row per item per day, the price formula, stock going down by the units sold), with one SQL check per rule in DuckDB. Before trusting the checks I ran them on the clean datasets, where they find nothing.
- I cleaned with one rule: recover the value first and drop only what can't be recovered. The data repeats information (the price comes from quality, sell_in goes down by 1 a day, stock goes down by the units sold), so most bad values could be recovered. Every change is logged in data_cleaned/changes.csv. Sep 18 is missing for all items and I left it out.
- To check the cleaning I compared it with clean data from the original engine, generated without the noise. Every row matches except Sep 18, so the two assumptions in docs/data_quality.md hold.
- Then I compared the original engine with mine, both without noise. Only Conjured items change: quality, price, stock and sales. That difference is what the old system got wrong about the supplier.
- No data check finds the Conjured problem. The Conjured rows look fine: quality is between 0 and 50, the price matches the quality and the stock matches the sales. They are just calculated with the wrong rule, losing 1 quality a day instead of 2. The checks find broken data, not a wrong rule. I found it from the requirements.

## Step 3: the KPIs

- I compare categories per gold spent, because they have different sizes.
- Most KPIs tell what happened in September. I added quality on arrival as a leading one, because Allison can check it the day a lot arrives and it predicts if the lot will make money.
- I ran every KPI on the old engine data and on the corrected data. The old data makes Conjured look like a good deal, the corrected data doesn't. This is why the engine had to be fixed first.
- I didn't look at Conjured alone. Normal loses more, so the question for Allison is "compared to what".
- For the quality threshold I tried two bucket sizes, so it isn't picked to fit the data.
- The KPI queries are in one module with tests, so the doc, the dashboard and the agent use the same numbers.

## Step 4: the dashboard

- The first version had too much in it: a toggle between the old and the new engine, five charts on one page and a lot of custom HTML. I used it as Allison would and it was confusing, so I redesigned it.
- Four pages, each one answers one question: should we renew, what quality to ask for, the five measures, can we trust the data.
- One unit for money everywhere, gold back per 100 spent, the same as in the memo.
- Every number on a page comes from analytics/kpis.py. The app only shows them.
- Building the quality page I found two things that changed the memo. All Conjured lots were bought in the first days of September, so it is one order. And the line at 40 holds for both Conjured products, so it is about quality and not about which product.

## Step 5: the memo

- Allison negotiates with the supplier, so the memo gives her options instead of one answer: a minimum quality, a lower price or both, and says which one I would pick.
- The break-even price was an average of two products with different costs, so I wrote it as gold less per 100 instead of a price per unit.
- The risks say what the data can't show: it is one order, and the corrected numbers show what September would have looked like with the right rule, not what happened.

## Step 6: RDF

- I hadn't used RDF before. First I asked what it is and how one rule looks as a SPARQL update. Before any code I decided how I would know it works: the same tests and the same approval output as the Python engine.
- The engine as RDF: items are triples, and each rule in the requirements is one SPARQL update. It passes the 31 unit tests and the 30-day approval test, with the same approved file as the Python engine.
- One KPI in SPARQL, gold back per 100, gives the same numbers as kpis.py. rdflib is slow on big joins, so the queries sum three things and Python puts them together.
- For a problem this small RDF doesn't add much over Python and DuckDB. It helps more when data from different systems has to be linked.

## Step 7: the agent

- The agent answers only from our KPI functions, or from a read-only SQL query when no function fits. Under every answer it shows which tool ran and what it returned.
- Code checks that every number in the answer came from a tool. The model has to call a tool first, and it refuses through a tool too, so the code can see it.
- The agent's SQL can't read files or the internet. There are limits on time, rows and tool calls. The key is not in the repo.
- I tested it with 21 questions where we computed the answers ourselves, each run 3 times. In the first run it sometimes refused in plain text instead of using the tool. I fixed that in code, not with a stricter prompt.
- Two later failures were different: one was a real problem in the agent, the other a bug in the test. I read each failure before fixing anything.

## Step 8: hygiene and deploy

- Before handing in I asked for an audit with separate reviewers. Two of its findings were wrong, so I checked those too.
- ruff, a pre-commit hook, CI on every push that builds the data on a clean machine, test coverage in the output, and type hints on the functions other modules use.
- make check-data profiles a new export, cleans it and profiles it again, so next month nobody repeats the steps by hand.
- The app runs on Streamlit Community Cloud and builds its data the first time it starts. I kept the old engine as a file for that, so no git history is needed.