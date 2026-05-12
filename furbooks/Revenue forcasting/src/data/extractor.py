"""Pull raw feature tables from Redshift for revenue forecasting."""

import psycopg2
import pandas as pd
from src.utils.logging import get_logger

logger = get_logger(__name__)

_UNLMTD_ENTITY_TYPES = {"revenue": ("PLAN",), "renewals": ("PLAN", "COMPOSITE_ITEM")}


def _query(dsn: str, sql: str) -> pd.DataFrame:
    with psycopg2.connect(dsn) as conn:
        return pd.read_sql(sql, conn)


def _in_clause(values: tuple | list) -> str:
    return "(" + ", ".join(f"'{v}'" for v in values) + ")"


def fetch_mrr(dsn: str, vertical: str = "UNLMTD",
              entity_types: tuple | list = ("PLAN",)) -> pd.DataFrame:
    """Monthly PROCESSED MRR from revenue_recognitions.

    Returns columns: month, mrr, plan_count, unique_customers.
    """
    sql = f"""
        SELECT
            DATE_TRUNC('month', to_be_recognised_on)::DATE                                        AS month,
            SUM(COALESCE(json_extract_path_text(monetary_components,'taxableAmount'),'0')::FLOAT)  AS mrr,
            COUNT(*)                                                                               AS plan_count,
            COUNT(DISTINCT invoiceable_group_id)                                                   AS unique_customers
        FROM furbooks_evolve.revenue_recognitions
        WHERE vertical                = '{vertical}'
          AND accountable_entity_type IN {_in_clause(entity_types)}
          AND state                   = 'PROCESSED'
          AND deleted_at              IS NULL
          AND is_migrated             = 'false'
        GROUP BY 1
        ORDER BY 1
    """
    logger.info("Fetching PROCESSED MRR for vertical=%s entity_types=%s", vertical, entity_types)
    df = _query(dsn, sql)
    df["month"] = pd.to_datetime(df["month"])
    return df


def fetch_future_mrr(dsn: str, vertical: str = "UNLMTD",
                     entity_types: tuple | list = ("PLAN",)) -> pd.DataFrame:
    """Already-booked FUTURE revenue recognitions (leading indicator / lower bound).

    Returns columns: month, future_mrr_booked.
    """
    sql = f"""
        SELECT
            DATE_TRUNC('month', to_be_recognised_on)::DATE                                        AS month,
            SUM(COALESCE(json_extract_path_text(monetary_components,'taxableAmount'),'0')::FLOAT)  AS future_mrr_booked
        FROM furbooks_evolve.revenue_recognitions
        WHERE vertical                = '{vertical}'
          AND accountable_entity_type IN {_in_clause(entity_types)}
          AND state                   = 'FUTURE'
          AND deleted_at              IS NULL
          AND is_migrated             = 'false'
        GROUP BY 1
        ORDER BY 1
    """
    logger.info("Fetching FUTURE MRR for vertical=%s entity_types=%s", vertical, entity_types)
    df = _query(dsn, sql)
    df["month"] = pd.to_datetime(df["month"])
    return df


def fetch_renewals(dsn: str, vertical: str = "UNLMTD",
                   entity_types: tuple | list = ("PLAN", "COMPOSITE_ITEM")) -> pd.DataFrame:
    """Monthly renewal counts split by state for renewal rate calculation.

    Returns columns: month, applied, cancelled, total_renewals.
    """
    sql = f"""
        SELECT
            DATE_TRUNC('month', applicable_on)::DATE                           AS month,
            SUM(CASE WHEN state = 'APPLIED'   THEN 1 ELSE 0 END)::FLOAT       AS applied,
            SUM(CASE WHEN state = 'CANCELLED' THEN 1 ELSE 0 END)::FLOAT       AS cancelled,
            COUNT(*)                                                            AS total_renewals
        FROM order_management_systems_evolve.renewals
        WHERE vertical    = '{vertical}'
          AND entity_type IN {_in_clause(entity_types)}
          AND applicable_on IS NOT NULL
        GROUP BY 1
        ORDER BY 1
    """
    logger.info("Fetching renewals for vertical=%s entity_types=%s", vertical, entity_types)
    df = _query(dsn, sql)
    df["month"] = pd.to_datetime(df["month"])
    return df


def fetch_new_orders(dsn: str, vertical: str = "UNLMTD") -> pd.DataFrame:
    """Monthly fulfilled order counts (new subscriber acquisitions).

    Returns columns: month, new_orders, cancelled_orders.
    """
    sql = f"""
        SELECT
            DATE_TRUNC('month', created_at)::DATE                              AS month,
            SUM(CASE WHEN state = 'FULFILLED' THEN 1 ELSE 0 END)              AS new_orders,
            SUM(CASE WHEN state = 'CANCELLED' THEN 1 ELSE 0 END)              AS cancelled_orders
        FROM order_management_systems_evolve.orders
        WHERE vertical = '{vertical}'
        GROUP BY 1
        ORDER BY 1
    """
    logger.info("Fetching new orders for vertical=%s", vertical)
    df = _query(dsn, sql)
    df["month"] = pd.to_datetime(df["month"])
    return df


def fetch_churn_events(dsn: str, vertical: str = "FURLENCO_RENTAL") -> pd.DataFrame:
    """Monthly count of churned items (completed returns).

    Returns columns: month, churned_items.
    """
    sql = f"""
        SELECT
            DATE_TRUNC('month', r.updated_at)::DATE AS month,
            COUNT(DISTINCT ri.item_id)              AS churned_items
        FROM order_management_systems_evolve.returns r
        JOIN order_management_systems_evolve.return_items ri
          ON ri.return_id = r.id
        JOIN order_management_systems_evolve.items i
          ON i.id = ri.item_id
        WHERE r.state  = 'COMPLETED'
          AND ri.state = 'COMPLETED'
          AND i.vertical = '{vertical}'
        GROUP BY 1
        ORDER BY 1
    """
    logger.info("Fetching churn events for vertical=%s", vertical)
    df = _query(dsn, sql)
    df["month"] = pd.to_datetime(df["month"])
    return df


def fetch_active_subs(dsn: str, vertical: str = "FURLENCO_RENTAL",
                      entity_types: tuple | list = ("ITEM", "ATTACHMENT", "VALUE_ADDED_SERVICE")) -> pd.DataFrame:
    """Monthly unique billing groups with revenue recognised — proxy for active subscriber count.

    Returns columns: month, active_billing_groups.
    """
    sql = f"""
        SELECT
            DATE_TRUNC('month', to_be_recognised_on)::DATE AS month,
            COUNT(DISTINCT invoiceable_group_id)            AS active_billing_groups
        FROM furbooks_evolve.revenue_recognitions
        WHERE vertical                = '{vertical}'
          AND accountable_entity_type IN {_in_clause(entity_types)}
          AND state                   IN ('PROCESSED', 'FUTURE')
          AND deleted_at              IS NULL
          AND is_migrated             = 'false'
        GROUP BY 1
        ORDER BY 1
    """
    logger.info("Fetching active subs for vertical=%s", vertical)
    df = _query(dsn, sql)
    df["month"] = pd.to_datetime(df["month"])
    return df


def fetch_all(dsn: str, vertical: str = "UNLMTD",
              entity_types: dict | None = None) -> dict[str, pd.DataFrame]:
    """Fetch all raw tables needed for forecasting. Returns dict of DataFrames."""
    if entity_types is None:
        entity_types = _UNLMTD_ENTITY_TYPES

    result = {
        "mrr":        fetch_mrr(dsn, vertical, entity_types["revenue"]),
        "future_mrr": fetch_future_mrr(dsn, vertical, entity_types["revenue"]),
        "renewals":   fetch_renewals(dsn, vertical, entity_types["renewals"]),
        "orders":     fetch_new_orders(dsn, vertical),
    }

    if vertical != "UNLMTD":
        result["churn"]       = fetch_churn_events(dsn, vertical)
        result["active_subs"] = fetch_active_subs(dsn, vertical, entity_types["revenue"])

    return result
