# Plan 05: MEMO.md

One-page recommendation memo for Allison. Plain words, no KPI labels.

## Glossary line

One sentence early in the memo: a lot is one batch of one product, quality goes from 0 (unsellable) to 50 (best price), and the selling price follows quality.

## Structure

1. **Recommendation** (2-3 sentences): Renew the Conjured supplier for one month on better terms. The memo gives Allison three options to negotiate with, not a decision.

2. **Why** (1 paragraph): Three things.
   - The old system was wrong: it showed Conjured returning 150 gold per 100 gold spent; the real number is 97 gold. All numbers in the memo use the corrected data.
   - The ranking: for every 100 gold spent, Aged Brie brought back 185 gold, Backstage Pass 105 gold, Conjured 97 gold, Normal 66 gold. Conjured is not the worst; Normal loses more.
   - Where the money goes: 58 gold of every 100 gold spent on Conjured becomes unsold dead stock.

3. **Options** (the negotiation levers):
   a. Ask for quality 40 or higher on arrival. Strongest lever. Above 40: 141 gold back per 100 spent, 19 of 27 lots profitable. Below 40: 66 gold back, 11 of 38 profitable. Holds for both products: Mana Cake (above 122, below 75) and Healing Draught (above 161, below 54). Cost: 38 of the 65 lots would not qualify.
   b. Ask for a lower price, about 3 gold less per 100. That is break-even: it stops the loss but does not fix the bad lots.
   c. Both, if the supplier agrees.
   If she has to pick one: (a), because it selects lots that earn profit, not just lots that lose less.

4. **Risks** (short):
   - All 65 Conjured lots were purchased between 29 August and 1 September and sold during September, so this is one order, not a month of separate deliveries.
   - The corrected numbers replay the same lots and customers with the right decay rule. They show what September would have looked like, not something we observed directly.
   - The quality floor at 40 is a starting threshold from one month of data. It improves the odds but does not guarantee profit on every lot.

5. **Next steps** (4 items):
   1. Ask the supplier whether they can guarantee quality 40 or above on arrival.
   2. Review Conjured after the renewal month using the same measures.
   3. Investigate Normal items separately: they lose the most of any category (34 gold per 100 gold spent goes to waste).
   4. Switch the inventory system to the corrected engine (already built and tested) so future reports reflect the correct decay rate.

6. One line at the end: "The numbers behind this memo are in the app."

## Word choices

- Use "spent" everywhere, never "invested" or "capital".
- Use "gold less per 100" for the break-even lever, no percentages, no per-unit price.
- No KPI labels, no code references, no technical terms.
- "Lot" and "quality" are explained in the glossary line.

## Numbers to use

All come from `analytics/kpis.py`:
- Conjured overall: 97 gold back per 100 spent (profit_per_gold = -0.030)
- Above 40: 141 gold back per 100 spent (ppg +0.408, 19/27 profitable)
- Below 40: 66 gold back per 100 spent (ppg -0.338, 11/38 profitable)
- Per product at floor 40:
  - Mana Cake: above 122, below 75
  - Healing Draught: above 161, below 54
- Old engine Conjured: 150 gold back per 100 spent (ppg +0.503)
- Aged Brie: 185, Backstage Pass: 105, Normal: 66
- Obsolescence: 0.577 per gold = 58 gold per 100
- Break-even savings: 3 gold less per 100 (breakeven_savings_per_100)
- Purchase dates: 29 Aug - 1 Sep; sale dates: 1 Sep - 18 Sep
- 65 Conjured lots total; 27 at or above quality 40, 38 below

## Tone

Direct recommendation. Business language. No code, no technical detail. Short sentences. One page.
