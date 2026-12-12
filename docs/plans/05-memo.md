# Plan 05: MEMO.md

One-page recommendation memo for Allison. Five sections.

## Structure

1. **Recommendation** (2-3 sentences): Renew for one month with a minimum arrival quality of 40 in the contract. Review with the same measures at the end of the month.

2. **Why** (1 paragraph): Three things in one block.
   - The old system was wrong: it showed Conjured returning 150 gold per 100 gold spent; the real number is 97 gold. All numbers in the memo use the corrected data.
   - The ranking: for every 100 gold spent, Aged Brie brought back 185 gold, Backstage Pass 105 gold, Conjured 97 gold, Normal 66 gold. Conjured is not the worst; Normal loses more. Shifting capital to Aged Brie is attractive but depends on volume availability.
   - Where the money goes: 58 gold of every 100 gold spent on Conjured becomes unsold dead stock.

3. **The condition** (1 paragraph): Lots arriving at quality 40+ returned 141 gold per 100 gold spent; 19 of 27 were profitable. Below 40: 66 gold per 100 gold; 11 of 38 still made money. The floor at 40 is a starting threshold from one month of data. As a second lever: a price cut to 9.80 gold per unit (from 10.11) would eliminate the loss, but the quality floor is the stronger fix because it selects lots that earn profit, not just lots that lose less.

4. **Risks** (short): One month of data, 65 lots. The quality threshold is consistent across two bin widths but the sample is small. The floor improves the odds, it does not guarantee profit on every lot.

5. **Next steps** (4 items):
   1. Ask the supplier if they can guarantee quality 40+ on arrival.
   2. Review Conjured after the renewal month using the same measures.
   3. Investigate Normal items separately: they lose the most of any category (34 gold lost per 100 gold spent).
   4. Switch the inventory system to the corrected engine (already built and tested) so future reports reflect the correct decay rate.

## Phrasing

Use "for every 100 gold spent, X brought back Y gold" throughout. This matches the dashboard (delivery tab: `round(100 * (1 + ppg))`).

## Numbers to use

All come from `analytics/kpis.py` (kpi1_gross_profit, kpi2_excess_obsolescence, kpi5_quality_buckets with bucket_size=40, breakeven):
- Conjured overall: 97 gold back per 100 gold (profit/gold = -0.030)
- Above 40: 141 gold back per 100 gold (profit/gold = +0.408, 19/27 profitable)
- Below 40: 66 gold back per 100 gold (profit/gold = -0.338, 11/38 profitable)
- Old engine Conjured: 150 gold back per 100 gold (profit/gold = +0.503)
- Aged Brie: 185 gold, Backstage Pass: 105 gold, Normal: 66 gold
- Obsolescence: 0.577 per gold = 58 gold per 100 gold
- Break-even cost: 9.80 gold (actual: 10.11 gold)

## Tone

Direct recommendation. Business language. No code, no technical detail. Short sentences. Same phrasing as the dashboard.
