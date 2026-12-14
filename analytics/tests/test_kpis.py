"""Tests for analytics/kpis.py using a small hand-computable dataset.

Dataset (5 categories, 6 items, 3 days):

  items:
    P1  Perishable  10 units  cost=5   base=10  q0=40
    D1  Durable      6 units  cost=10  base=20  q0=20  (starts low, gains value like Aged Brie)
    C1  Conjured     5 units  cost=5   base=10  q0=45
    C2  Conjured     5 units  cost=5   base=10  q0=25
    L1  Legendary    2 units  cost=300 base=500 q0=80  (fixed price, not quality-proportional)
    F1  Fractional   2 units  cost=5   base=7   q0=30  (arrival_price = ROUND(7*30/50,2) = 4.20)

  All prices = ROUND(base_price * quality / 50, 2).
  Quality values are picked to test the kpi math, they dont follow the engine rules.

  sales:
    P1 day1: 2 at q=40 price=8    rev=16
    P1 day2: 2 at q=35 price=7    rev=14     (sold below arrival price: decayed)
    D1 day1: 2 at q=20 price=8    rev=16
    D1 day2: 1 at q=25 price=10   rev=10     (sold above arrival price: gained value)
    C1 day1: 4 at q=45 price=9    rev=36
    C2 day1: 2 at q=25 price=5    rev=10
    L1 day1: 1 at price=500       rev=500    (Legendary: fixed price = base_price)
    F1 day1: 1 at price=4.20      rev=4.20   (sold at exactly arrival price: 2-decimal rounding)

  daily_inventory (EOD = day 3):
    P1 day1 q=40  hand=10 | day2 q=35 hand=8 | day3 q=0  hand=6  (6 write-offs)
    D1 day1 q=20  hand=6  | day2 q=25 hand=4 | day3 q=30 hand=3  (3 excess)
    C1 day1 q=45  hand=5  | day2 q=43 hand=1 | day3 q=0  hand=1  (1 write-off)
    C2 day1 q=25  hand=5  | day2 q=23 hand=3 | day3 q=0  hand=3  (3 write-offs)
    L1 day1 q=80  hand=2  | day2 q=80 hand=1 | day3 q=80 hand=1  (1 excess, never decays)
    F1 day1 q=30  hand=2  | day2 q=29 hand=1 | day3 q=28 hand=1  (1 excess)

Hand-calculated expected values are in each test docstring.
"""
import pytest
import duckdb
import kpis


@pytest.fixture
def conn():
    c = duckdb.connect()
    c.execute("""
        CREATE TABLE items (
            item_id VARCHAR, name VARCHAR, category VARCHAR, supplier VARCHAR,
            purchase_date DATE, units_purchased INT, unit_cost FLOAT,
            base_price FLOAT, daily_demand FLOAT, initial_sell_in INT, initial_quality INT
        )
    """)
    c.execute("""
        INSERT INTO items VALUES
        ('P1','Perishable','Perishable','S1','2026-01-01',10,  5, 10,0.5, 5,40),
        ('D1','Durable',   'Durable',  'S2','2026-01-01', 6, 10, 20,0.5,10,20),
        ('C1','ConjHigh',  'Conjured', 'S3','2026-01-01', 5,  5, 10,0.5,10,45),
        ('C2','ConjLow',   'Conjured', 'S3','2026-01-01', 5,  5, 10,0.5,10,25),
        ('L1','Legendary', 'Legendary','S4','2026-01-01', 2,300,500,0.1,99,80),
        ('F1','Fractional','Fractional','S5','2026-01-01',2,  5,  7,0.5,10,30)
    """)
    c.execute("""
        CREATE TABLE sales (
            sale_id INT, date DATE, item_id VARCHAR, units INT,
            unit_price FLOAT, revenue FLOAT
        )
    """)
    c.execute("""
        INSERT INTO sales VALUES
        (1,'2026-01-01','P1',2,  8,   16),
        (2,'2026-01-02','P1',2,  7,   14),
        (3,'2026-01-01','D1',2,  8,   16),
        (4,'2026-01-02','D1',1, 10,   10),
        (5,'2026-01-01','C1',4,  9,   36),
        (6,'2026-01-01','C2',2,  5,   10),
        (7,'2026-01-01','L1',1,500,  500),
        (8,'2026-01-01','F1',1,4.20, 4.20)
    """)
    c.execute("""
        CREATE TABLE daily_inventory (
            date DATE, item_id VARCHAR, name VARCHAR, category VARCHAR,
            sell_in INT, quality INT, unit_price FLOAT, units_on_hand INT
        )
    """)
    c.execute("""
        INSERT INTO daily_inventory VALUES
        ('2026-01-01','P1','Perishable','Perishable', 5,40, 8,   10),
        ('2026-01-02','P1','Perishable','Perishable', 4,35, 7,    8),
        ('2026-01-03','P1','Perishable','Perishable', 3, 0, 0,    6),
        ('2026-01-01','D1','Durable',  'Durable',   10,20, 8,    6),
        ('2026-01-02','D1','Durable',  'Durable',    9,25,10,    4),
        ('2026-01-03','D1','Durable',  'Durable',    8,30,12,    3),
        ('2026-01-01','C1','ConjHigh', 'Conjured',  10,45, 9,    5),
        ('2026-01-02','C1','ConjHigh', 'Conjured',   9,43, 9,    1),
        ('2026-01-03','C1','ConjHigh', 'Conjured',   8, 0, 0,    1),
        ('2026-01-01','C2','ConjLow',  'Conjured',  10,25, 5,    5),
        ('2026-01-02','C2','ConjLow',  'Conjured',   9,23, 5,    3),
        ('2026-01-03','C2','ConjLow',  'Conjured',   8, 0, 0,    3),
        ('2026-01-01','L1','Legendary','Legendary', 99,80,500,   2),
        ('2026-01-02','L1','Legendary','Legendary', 99,80,500,   1),
        ('2026-01-03','L1','Legendary','Legendary', 99,80,500,   1),
        ('2026-01-01','F1','Fractional','Fractional',10,30,4.20, 2),
        ('2026-01-02','F1','Fractional','Fractional', 9,29,4.06, 1),
        ('2026-01-03','F1','Fractional','Fractional', 8,28,3.92, 1)
    """)
    yield c
    c.close()


def by_cat(rows):
    return {r["category"]: r for r in rows}


def test_kpi1_gross_profit(conn):
    """
    Perishable: revenue=30, COGS=4*5=20, write-off=6*5=30, total_cost=50
                profit=(30-20-30)/50 = -20/50 = -0.400
    Durable:    revenue=26, COGS=3*10=30, write-off=0 (q=30>0), total_cost=60
                profit=(26-30-0)/60 = -4/60 = -0.067
    Conjured:   revenue=46, COGS=(4+2)*5=30, write-off=(1+3)*5=20, total_cost=50
                profit=(46-30-20)/50 = -4/50 = -0.080
    """
    rows = by_cat(kpis.kpi1_gross_profit(conn))
    assert rows["Perishable"]["profit_per_gold"] == pytest.approx(-0.400, abs=1e-3)
    assert rows["Durable"]["profit_per_gold"]    == pytest.approx(-0.067, abs=1e-3)
    assert rows["Conjured"]["profit_per_gold"]   == pytest.approx(-0.080, abs=1e-3)


def test_sell_through(conn):
    """
    Perishable: 4/10 = 0.400
    Durable:    3/6  = 0.500
    Conjured:   6/10 = 0.600
    """
    rows = by_cat(kpis.sell_through(conn))
    assert rows["Perishable"]["sell_through"] == pytest.approx(0.400, abs=1e-3)
    assert rows["Durable"]["sell_through"]    == pytest.approx(0.500, abs=1e-3)
    assert rows["Conjured"]["sell_through"]   == pytest.approx(0.600, abs=1e-3)


def test_kpi2_excess_obsolescence(conn):
    """
    Perishable: EOD q=0, 6 units -> obs=6*5=30, exc=0
                obs/gold=30/50=0.600, exc/gold=0.000
    Durable:    EOD q=30>0, 3 units -> obs=0, exc=3*10=30
                obs/gold=0.000, exc/gold=30/60=0.500
    Conjured:   C1 EOD 1 unit q=0, C2 EOD 3 units q=0 -> obs=(1+3)*5=20, exc=0
                obs/gold=20/50=0.400, exc/gold=0.000
    """
    rows = by_cat(kpis.kpi2_excess_obsolescence(conn))
    assert rows["Perishable"]["obsolescence_per_gold"] == pytest.approx(0.600, abs=1e-3)
    assert rows["Perishable"]["excess_per_gold"]       == pytest.approx(0.000, abs=1e-3)
    assert rows["Durable"]["obsolescence_per_gold"]    == pytest.approx(0.000, abs=1e-3)
    assert rows["Durable"]["excess_per_gold"]          == pytest.approx(0.500, abs=1e-3)
    assert rows["Conjured"]["obsolescence_per_gold"]   == pytest.approx(0.400, abs=1e-3)
    assert rows["Conjured"]["excess_per_gold"]         == pytest.approx(0.000, abs=1e-3)


def test_kpi3_days_on_shelf(conn):
    """
    Perishable: day1 q=40>0 hand=10 + day2 q=35>0 hand=8 = 18; day3 q=0 not counted
                18/4 sold = 4.5
    Durable:    day1=6 + day2=4 + day3=3 = 13 unit-days (all q>0)
                13/3 sold = 4.3
    Conjured:   C1 day1=5 + day2=1 (q=43>0) + C2 day1=5 + day2=3 (q=23>0) = 14
                day3 q=0 not counted; 14/6 sold = 2.3
    """
    rows = by_cat(kpis.kpi3_days_on_shelf(conn))
    assert rows["Perishable"]["days_per_unit_sold"] == pytest.approx(4.5, abs=0.1)
    assert rows["Durable"]["days_per_unit_sold"]    == pytest.approx(4.3, abs=0.1)
    assert rows["Conjured"]["days_per_unit_sold"]   == pytest.approx(2.3, abs=0.1)


def test_kpi4_value_change(conn):
    """
    Perishable: arrival_price=ROUND(10*40/50,2)=8.0; at_arrival=4*8=32; actual=30
                value_change=(30-32)/50 = -2/50 = -0.040  (sold below arrival: decayed)
    Durable:    arrival_price=ROUND(20*20/50,2)=8.0; at_arrival=3*8=24; actual=26
                value_change=(26-24)/60 = 2/60 = +0.033   (sold above arrival: gained value)
    Conjured:   C1 arr=ROUND(10*45/50,2)=9.0, 4 units -> at_arrival=36; actual=36
                C2 arr=ROUND(10*25/50,2)=5.0, 2 units -> at_arrival=10; actual=10
                value_change=(46-46)/50 = 0.000
    Legendary:  arrival_price=base_price=500 (not quality-proportional)
                1 unit sold at 500; at_arrival=500; actual=500
                value_change=0/600 = 0.000
                (without the Legendary fix, old code would use ROUND(500*80/50,2)=800,
                 giving value_change=(500-800)/600 = -0.500 - wrong)
    Fractional: arrival_price=ROUND(7*30/50,2)=4.20 (not 4, the 0-decimal rounding)
                1 unit sold at 4.20; at_arrival=4.20; actual=4.20
                value_change=0/10 = 0.000
                (without the 2-decimal fix, old code would use ROUND(7*30/50)=4,
                 giving value_change=(4.20-4.0)/10 = +0.020 - wrong)
    """
    rows = by_cat(kpis.kpi4_value_change(conn))
    assert rows["Perishable"]["value_change_per_gold"]  == pytest.approx(-0.040, abs=1e-3)
    assert rows["Durable"]["value_change_per_gold"]     == pytest.approx(0.033,  abs=1e-3)
    assert rows["Conjured"]["value_change_per_gold"]    == pytest.approx(0.000,  abs=1e-3)
    assert rows["Legendary"]["value_change_per_gold"]   == pytest.approx(0.000,  abs=1e-3)
    assert rows["Fractional"]["value_change_per_gold"]  == pytest.approx(0.000,  abs=1e-3)


def test_kpi5_quality_buckets(conn):
    """
    bucket_size=10:
      q20-29 (C2 only): profit=(10-10-15)/25 = -15/25 = -0.600, 1 lot
      q40-49 (C1 only): profit=(36-20-5)/25  = +11/25 = +0.440, 1 lot
    """
    rows = {r["quality_min"]: r for r in kpis.kpi5_quality_buckets(conn, bucket_size=10)}
    assert rows[20]["lots"]            == 1
    assert rows[20]["profit_per_gold"] == pytest.approx(-0.600, abs=1e-3)
    assert rows[40]["lots"]            == 1
    assert rows[40]["profit_per_gold"] == pytest.approx(0.440,  abs=1e-3)


def test_breakeven(conn):
    """
    total_revenue=46, units_purchased=10 -> breakeven=46/10=4.60
    total_cost=50, units=10              -> actual=50/10=5.00
    """
    rows = kpis.breakeven(conn)
    assert rows[0]["breakeven_unit_cost"] == pytest.approx(4.60, abs=0.01)
    assert rows[0]["actual_unit_cost"]    == pytest.approx(5.00, abs=0.01)


def test_lot_detail(conn):
    """
    C1 (quality 45): profit=(36-20-5)/25  = 11/25 = 0.440
    C2 (quality 25): profit=(10-10-15)/25 = -15/25 = -0.600
    """
    rows = {r["item_id"]: r for r in kpis.lot_detail(conn)}
    assert rows["C1"]["initial_quality"] == 45
    assert rows["C1"]["profit_per_gold"] == pytest.approx(0.440, abs=1e-3)
    assert rows["C1"]["product"] == "ConjHigh"
    assert rows["C2"]["initial_quality"] == 25
    assert rows["C2"]["profit_per_gold"] == pytest.approx(-0.600, abs=1e-3)
    assert rows["C2"]["product"] == "ConjLow"


def test_gold_back_per_100():
    """
    -0.03 -> 97 (got 97 back per 100 spent)
     0.50 -> 150
     0.00 -> 100 (break-even)
     None -> None
    """
    assert kpis.gold_back_per_100(-0.03) == 97
    assert kpis.gold_back_per_100(0.50) == 150
    assert kpis.gold_back_per_100(0.00) == 100
    assert kpis.gold_back_per_100(None) is None


def test_per_100():
    """0.577 -> 58, 0.0 -> 0, None -> None."""
    assert kpis.per_100(0.577) == 58
    assert kpis.per_100(0.0) == 0
    assert kpis.per_100(None) is None


def test_breakeven_savings_per_100(conn):
    """
    breakeven=4.60, actual=5.00
    savings = (5.00-4.60)/5.00 * 100 = 8
    """
    assert kpis.breakeven_savings_per_100(conn) == 8


def test_quality_floor_split(conn):
    """
    floor=40:
      at_or_above: C1 (quality 45), profit=(36-20-5)/25=0.440
        1 lot, 1 profitable, gold_back=round(100*(1+0.440))=144
      below: C2 (quality 25), profit=(10-10-15)/25=-0.600
        1 lot, 0 profitable, gold_back=round(100*(1+(-0.600)))=40
    """
    result = kpis.quality_floor_split(conn, floor=40)

    above = result["at_or_above"]
    assert above["lots"] == 1
    assert above["profitable_lots"] == 1
    assert above["gold_back_per_100"] == 144

    below = result["below"]
    assert below["lots"] == 1
    assert below["profitable_lots"] == 0
    assert below["gold_back_per_100"] == 40


def test_quality_floor_split_by_product(conn):
    """
    product='ConjHigh' (C1, quality 45): only 1 lot, above floor 40.
      at_or_above: 1 lot, 1 profitable, gold_back=144
      below: 0 lots (empty side)
    """
    result = kpis.quality_floor_split(conn, floor=40, product="ConjHigh")

    above = result["at_or_above"]
    assert above["lots"] == 1
    assert above["profitable_lots"] == 1
    assert above["gold_back_per_100"] == 144

    below = result["below"]
    assert below["lots"] == 0
    assert below["gold_back_per_100"] is None
