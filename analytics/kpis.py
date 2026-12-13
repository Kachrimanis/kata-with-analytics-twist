"""KPI calculations for the Gilded Rose analytics assignment.

Each function takes a DuckDB connection with items, sales, and daily_inventory
tables already loaded. Returns a list of dicts, one per category (or bucket).
Importable by the dashboard and the AI agent without change.
"""
import duckdb


def load_connection(data_dir: str) -> duckdb.DuckDBPyConnection:
    """Load an in-memory DuckDB connection from a data directory."""
    conn = duckdb.connect()
    for table in ("items", "sales", "daily_inventory"):
        conn.execute(
            f"CREATE TABLE {table} AS "
            f"SELECT * FROM read_csv_auto('{data_dir}/{table}.csv')"
        )
    return conn


def _rows(conn, sql, params=None):
    cur = conn.execute(sql, params) if params else conn.execute(sql)
    cols = [d[0] for d in cur.description]
    return [dict(zip(cols, row)) for row in cur.fetchall()]


def kpi1_gross_profit(conn):
    """KPI 1 (lagging): Gross profit per gold invested.

    profit = revenue - COGS - write-off cost
    normalized by total capital deployed (all units * unit_cost).
    Unsold sellable stock (quality > 0 at EOD) is an asset, not a cost.
    """
    return _rows(conn, """
        WITH sold AS (
            SELECT item_id, SUM(units) AS units_sold, SUM(revenue) AS revenue
            FROM sales
            GROUP BY item_id
        ),
        writeoffs AS (
            SELECT item_id, SUM(units_on_hand) AS wo_units
            FROM daily_inventory
            WHERE date = (SELECT MAX(date) FROM daily_inventory)
              AND quality = 0 AND units_on_hand > 0
            GROUP BY item_id
        )
        SELECT
            i.category,
            SUM(i.units_purchased * i.unit_cost)                                AS total_cost,
            SUM(COALESCE(s.revenue, 0))                                         AS revenue,
            ROUND(
                (SUM(COALESCE(s.revenue, 0))
                 - SUM(COALESCE(s.units_sold, 0) * i.unit_cost)
                 - SUM(COALESCE(wo.wo_units, 0) * i.unit_cost))
                / NULLIF(SUM(i.units_purchased * i.unit_cost), 0),
            3) AS profit_per_gold
        FROM items i
        LEFT JOIN sold      s  ON i.item_id = s.item_id
        LEFT JOIN writeoffs wo ON i.item_id = wo.item_id
        GROUP BY i.category
        ORDER BY i.category
    """)


def sell_through(conn):
    """Supporting metric: fraction of purchased units that sold."""
    return _rows(conn, """
        WITH sold AS (
            SELECT item_id, SUM(units) AS units_sold FROM sales GROUP BY item_id
        )
        SELECT
            i.category,
            SUM(i.units_purchased)                                              AS units_purchased,
            COALESCE(SUM(s.units_sold), 0)                                      AS units_sold,
            ROUND(COALESCE(SUM(s.units_sold), 0) * 1.0
                  / NULLIF(SUM(i.units_purchased), 0), 3)                       AS sell_through
        FROM items i
        LEFT JOIN sold s ON i.item_id = s.item_id
        GROUP BY i.category
        ORDER BY i.category
    """)


def kpi2_excess_obsolescence(conn):
    """KPI 2 (lagging): Excess and Obsolescence per gold invested.

    obsolescence_per_gold: cost of quality-0 unsold stock at EOD / total capital
    excess_per_gold: cost of quality>0 unsold stock at EOD / total capital
    """
    return _rows(conn, """
        WITH total_cost AS (
            SELECT category, SUM(units_purchased * unit_cost) AS total_cost
            FROM items
            GROUP BY category
        ),
        eod AS (
            SELECT d.item_id, i.category, d.units_on_hand, d.quality, i.unit_cost
            FROM daily_inventory d
            JOIN items i ON d.item_id = i.item_id
            WHERE d.date = (SELECT MAX(date) FROM daily_inventory)
              AND d.units_on_hand > 0
        )
        SELECT
            tc.category,
            tc.total_cost,
            COALESCE(SUM(CASE WHEN e.quality = 0
                              THEN e.units_on_hand * e.unit_cost ELSE 0 END), 0)
                AS obsolescence_gold,
            COALESCE(SUM(CASE WHEN e.quality > 0
                              THEN e.units_on_hand * e.unit_cost ELSE 0 END), 0)
                AS excess_gold,
            ROUND(COALESCE(SUM(CASE WHEN e.quality = 0
                                    THEN e.units_on_hand * e.unit_cost ELSE 0 END), 0)
                  / NULLIF(tc.total_cost, 0), 3)
                AS obsolescence_per_gold,
            ROUND(COALESCE(SUM(CASE WHEN e.quality > 0
                                    THEN e.units_on_hand * e.unit_cost ELSE 0 END), 0)
                  / NULLIF(tc.total_cost, 0), 3)
                AS excess_per_gold
        FROM total_cost tc
        LEFT JOIN eod e ON tc.category = e.category
        GROUP BY tc.category, tc.total_cost
        ORDER BY tc.category
    """)


def kpi3_days_on_shelf(conn):
    """KPI 3 (lagging): Days of sellable inventory per unit sold.

    SUM(units_on_hand WHERE quality > 0) / total_units_sold across all days.
    For Aged Brie the direction is reversed: more days means more value gained.
    """
    return _rows(conn, """
        WITH sellable AS (
            SELECT d.item_id, i.category, SUM(d.units_on_hand) AS unit_days
            FROM daily_inventory d
            JOIN items i ON d.item_id = i.item_id
            WHERE d.quality > 0 AND d.units_on_hand > 0
            GROUP BY d.item_id, i.category
        ),
        sold AS (
            SELECT item_id, SUM(units) AS units_sold FROM sales GROUP BY item_id
        )
        SELECT
            s.category,
            SUM(s.unit_days)                                                    AS total_unit_days,
            COALESCE(SUM(so.units_sold), 0)                                     AS total_units_sold,
            ROUND(SUM(s.unit_days) * 1.0
                  / NULLIF(COALESCE(SUM(so.units_sold), 0), 0), 1)             AS days_per_unit_sold
        FROM sellable s
        LEFT JOIN sold so ON s.item_id = so.item_id
        GROUP BY s.category
        ORDER BY s.category
    """)


def kpi4_value_change(conn):
    """KPI 4 (lagging): Value gained or lost vs arrival price per gold invested.

    arrival_price: for Legendary, base_price (fixed pricing, not quality-proportional).
                   For all others, ROUND(base_price * initial_quality / 50.0, 2).
    Negative means value was lost to decay (Normal, Conjured).
    Positive means value was gained while aging (Aged Brie, Backstage Pass).
    """
    return _rows(conn, """
        WITH arrival AS (
            SELECT item_id,
                   CASE WHEN category = 'Legendary'
                        THEN base_price
                        ELSE ROUND(base_price * initial_quality / 50.0, 2)
                   END AS arr_price
            FROM items
        ),
        total_cost AS (
            SELECT category, SUM(units_purchased * unit_cost) AS total_cost
            FROM items GROUP BY category
        )
        SELECT
            i.category,
            tc.total_cost,
            ROUND(SUM(s.units * ap.arr_price), 2)                               AS revenue_at_arrival,
            ROUND(SUM(s.revenue), 2)                                            AS actual_revenue,
            ROUND(SUM(s.revenue) - SUM(s.units * ap.arr_price), 2)             AS value_change,
            ROUND((SUM(s.revenue) - SUM(s.units * ap.arr_price))
                  / NULLIF(tc.total_cost, 0), 3)                                AS value_change_per_gold
        FROM sales s
        JOIN items i      ON s.item_id = i.item_id
        JOIN arrival ap   ON s.item_id = ap.item_id
        JOIN total_cost tc ON i.category = tc.category
        GROUP BY i.category, tc.total_cost
        ORDER BY i.category
    """)


def kpi5_quality_buckets(conn, bucket_size=5, category="Conjured"):
    """KPI 5 (leading): Profit per gold by initial quality bucket.

    Uses the same profit formula as KPI 1. Allison observes initial_quality on
    day 1 of each lot, before it sells or decays.
    """
    b = int(bucket_size)
    return _rows(conn, f"""
        WITH lot_metrics AS (
            SELECT
                i.item_id,
                CAST(FLOOR(i.initial_quality / {b}) * {b} AS INT) AS bucket_low,
                i.units_purchased * i.unit_cost                    AS total_cost,
                COALESCE(s.revenue, 0)                             AS revenue,
                COALESCE(s.units_sold, 0) * i.unit_cost            AS cogs,
                COALESCE(wo.wo_units, 0) * i.unit_cost             AS writeoff_cost
            FROM items i
            LEFT JOIN (
                SELECT item_id, SUM(revenue) AS revenue, SUM(units) AS units_sold
                FROM sales GROUP BY item_id
            ) s ON i.item_id = s.item_id
            LEFT JOIN (
                SELECT item_id, SUM(units_on_hand) AS wo_units
                FROM daily_inventory
                WHERE date = (SELECT MAX(date) FROM daily_inventory)
                  AND quality = 0 AND units_on_hand > 0
                GROUP BY item_id
            ) wo ON i.item_id = wo.item_id
            WHERE i.category = ?
        )
        SELECT
            bucket_low                                                          AS quality_min,
            bucket_low + {b} - 1                                               AS quality_max,
            COUNT(*)                                                            AS lots,
            ROUND((SUM(revenue) - SUM(cogs) - SUM(writeoff_cost))
                  / NULLIF(SUM(total_cost), 0), 3)                             AS profit_per_gold
        FROM lot_metrics
        GROUP BY bucket_low
        ORDER BY bucket_low
    """, [category])


def breakeven(conn, category="Conjured"):
    """Break-even unit cost for a category given actual sell-through and revenue."""
    return _rows(conn, """
        SELECT
            ROUND(SUM(s.revenue) / NULLIF(SUM(i.units_purchased), 0), 2)       AS breakeven_unit_cost,
            ROUND(SUM(i.units_purchased * i.unit_cost)
                  / NULLIF(SUM(i.units_purchased), 0), 2)                      AS actual_unit_cost
        FROM items i
        LEFT JOIN (
            SELECT item_id, SUM(revenue) AS revenue FROM sales GROUP BY item_id
        ) s ON i.item_id = s.item_id
        WHERE i.category = ?
    """, [category])


def pick_decay_lot(conn, category="Conjured"):
    """Pick a lot with the most days of data for the decay chart."""
    rows = _rows(conn, """
        SELECT i.item_id
        FROM items i
        JOIN daily_inventory d ON i.item_id = d.item_id
        WHERE i.category = ?
        GROUP BY i.item_id
        ORDER BY COUNT(*) DESC, i.item_id
        LIMIT 1
    """, [category])
    return rows[0]["item_id"] if rows else None


def quality_series(conn, item_id):
    """Daily quality values for one item."""
    return _rows(conn, """
        SELECT date, quality
        FROM daily_inventory
        WHERE item_id = ?
        ORDER BY date
    """, [item_id])


def lot_detail(conn, category="Conjured"):
    """Per-lot profit/gold for scatter plots and drill-downs."""
    return _rows(conn, """
        SELECT
            i.item_id,
            i.name AS product,
            i.initial_quality,
            ROUND(
                (COALESCE(s.revenue, 0)
                 - COALESCE(s.units_sold, 0) * i.unit_cost
                 - COALESCE(wo.wo_units, 0) * i.unit_cost)
                / NULLIF(i.units_purchased * i.unit_cost, 0),
            3) AS profit_per_gold
        FROM items i
        LEFT JOIN (
            SELECT item_id, SUM(revenue) AS revenue, SUM(units) AS units_sold
            FROM sales GROUP BY item_id
        ) s ON i.item_id = s.item_id
        LEFT JOIN (
            SELECT item_id, SUM(units_on_hand) AS wo_units
            FROM daily_inventory
            WHERE date = (SELECT MAX(date) FROM daily_inventory)
              AND quality = 0 AND units_on_hand > 0
            GROUP BY item_id
        ) wo ON i.item_id = wo.item_id
        WHERE i.category = ?
        ORDER BY i.initial_quality
    """, [category])


def dead_stock_units(conn, category="Conjured"):
    """Count of unsold units at quality 0 on the last day."""
    rows = _rows(conn, """
        SELECT COALESCE(SUM(d.units_on_hand), 0) AS units
        FROM daily_inventory d
        JOIN items i ON d.item_id = i.item_id
        WHERE i.category = ?
          AND d.date = (SELECT MAX(date) FROM daily_inventory)
          AND d.quality = 0 AND d.units_on_hand > 0
    """, [category])
    return rows[0]["units"] if rows else 0


def conjured_products(conn):
    """Distinct product names within the Conjured category."""
    rows = _rows(conn, """
        SELECT DISTINCT name FROM items
        WHERE category = 'Conjured' ORDER BY name
    """)
    return [r["name"] for r in rows]


def gold_back_per_100(ratio):
    """Convert a profit_per_gold ratio to 'gold back per 100 gold spent'.

    Example: -0.03 becomes 97 (you got 97 gold back for every 100 spent).
    """
    if ratio is None:
        return None
    return round(100 * (1 + ratio))


def per_100(ratio):
    """Convert a ratio to 'X per 100': 0.577 becomes 58."""
    if ratio is None:
        return None
    return round(ratio * 100)


def quality_floor_split(conn, floor=40, category="Conjured", product=None):
    """Split lots into at-or-above vs below a quality floor.

    Returns {"at_or_above": {...}, "below": {...}} where each side has:
      lots, profitable_lots, gold_back_per_100.

    If product is given, filters by item name within the category.
    """
    params = [category]
    product_filter = ""
    if product is not None:
        product_filter = "AND i.name = ?"
        params.append(product)
    params.append(floor)

    rows = _rows(conn, f"""
        WITH lot_profit AS (
            SELECT
                i.item_id,
                i.initial_quality,
                (COALESCE(s.revenue, 0)
                 - COALESCE(s.units_sold, 0) * i.unit_cost
                 - COALESCE(wo.wo_units, 0) * i.unit_cost)
                AS profit,
                i.units_purchased * i.unit_cost AS total_cost
            FROM items i
            LEFT JOIN (
                SELECT item_id, SUM(revenue) AS revenue, SUM(units) AS units_sold
                FROM sales GROUP BY item_id
            ) s ON i.item_id = s.item_id
            LEFT JOIN (
                SELECT item_id, SUM(units_on_hand) AS wo_units
                FROM daily_inventory
                WHERE date = (SELECT MAX(date) FROM daily_inventory)
                  AND quality = 0 AND units_on_hand > 0
                GROUP BY item_id
            ) wo ON i.item_id = wo.item_id
            WHERE i.category = ? {product_filter}
        )
        SELECT
            CASE WHEN initial_quality >= ? THEN 'at_or_above' ELSE 'below' END AS side,
            COUNT(*) AS lots,
            SUM(CASE WHEN profit >= 0 THEN 1 ELSE 0 END) AS profitable_lots,
            ROUND(SUM(profit) / NULLIF(SUM(total_cost), 0), 3) AS profit_per_gold
        FROM lot_profit
        GROUP BY side
        ORDER BY side
    """, params)

    result = {}
    for r in rows:
        result[r["side"]] = {
            "lots": r["lots"],
            "profitable_lots": r["profitable_lots"],
            "gold_back_per_100": gold_back_per_100(r["profit_per_gold"]),
        }
    for side in ("at_or_above", "below"):
        if side not in result:
            result[side] = {
                "lots": 0, "profitable_lots": 0, "gold_back_per_100": None,
            }
    return result
