# Code Navigation Guide

## Start Here by Goal

### Understand the full data flow
`src/data/extractor.py` → `src/features/engineer.py` → `src/pipelines/forecast_pipeline.py`

### Understand modeling logic
`src/models/prophet_model.py` → `src/models/lgbm_model.py`

### Debug a SQL / data issue
`src/setup.md` + `src/data/extractor.py`

### Change model settings / tune params
`configs/rental_model_config.yaml` (RENTAL) or `configs/model_config.yaml` (UNLMTD)

---

## File Reference

| File | What it does |
|---|---|
| `src/setup.md` | Schema reference, SQL rules, state machines, join paths — read first |
| `configs/rental_model_config.yaml` | All knobs for the RENTAL pipeline (entity types, features, model params) |
| `src/data/extractor.py` | SQL queries that pull data from Redshift |
| `src/features/engineer.py` | Joins raw tables, computes lags, churn, renewal rate, active subs |
| `src/models/prophet_model.py` | Primary model — pure time-series on MRR |
| `src/models/lgbm_model.py` | Challenger model — uses feature columns, walk-forward prediction |
| `src/models/evaluator.py` | MAPE calculation and model comparison |
| `src/pipelines/forecast_pipeline.py` | End-to-end orchestrator — calls everything in sequence |
| `configs/table_config.yaml` | Redshift DSN and output paths |
