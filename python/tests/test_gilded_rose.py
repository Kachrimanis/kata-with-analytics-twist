# -*- coding: utf-8 -*-
import pytest

from gilded_rose import Item, GildedRose


def run(name, sell_in, quality):
    """Run one update cycle and return the item."""
    item = Item(name, sell_in, quality)
    GildedRose([item]).update_quality()
    return item


# ---------------------------------------------------------------------------
# Normal items
# ---------------------------------------------------------------------------

def test_normal_quality_decreases_before_sell_by():
    item = run("+5 Dexterity Vest", sell_in=5, quality=10)
    assert item.quality == 9
    assert item.sell_in == 4


def test_normal_double_decay_after_sell_by():
    item = run("+5 Dexterity Vest", sell_in=-1, quality=10)
    assert item.quality == 8


def test_normal_double_decay_on_sell_in_zero():
    # on the sell by day the item already loses double
    item = run("+5 Dexterity Vest", sell_in=0, quality=10)
    assert item.quality == 8


def test_normal_quality_never_negative():
    item = run("+5 Dexterity Vest", sell_in=5, quality=0)
    assert item.quality == 0


def test_normal_quality_never_negative_after_sell_by():
    item = run("+5 Dexterity Vest", sell_in=-1, quality=1)
    assert item.quality == 0


def test_normal_quality_zero_after_sell_by_stays_zero():
    item = run("+5 Dexterity Vest", sell_in=-1, quality=0)
    assert item.quality == 0


# ---------------------------------------------------------------------------
# Aged Brie
# ---------------------------------------------------------------------------

def test_aged_brie_increases_before_sell_by():
    item = run("Aged Brie", sell_in=5, quality=10)
    assert item.quality == 11

def test_aged_brie_increases_by_2_on_sell_by_day():
    item = run("Aged Brie", sell_in=0, quality=10)
    assert item.quality == 12


def test_aged_brie_increases_faster_after_sell_by():
    item = run("Aged Brie", sell_in=-1, quality=10)
    assert item.quality == 12


def test_aged_brie_quality_cap_at_50():
    item = run("Aged Brie", sell_in=5, quality=50)
    assert item.quality == 50


def test_aged_brie_quality_cap_before_reaching_50_after_sell_by():
    item = run("Aged Brie", sell_in=-1, quality=49)
    assert item.quality == 50


def test_aged_brie_quality_cap_at_50_after_sell_by():
    item = run("Aged Brie", sell_in=-1, quality=50)
    assert item.quality == 50


# ---------------------------------------------------------------------------
# Backstage passes
# ---------------------------------------------------------------------------

BACKSTAGE = "Backstage passes to a TAFKAL80ETC concert"


def test_backstage_more_than_10_days_increases_by_1():
    item = run(BACKSTAGE, sell_in=15, quality=20)
    assert item.quality == 21


def test_backstage_exactly_11_days_increases_by_1():
    item = run(BACKSTAGE, sell_in=11, quality=20)
    assert item.quality == 21


def test_backstage_10_days_or_fewer_increases_by_2():
    item = run(BACKSTAGE, sell_in=10, quality=20)
    assert item.quality == 22


def test_backstage_exactly_6_days_increases_by_2():
    item = run(BACKSTAGE, sell_in=6, quality=20)
    assert item.quality == 22


def test_backstage_5_days_or_fewer_increases_by_3():
    item = run(BACKSTAGE, sell_in=5, quality=20)
    assert item.quality == 23

def test_backstage_last_day_before_concert_increases_by_3():
    item = run(BACKSTAGE, sell_in=1, quality=20)
    assert item.quality == 23

def test_backstage_quality_capped_at_50_in_plus_2_range():
    item = run(BACKSTAGE, sell_in=10, quality=49)
    assert item.quality == 50


def test_backstage_quality_capped_at_50_in_plus_3_range():
    item = run(BACKSTAGE, sell_in=5, quality=49)
    assert item.quality == 50


def test_backstage_quality_capped_at_50_would_exceed_in_plus_3_range():
    item = run(BACKSTAGE, sell_in=5, quality=48)
    assert item.quality == 50


def test_backstage_quality_zero_after_concert():
    item = run(BACKSTAGE, sell_in=0, quality=20)
    assert item.quality == 0


def test_backstage_quality_zero_after_concert_already_zero():
    item = run(BACKSTAGE, sell_in=0, quality=0)
    assert item.quality == 0


# ---------------------------------------------------------------------------
# Conjured items
# ---------------------------------------------------------------------------

def test_conjured_loses_2_before_sell_by():
    item = run("Conjured Mana Cake", sell_in=5, quality=10)
    assert item.quality == 8


def test_conjured_loses_4_after_sell_by():
    item = run("Conjured Mana Cake", sell_in=-1, quality=10)
    assert item.quality == 6


def test_conjured_quality_never_negative_quality_1_before_sell_by():
    item = run("Conjured Mana Cake", sell_in=5, quality=1)
    assert item.quality == 0


def test_conjured_quality_never_negative_quality_3_after_sell_by():
    item = run("Conjured Mana Cake", sell_in=-1, quality=3)
    assert item.quality == 0


def test_conjured_quality_never_negative_quality_0():
    item = run("Conjured Mana Cake", sell_in=5, quality=0)
    assert item.quality == 0


def test_conjured_quality_never_negative_quality_0_after_sell_by():
    item = run("Conjured Mana Cake", sell_in=-1, quality=0)
    assert item.quality == 0


# ---------------------------------------------------------------------------
# Sulfuras
# ---------------------------------------------------------------------------

SULFURAS = "Sulfuras, Hand of Ragnaros"


def test_sulfuras_never_changes():
    item = run(SULFURAS, sell_in=0, quality=80)
    assert item.quality == 80
    assert item.sell_in == 0


def test_sulfuras_negative_sell_in_never_changes():
    item = run(SULFURAS, sell_in=-1, quality=80)
    assert item.quality == 80
    assert item.sell_in == -1
