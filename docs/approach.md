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