"""End-to-end monthly revenue forecasting pipeline.

Supports UNLMTD and FURLENCO_RENTAL verticals via config.

Usage:
    python -m src.pipelines.forecast_pipeline --config configs/model_config.yaml
    python -m src.pipelines.forecast_pipeline --config configs/rental_model_config.yaml

Produces:
    - Forecast parquet at outputs/forecasts/YYYY-MM-DD.parquet  (local)
    - MLflow run with params, metrics, and forecast artifact
"""

import argparse
from datetime import date
from pathlib import Path

import mlflow
import pandas as pd
import yaml

from src.data.extractor import fetch_all
from src.features.engineer import assemble, split
from src.models.evaluator import compare, evaluate
from src.models.lgbm_model import LGBMForecaster, DEFAULT_FEATURES
from src.models.prophet_model import ProphetForecaster
from src.utils.logging import get_logger

logger = get_logger(__name__)


def load_config(path: str) -> dict:
    with open(path) as f:
        return yaml.safe_load(f)


def _horizon_months(current_month: pd.Timestamp, n: int) -> list[pd.Timestamp]:
    return [current_month + pd.DateOffset(months=i) for i in range(n)]


def _rental_lgbm_features(include_churn: bool, include_active_subs: bool) -> list[str]:
    extra = []
    if include_churn:
        extra.append("churn_lag1")
    if include_active_subs:
        extra.append("active_subs_lag1")
    return DEFAULT_FEATURES + extra


def run(model_cfg_path: str = "configs/model_config.yaml",
        table_cfg_path: str = "configs/table_config.yaml") -> pd.DataFrame:
    """Execute full forecast pipeline. Returns forecast DataFrame."""
    cfg   = load_config(model_cfg_path)
    t_cfg = load_config(table_cfg_path)

    dsn          = t_cfg["redshift"]["dsn"]
    vertical     = cfg["vertical"]
    horizon      = cfg["training"]["forecast_horizon_months"]
    launch       = pd.Timestamp(cfg["training"]["launch_date"])
    entity_types = cfg.get("entity_types")  # None → extractor falls back to UNLMTD defaults

    today         = pd.Timestamp(date.today())
    current_month = pd.Timestamp(today.year, today.month, 1)
    train_end     = current_month - pd.DateOffset(months=1)
    val_start     = train_end - pd.DateOffset(months=2)

    logger.info("Pipeline start — vertical=%s, current_month=%s, horizon=%d",
                vertical, current_month.date(), horizon)

    # 1. Extract
    raw = fetch_all(dsn, vertical, entity_types)

    # 2. Feature engineering
    feat_cfg = cfg["features"]
    df = assemble(
        mrr=raw["mrr"],
        renewals=raw["renewals"],
        orders=raw["orders"],
        future_mrr=raw["future_mrr"],
        churn=raw.get("churn"),
        active_subs=raw.get("active_subs"),
        launch_date=launch,
        lag_months=feat_cfg["lag_months"],
        ewm_alpha=feat_cfg["ewm_alpha"],
    )

    if df["month"].max() < launch + pd.DateOffset(months=cfg["training"]["min_train_months"]):
        raise ValueError(
            f"Insufficient training data: need ≥{cfg['training']['min_train_months']} months after {launch.date()}"
        )

    train, val = split(df, train_end=train_end, val_start=val_start, current_month=current_month)

    # 3. Build LightGBM feature list (extended for RENTAL)
    if entity_types is not None:
        lgbm_features = _rental_lgbm_features(
            include_churn=feat_cfg.get("include_churn", False),
            include_active_subs=feat_cfg.get("include_active_subs", False),
        )
    else:
        lgbm_features = None  # use DEFAULT_FEATURES

    # 4. Train models
    prophet = ProphetForecaster(**cfg["prophet"])
    lgbm    = LGBMForecaster(**cfg["lgbm"], features=lgbm_features, launch_date=launch)
    prophet.fit(train)
    lgbm.fit(train)

    # 5. Validate on held-out months
    horizon_val = val["month"].tolist()
    val_results = []
    for model in [prophet, lgbm]:
        preds  = model.predict(horizon_val)
        result = evaluate(model.name, val, preds, target_mape=cfg["evaluation"]["mape_target_company"])
        val_results.append(result)

    leaderboard = compare(val_results)
    logger.info("Validation leaderboard:\n%s", leaderboard.to_string(index=False))

    # 6. Re-train primary (Prophet) on all complete data, then forecast
    primary = ProphetForecaster(**cfg["prophet"])
    primary.fit(df[df["month"] < current_month])

    forecast_months = _horizon_months(current_month, horizon)
    forecast = primary.predict(forecast_months)
    forecast["model_name"]        = primary.name
    forecast["vertical"]          = vertical
    forecast["forecast_run_date"] = today.date()
    forecast["val_mape"]          = leaderboard.loc[
        leaderboard["model"] == primary.name, "mape"
    ].values[0]

    future_df = raw["future_mrr"].rename(columns={"future_mrr_booked": "future_booked_mrr"})
    forecast = forecast.merge(future_df, on="month", how="left")

    # 7. MLflow logging
    mlflow.set_experiment(cfg["mlflow"]["experiment_name"])
    with mlflow.start_run(run_name=f"{vertical}_{today.strftime('%Y%m%d')}"):
        mlflow.log_params({
            "vertical":                vertical,
            "primary_model":           primary.name,
            "train_months":            len(train),
            "forecast_horizon":        horizon,
            "changepoint_prior_scale": cfg["prophet"]["changepoint_prior_scale"],
        })
        for row in val_results:
            mlflow.log_metric(f"{row['model']}_val_mape", row["mape"])
        mlflow.log_dict(leaderboard.to_dict("records"), "leaderboard.json")
        mlflow.log_text(forecast.to_csv(index=False), "forecast.csv")
        logger.info("MLflow run logged")

    # 8. Save locally
    out_dir = Path(t_cfg["output"]["local_path"])
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / f"{today.strftime('%Y-%m-%d')}.parquet"
    forecast.to_parquet(out_path, index=False)
    logger.info("Forecast saved to %s", out_path)

    return forecast


def main() -> None:
    parser = argparse.ArgumentParser(description="Revenue forecast pipeline")
    parser.add_argument("--config",       default="configs/model_config.yaml")
    parser.add_argument("--table-config", default="configs/table_config.yaml")
    args = parser.parse_args()
    forecast = run(args.config, args.table_config)
    print(forecast[["month", "predicted_mrr", "lower_bound", "upper_bound", "future_booked_mrr"]].to_string(index=False))


if __name__ == "__main__":
    main()
