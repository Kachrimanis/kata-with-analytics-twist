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