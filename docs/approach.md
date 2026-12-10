# Approach

## Step 1: the engine

- I started with tests, not with the refactor. The old code had no real tests, so first I locked what it does today: an approval test that runs the fixture items for 30 days, and unit tests for every rule and its edge cases (sell by day, quality 0 and 50, the backstage pass thresholds, the last day before the concert).
- Then I refactored update_quality into one block per item type, so each block matches one rule in the requirements. The approval test passed without changing its approved output, which shows the behavior stayed the same.
- Added the Conjured rule in a separate commit, after the refactor. The fixture has a Conjured Mana Cake, so the approval output had to change, and I checked that only the Mana Cake lines changed before I approved it.
- Conjured items are recognised by a name that starts with "Conjured". That is an assumption, explained in docs/decisions/0001-conjured-recognition.md.