# 0001: How Conjured items are recognised

## Decision

Conjured items are identified by `item.name.startswith("Conjured")`.

## Context

The `Item` class cannot be changed (kata rule), so there is no category field available
to the engine. Recognition must come from the name alone.

Items in the fixture: "Conjured Mana Cake".
Items in the data: "Conjured Mana Cake", "Conjured Healing Draught".

Every Conjured item from this supplier starts with the word "Conjured".

## Why not `"Conjured" in item.name`

A name like "Backstage passes to the Conjured Echoes concert" would match by mistake.
The contains check is riskier and no such ambiguous name exists in the data to justify it.

## Assumption

All Conjured items from this supplier will continue to be named with "Conjured" as the
first word. This is true for every item in the fixture and the dataset.

## What changes if names change

One line in the engine - the `startswith` check in the Conjured elif - plus the
corresponding unit test. No other code is affected.
