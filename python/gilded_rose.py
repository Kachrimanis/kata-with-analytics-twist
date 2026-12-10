# -*- coding: utf-8 -*-

class GildedRose(object):

    def __init__(self, items):
        self.items = items

    def update_quality(self):
        for item in self.items:
            if item.name == "Sulfuras, Hand of Ragnaros":
                pass

            elif item.name == "Aged Brie":
                increase = 2 if item.sell_in <= 0 else 1
                item.quality = min(50, item.quality + increase)
                item.sell_in -= 1

            elif item.name == "Backstage passes to a TAFKAL80ETC concert":
                if item.sell_in <= 0:
                    item.quality = 0
                elif item.sell_in <= 5:
                    item.quality = min(50, item.quality + 3)
                elif item.sell_in <= 10:
                    item.quality = min(50, item.quality + 2)
                else:
                    item.quality = min(50, item.quality + 1)
                item.sell_in -= 1

            elif item.name.startswith("Conjured"):
                rate = 4 if item.sell_in <= 0 else 2
                item.quality = max(0, item.quality - rate)
                item.sell_in -= 1

            else:  # Normal
                rate = 2 if item.sell_in <= 0 else 1
                item.quality = max(0, item.quality - rate)
                item.sell_in -= 1


class Item:
    def __init__(self, name, sell_in, quality):
        self.name = name
        self.sell_in = sell_in
        self.quality = quality

    def __repr__(self):
        return "%s, %s, %s" % (self.name, self.sell_in, self.quality)
