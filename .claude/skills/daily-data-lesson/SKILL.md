# Daily Data Lesson

Activate when:
- Cloud routine fires at 8:30 AM IST on a weekday (Mon–Fri)
- User says "send today's lesson", "give me today's data lesson", or `/daily-data-lesson`

---

## Purpose

Generate and send a personalized data engineering lesson to Slack every weekday morning. One lesson per day, covering a different topic each 4-week block. Full lesson format: concept explanation + working code example + hands-on exercise + resources to go deeper.

Audience: a senior data person at Furlenco who works daily with Databricks, Redshift, Kafka, and Python. Use precise technical language — no hand-holding, no unexplained jargon.

---

## Step 1 — Curriculum

The full 13-block curriculum is below (4 weeks × 5 days per block):

---

# Daily Data Lesson — Curriculum (13 blocks × 4 weeks)

> **Anchor-date based** (NOT calendar-month based):
> Lesson 1 = 2026-10-13. Count elapsed weekdays from that date to determine the current lesson.
> Each block = 4 weeks × 5 days (Mon–Fri) = 20 lessons.
> 13 blocks = 260 lessons (~1 year); after block 12 the cycle repeats from block 0.
> Some topics span several blocks: ML = blocks 3–5, PySpark = blocks 6–7.
>
> Depth standard: every lesson must cover the WHY, edge cases, and practical scenarios —
> not surface-level definitions. Assume strong data engineering background.
> For NumPy/ML/deep learning blocks, build intuition from first principles but skip beginner hand-holding.
>
> **Block sequence (0-indexed from anchor date):**
> 0=NumPy · 1=pandas · 2=Statistics · 3=ML I: Applied ML · 4=ML II: Forecasting & MLOps
> 5=ML III: Deep Learning · 6=PySpark I: Internals · 7=PySpark II: Applied · 8=Databricks & Delta Lake
> 9=Advanced SQL · 10=Data Modeling · 11=Data Quality & Observability · 12=Cloud Data Architecture
> → then repeats from 0

---

## Block 0: NumPy — Array Computing Foundations

### Week 1: ndarray Internals
- Day 1: ndarray memory model — data buffer, shape, strides, dtype, flags; how one buffer backs many views; inspecting `__array_interface__`
- Day 2: Views vs copies — basic slicing vs fancy indexing vs boolean masks, `np.shares_memory`, when a write silently mutates the source array
- Day 3: dtypes in depth — int/float widths, float32 vs float64 precision, structured dtypes, datetime64 units and their arithmetic
- Day 4: C vs Fortran order — contiguity, why the axis you iterate over changes speed by 10×, when `reshape` copies, `ascontiguousarray` before heavy work
- Day 5: Edge case: Integer overflow and silent type promotion — int32 sums wrapping without error, NEP 50 promotion rules in NumPy 2.x, uint underflow on subtraction

### Week 2: Broadcasting & Vectorization
- Day 1: Broadcasting rules — trailing-dimension alignment, size-1 stretching, `np.newaxis`; reading and fixing shape-mismatch errors
- Day 2: ufuncs — elementwise kernels, `out=` and `where=` to avoid temporaries, `reduce`/`accumulate`/`outer`/`at`
- Day 3: Vectorizing real loops — replacing Python loops with `cumsum`, `diff`, `searchsorted`, `np.where`/`np.select`; measuring the win with timeit
- Day 4: einsum and tensordot — expressing contractions, `einsum_path` optimization, readability vs speed tradeoffs
- Day 5: Edge case: Broadcasting that silently works but is wrong — (n,) vs (n,1) producing an n×n matrix; memory blowups from accidental outer products

### Week 3: Numerical Computing
- Day 1: Floating-point realities — IEEE 754, catastrophic cancellation, `np.isclose` tolerances, why summing money in float drifts and when to store integer paise
- Day 2: Numerically stable algorithms — log-sum-exp, Welford's online variance, stable softmax; why the naive variance formula can go negative
- Day 3: Linear algebra essentials — `solve` vs `inv`, `lstsq`, condition numbers, SVD/eigendecomposition and what they mean for regression
- Day 4: Random generation — `Generator` API vs legacy `np.random`, `SeedSequence`, reproducible independent streams for parallel jobs
- Day 5: Edge case: NaN propagation — `nanmean` family, NaN in comparisons and sorting, NaN != NaN breaking equality checks and dedup

### Week 4: Performance & Interop
- Day 1: Memory-efficient arrays — `memmap` for larger-than-RAM data, choosing the smallest safe dtype, in-place operations
- Day 2: Beyond vectorization — Numba JIT for loops that can't be vectorized, `parallel=True`, when Numba beats NumPy and when it doesn't
- Day 3: Zero-copy interop — buffer protocol, NumPy ↔ pandas ↔ Arrow ↔ PyTorch; which conversions copy and why it matters inside Spark pandas UDFs
- Day 4: NumPy 2.x migration — removed aliases (`np.float_`), `copy=False` semantics change, new StringDType; auditing a codebase before upgrading
- Day 5: Edge case: Object arrays — how mixed types fall back to object dtype and destroy vectorization; detection and repair

---

## Block 1: pandas — Data Manipulation in Depth

### Week 1: pandas Internals & Scale
- Day 1: Copy-on-write semantics in pandas 2.x — SettingWithCopyWarning explained, how CoW changes mutation behavior, upgrading safely
- Day 2: Memory layout — contiguous vs non-contiguous arrays, why column operations are fast and row operations slow, memory_profiler in practice
- Day 3: pandas extension types — Arrow-backed StringDtype, nullable integers, their performance implications vs object dtype
- Day 4: Chunked processing — iterating large files with chunksize, generator-based pipelines, tracking progress without loading everything
- Day 5: Edge case: Implicit dtype casting in merge — how pandas silently upcasts int64 to float64 and corrupts join keys

### Week 2: Indexing, GroupBy & Reshaping
- Day 1: Index alignment — automatic alignment on arithmetic, why misaligned indexes silently create NaNs, `reset_index` discipline
- Day 2: loc/iloc and MultiIndex — label vs position semantics, slicing a MultiIndex (lexsort requirement), `xs` and `pd.IndexSlice`
- Day 3: GroupBy internals — split-apply-combine, `agg` vs `transform` vs `apply` vs `filter`; why `apply` is slow and when named aggregation wins
- Day 4: Reshaping — `pivot` vs `pivot_table` (duplicate keys), `melt`, `stack`/`unstack`, `crosstab`; building a cohort-retention matrix
- Day 5: Edge case: groupby silently dropping rows — NaN keys removed by default (`dropna=False`), unobserved categoricals (`observed=`), missing rows in reports

### Week 3: Time Series in pandas
- Day 1: DatetimeIndex and Period — timestamps vs periods, month-end vs month-start frequencies (`ME`/`MS`), business-day calendars
- Day 2: Time zones — tz-naive vs tz-aware, `tz_localize` vs `tz_convert`, UTC→IST conversion, comparing mixed-tz columns
- Day 3: resample and rolling — resample `closed`/`label` semantics, rolling vs expanding vs `ewm`, time-based windows ('30D') vs row-count windows
- Day 4: merge_asof — as-of joins for point-in-time lookups (price at order time), `direction` and `tolerance`, sorting requirements
- Day 5: Edge case: Month arithmetic — `DateOffset` vs `Timedelta`, Jan 31 + 1 month, tenure calculations off by one at month ends

### Week 4: Scaling pandas
- Day 1: Vectorization over apply — replacing row-wise `apply` with vectorized ops, `np.select`, `map`; profiling the difference
- Day 2: Arrow-backed pandas — `dtype_backend='pyarrow'`, faster strings, `read_parquet` with column and row-group filters
- Day 3: Polars vs pandas — lazy execution, query optimization, the expression API; when to switch and how to interoperate
- Day 4: pandas API on Spark — `pyspark.pandas` semantics, default-index cost, operations that trigger shuffles or collects, `toPandas` pitfalls
- Day 5: Edge case: Testing pandas transforms — `assert_frame_equal` options (`check_dtype`, `check_like`), float tolerance, index-order traps

---

## Block 2: Statistics for Data Engineers

### Week 1: Probability & Distributions in Practice
- Day 1: Choosing the right distribution — Poisson for events over time, Exponential for wait times, log-normal for revenue; why applying Normal to skewed data misleads
- Day 2: Heavy-tailed distributions — log-normal and Pareto in LTV/revenue data, what mean hides, when to use median and percentiles instead
- Day 3: Bayesian updating — prior → likelihood → posterior, practical example: updating churn probability as each renewal event arrives
- Day 4: CLT vs LLN — what each guarantees, sample size requirements in practice, why CLT breaks for heavy-tailed metrics
- Day 5: Edge case: Simpson's paradox in subscription analytics — when aggregate churn trends contradict segment-level trends, how to detect and resolve

### Week 2: Hypothesis Testing — Edge Cases
- Day 1: t-test assumptions violated in practice — non-normality, unequal variance, small samples; real impact and when it matters vs when it doesn't
- Day 2: Non-parametric alternatives — Mann-Whitney U, Wilcoxon signed-rank, Kruskal-Wallis; when to prefer them over parametric tests
- Day 3: Multiple comparisons deep dive — FWER vs FDR, Bonferroni correction vs Benjamini-Hochberg; which to apply for dashboards vs experiments
- Day 4: One-tailed vs two-tailed — when one-tailed is legitimate vs when it's p-hacking, the danger of choosing after seeing the data
- Day 5: Edge case: P-hacking and HARKing — how data teams unknowingly commit them; pre-registration as a safeguard

### Week 3: A/B Testing — Production Problems
- Day 1: Sample Ratio Mismatch (SRM) — root causes (logging bugs, bot traffic, assignment leakage), detection query, how to salvage a broken experiment
- Day 2: CUPED — derivation of the variance reduction formula, implementation in pandas, what covariate to choose and why
- Day 3: Network effects and interference — spillover between treatment/control groups, when to use cluster-based randomization
- Day 4: Novelty effect and long-run validity — how to detect novelty effect, survivor bias in long-running tests, when to stop
- Day 5: Edge case: Experiment collision — when two concurrent tests interfere with each other's assignment or outcome metrics

### Week 4: Time Series & Anomaly Statistics
- Day 1: Stationarity — ADF test, KPSS test, what to do when your revenue time series is non-stationary (differencing, log transform)
- Day 2: Autocorrelation — ACF/PACF plots, serial correlation in daily subscription metrics, AR/MA model selection
- Day 3: STL decomposition — isolating trend, seasonality, residual for Furlenco weekly patterns; using residuals for anomaly detection
- Day 4: Statistical process control — Shewhart control charts, CUSUM, EWMA for pipeline row count monitoring
- Day 5: Edge case: Changepoint detection — identifying regime shifts in subscription metrics post pricing change; PELT and BOCPD algorithms

---

## Block 3: ML I — Applied Machine Learning

### Week 1: Problem Framing & Feature Engineering
- Day 1: Framing ML problems — target definition, prediction point and label window, classification vs regression vs ranking for a churn use case
- Day 2: Data leakage taxonomy — target leakage, train-test contamination, temporal leakage; spotting leaks via suspiciously strong features
- Day 3: Encoding categoricals — one-hot vs ordinal vs target encoding, high-cardinality handling, out-of-fold target encoding
- Day 4: sklearn Pipelines and ColumnTransformer — fitting transforms on train only, custom transformers, keeping preprocessing leak-free
- Day 5: Edge case: Features unavailable at prediction time — features computed from data that only exists after the prediction point

### Week 2: Core Models
- Day 1: Linear and logistic regression — assumptions that matter vs don't, L1/L2/ElasticNet regularization, coefficient interpretation pitfalls
- Day 2: Decision trees — split criteria, depth and overfitting, why trees don't need scaling, missing-value handling
- Day 3: Random forests — bagging, feature subsampling, out-of-bag error, when a random forest beats boosting
- Day 4: Gradient boosting — XGBoost/LightGBM/CatBoost internals, learning rate vs n_estimators, early stopping, the hyperparameters that matter
- Day 5: Edge case: Extrapolation — why tree models can't predict outside the training range and linear models extrapolate dangerously

### Week 3: Model Evaluation
- Day 1: Cross-validation strategies — KFold vs StratifiedKFold vs GroupKFold vs TimeSeriesSplit; matching the CV scheme to production
- Day 2: Classification metrics — precision/recall/F1, ROC-AUC vs PR-AUC for imbalanced churn, tying metrics to business cost
- Day 3: Probability calibration — reliability diagrams, Platt scaling vs isotonic regression, why boosted models are miscalibrated
- Day 4: Threshold selection — expected-value framework, cost-sensitive decisions, capacity-constrained (top-k) targeting
- Day 5: Edge case: Class imbalance traps — SMOTE leakage when oversampling before the split, the accuracy paradox, class weights vs resampling

### Week 4: Interpretability & Unsupervised Learning
- Day 1: Feature importance pitfalls — impurity importance bias toward high-cardinality features, permutation importance, correlated features
- Day 2: SHAP — TreeSHAP mechanics, global vs local explanations, interaction values, explaining a single churn prediction
- Day 3: Clustering — k-means assumptions and scaling sensitivity, choosing k (silhouette, elbow), HDBSCAN for customer segmentation
- Day 4: Dimensionality reduction — PCA (explained variance, loadings), UMAP/t-SNE for visualization only and why their distances lie
- Day 5: Edge case: Spurious explanations — SHAP on correlated features, reading model explanations as causal effects

---

## Block 4: ML II — Forecasting, Applied Problems & MLOps

### Week 1: Time-Series Forecasting
- Day 1: Forecasting baselines — naive, seasonal naive, moving average; why every model must beat them; MASE and sMAPE
- Day 2: Classical models — ETS and ARIMA/SARIMA, exogenous regressors, when statsforecast-style models beat ML
- Day 3: ML for forecasting — lag/rolling features, global models across many series (LightGBM), recursive vs direct multi-step
- Day 4: Backtesting — rolling-origin evaluation, horizon-specific error, prediction intervals and checking their coverage
- Day 5: Edge case: Forecasting through structural breaks — pricing changes, demand shocks, intermittent demand (Croston)

### Week 2: Churn, Survival & Causal Modeling
- Day 1: Churn modeling end-to-end — snapshot-based training sets, label windows, censoring, point-in-time feature generation
- Day 2: Survival analysis — Kaplan-Meier, Cox proportional hazards, hazard vs survival curves for subscription tenure
- Day 3: Customer lifetime value — BG/NBD and Gamma-Gamma vs ML regression; contractual vs non-contractual settings
- Day 4: Uplift modeling — S/T/X-learners; targeting customers who respond to a retention offer rather than those most likely to churn
- Day 5: Edge case: Feedback loops — models that change the outcome they predict (retention offers lower churn → retraining on biased labels)

### Week 3: MLflow — Production Depth
- Day 1: MLflow tracking server architecture — local vs remote tracking, artifact store separation, backend store options and their failure modes
- Day 2: Model signatures and input examples — why they matter for serving, how to debug signature mismatches at inference time
- Day 3: Custom model flavors — wrapping a non-standard model (e.g., a SQL-based scorer or ensemble) as an MLflow artifact
- Day 4: MLflow Projects — reproducible training runs, Conda vs Docker environments, entry points for parameter sweeps
- Day 5: Edge case: Model registry race conditions — concurrent model version transitions, stage conflicts, and locking behavior

### Week 4: Deployment & Monitoring on Databricks
- Day 1: Feature stores — Databricks Feature Engineering in Unity Catalog, point-in-time lookups, offline/online consistency, training-serving skew
- Day 2: Model serving patterns — batch vs real-time vs streaming inference; Model Serving endpoints, latency vs cost
- Day 3: Model registry in Unity Catalog — aliases (champion/challenger), lineage, promotion workflows, shadow deployments
- Day 4: Monitoring and drift — data vs concept vs prediction drift, PSI/KS metrics, Lakehouse Monitoring, retraining triggers
- Day 5: Edge case: Silent model decay — metrics look fine because labels arrive late; proxy metrics and delayed-label evaluation

---

## Block 5: ML III — Deep Learning

### Week 1: Neural Network Foundations
- Day 1: From logistic regression to MLPs — layers, activations (ReLU/GELU), universal approximation intuition, why depth helps
- Day 2: Backpropagation — computational graphs, the chain rule in practice, vanishing/exploding gradients and their causes
- Day 3: Optimization — SGD vs momentum vs Adam/AdamW, learning-rate schedules and warmup, batch-size effects
- Day 4: Regularization — dropout, weight decay, batch norm vs layer norm, early stopping, data augmentation
- Day 5: Edge case: Training that silently fails — flat loss, NaN loss, dead ReLUs; the debugging checklist (overfit one batch first)

### Week 2: PyTorch in Practice
- Day 1: Tensors and autograd — tensor ops, `requires_grad`, the dynamic graph, `.detach()` and `no_grad`; NumPy interop
- Day 2: The training loop — `nn.Module`, loss, `optimizer.step`/`zero_grad`, train vs eval mode, checkpointing
- Day 3: Data pipelines — `Dataset`/`DataLoader`, batching, `num_workers`, `collate_fn`, feeding from Parquet/Delta
- Day 4: GPU training — device placement, mixed precision (AMP), GPU memory management, profiling utilization
- Day 5: Edge case: Reproducibility — seeds, nondeterministic CUDA kernels, DataLoader worker seeding; why identical code gives different results

### Week 3: Architectures
- Day 1: Embeddings — learned representations of categories, entity embeddings, similarity search
- Day 2: CNNs — convolutions, pooling, receptive fields; 1D CNNs on time series
- Day 3: Sequence models — RNN/LSTM/GRU, why they struggle with long sequences; modeling customer event histories
- Day 4: Attention and transformers — self-attention, positional encoding, encoder vs decoder; why transformers replaced RNNs
- Day 5: Edge case: Data hunger — when deep learning loses to simple models on small datasets; sample efficiency and transfer learning

### Week 4: Deep Learning for Data Teams
- Day 1: Tabular deep learning vs GBMs — TabNet, FT-Transformer; why gradient boosting still wins most tabular benchmarks
- Day 2: Transfer learning and fine-tuning — pretrained models, freezing layers, LoRA intuition, fine-tuning a small text classifier
- Day 3: Text embeddings in practice — sentence-transformers, embedding support tickets/reviews, vector search on Databricks
- Day 4: Distributed training on Databricks — TorchDistributor, DDP basics, MLflow autologging for PyTorch, GPU cluster cost
- Day 5: Edge case: Embedding drift — re-embedding after a model change, version-mismatched vectors breaking similarity search

---

## Block 6: PySpark I — Internals

### Week 1: Catalyst Optimizer & Execution
- Day 1: Catalyst optimizer stages — analysis, logical optimization, physical planning, code generation (Tungsten); how to read the full plan output
- Day 2: Whole-stage code generation — why it eliminates virtual function calls, how to verify it's active, and why some operations break out of it
- Day 3: Join strategy selection — BroadcastHashJoin vs SortMergeJoin vs ShuffledHashJoin: decision criteria, when AQE overrides the static plan
- Day 4: Adaptive Query Execution (AQE) — runtime plan changes, skew join coalescing, dynamic partition coalescing mechanics
- Day 5: Edge case: AQE disabling itself — conditions that force a static plan (streaming, non-deterministic functions) and how to diagnose

### Week 2: Shuffle & Memory Deep
- Day 1: Shuffle internals — map output buffers, sort-based shuffle vs hash shuffle, disk spill threshold and what triggers it
- Day 2: Unified memory model — execution memory vs storage memory pool, fraction configs, what happens when both compete
- Day 3: OOM debugging — reading GC logs, heap dumps, identifying which stage is memory-bound, executor vs driver OOM
- Day 4: Spill to disk — spill cost model, how to restructure wide transformations to avoid it, distinguishing spill from healthy disk I/O
- Day 5: Edge case: Broadcast join with stale statistics — when Spark broadcasts a large table because CBO statistics are outdated

### Week 3: Partitioning & Data Skew
- Day 1: Partition pruning vs predicate pushdown — why they're different, when partition pruning doesn't fire, and how to verify file skipping happened
- Day 2: Skew handling — salting technique, AQE skew join threshold config, repartitionByRange for pre-sorted loads
- Day 3: Small files problem — causes, detection via commit log, compaction strategies that don't block concurrent reads
- Day 4: Coalesce vs repartition vs repartitionByRange — shuffle cost, sort guarantees, when each is the right choice
- Day 5: Edge case: Partition explosion on dynamic partition overwrite — how a high-cardinality group-by causes OOM on write

### Week 4: Production PySpark Patterns
- Day 1: Idempotent write patterns — MERGE, INSERT OVERWRITE, replaceWhere: failure recovery semantics and which is safe to retry
- Day 2: Schema enforcement at write time — catching schema drift before it corrupts downstream; mergeSchema vs enforceSchema behavior
- Day 3: Testing PySpark — pytest with SparkSession fixture, DataFrame equality assertions, testing with small synthetic schemas
- Day 4: Spark UI forensics — using SQL tab, stage DAG, and task timeline together to pinpoint the actual bottleneck in a slow job
- Day 5: Edge case: Non-deterministic UDFs in streaming — why order-sensitive UDFs break exactly-once guarantees and alternatives

---

## Block 7: PySpark II — Applied PySpark

### Week 1: Advanced DataFrame API
- Day 1: Window functions in PySpark — `rowsBetween` vs `rangeBetween`, default frames that silently change results, why an unpartitioned window collapses to one task
- Day 2: Complex types — structs, arrays, maps; `explode` vs `posexplode` vs `inline`, `explode_outer` null semantics, fan-out risk
- Day 3: Higher-order functions — `transform`, `filter`, `aggregate`, `exists` on arrays without exploding; when they beat explode + groupBy
- Day 4: Caching and persistence — `cache` vs `persist` storage levels, when caching hurts, `checkpoint`/`localCheckpoint` to truncate lineage in iterative jobs
- Day 5: Edge case: Column ambiguity after self-joins — "ambiguous reference" errors and silent wrong-column bugs; aliasing discipline

### Week 2: UDFs, pandas UDFs & Arrow
- Day 1: Python UDF cost — JVM ↔ Python worker serialization, why UDFs block Catalyst/Photon optimizations, built-in alternatives
- Day 2: pandas UDFs — Series→Series and Iterator-of-Series forms, Arrow batching (`maxRecordsPerBatch`), one-time init per iterator (model loading)
- Day 3: applyInPandas and mapInPandas — grouped-map semantics, per-group memory limits, fitting one model per customer segment
- Day 4: Arrow optimization — `spark.sql.execution.arrow.pyspark.enabled` for `toPandas`/`createDataFrame`, type-mapping gaps, silent fallback
- Day 5: Edge case: One giant group in applyInPandas — a skewed key OOMs a single Python worker; detection and splitting strategies

### Week 3: Structured Streaming in PySpark
- Day 1: Event time vs processing time — watermarks, late-data handling, how the watermark delay bounds state size
- Day 2: Stateful aggregations — windowed aggregations, RocksDB state store sizing, state TTL and cleanup
- Day 3: Stream-stream joins — watermark requirements on both sides, time-range join conditions, outer-join emission delays
- Day 4: foreachBatch — multi-sink writes, idempotency via `batchId`/`txnVersion`, exactly-once vs at-least-once sinks
- Day 5: Edge case: Multiple watermarks — the global watermark takes the minimum by default; how one slow stream stalls all output (`multipleWatermarkPolicy`)

### Week 4: Machine Learning on Spark
- Day 1: pyspark.ml Pipeline anatomy — Transformer vs Estimator, fit/transform lifecycle, persisting pipelines, the VectorAssembler bottleneck
- Day 2: Distributed feature engineering — time-windowed customer features with window functions, point-in-time correctness to avoid label leakage
- Day 3: Distributed hyperparameter tuning — Hyperopt/Optuna with Spark trials vs CrossValidator; parallelism vs adaptive-search tradeoff
- Day 4: Batch inference at scale — scoring with pandas UDFs and `mlflow.pyfunc.spark_udf`, model broadcast, partition sizing
- Day 5: Edge case: Leakage from fitting on the full DataFrame — scalers/imputers/target encoders fit before the split; how distributed pipelines hide it

---

## Block 8: Databricks & Delta Lake

### Week 1: Delta Lake Internals
- Day 1: Transaction log deep dive — checkpoint files, JSON vs Parquet log format, how readers reconstruct table state; what happens if a checkpoint is corrupt
- Day 2: Optimistic concurrency control — how Delta detects write-write conflicts, which concurrent operations can actually conflict vs safely coexist
- Day 3: Deletion vectors (Delta 3.x) — how deletes are tombstoned without rewriting files, when physical removal happens, performance impact on reads
- Day 4: Liquid clustering — how it replaces ZORDER, the clustering key selection rules, and why it outperforms static partitioning on high-cardinality columns
- Day 5: Edge case: When OPTIMIZE+ZORDER makes queries slower — file size vs filter selectivity tradeoff, how to verify if ZORDER actually helps

### Week 2: Unity Catalog & Governance
- Day 1: Three-level namespace deep dive — external locations, storage credentials, cross-workspace sharing, and what isolation boundaries actually enforce
- Day 2: Row-level security with row filters — dynamic view functions, performance implications, avoiding full-scan pitfalls on filtered predicates
- Day 3: Column masking — implementation, bypass patterns for admins, audit logging for masked access
- Day 4: Delta Sharing protocol — cross-org data sharing, provider/recipient model, data freshness guarantees, and revocation
- Day 5: Edge case: Unity Catalog permission inheritance gaps — when GRANT on schema silently doesn't propagate to existing tables vs new tables

### Week 3: Databricks SQL & Performance Internals
- Day 1: Photon engine internals — which operations it vectorizes, why some UDFs still run on JVM, how to confirm Photon is active in the query plan
- Day 2: Result caching vs disk caching vs query acceleration — what each caches, invalidation triggers, and when each is unreliable
- Day 3: Predictive I/O deep dive — how column statistics enable file skipping, why it silently fails on low-cardinality or string columns
- Day 4: Auto Optimize and Auto Compaction — file size triggers, interaction with concurrent streaming jobs, disabling selectively
- Day 5: Edge case: Schema evolution on a streaming table — adding a column while a batch job reads it; reader schema vs writer schema conflict

### Week 4: Streaming on Databricks
- Day 1: Structured Streaming trigger modes — Once vs AvailableNow vs ProcessingTime: operational differences, restart semantics, cost model
- Day 2: Checkpoint anatomy — what's stored in checkpoints, how to safely delete and restart a stream, state store migration between versions
- Day 3: Streaming MERGE — merge-on-read pattern on high-throughput streams, write amplification, when to switch to append-only
- Day 4: DLT expectations deep dive — quarantine patterns, error thresholds, monitoring rejected records without dropping them
- Day 5: Edge case: Zombie streaming queries — how orphaned streams hold locks on Delta tables, detection and safe termination

---

## Block 9: Advanced SQL

### Week 1: Window Functions — Deep
- Day 1: Frame semantics — ROWS vs RANGE vs the default frame, why LAST_VALUE returns the current row, explicit-frame discipline
- Day 2: Ranking — ROW_NUMBER vs RANK vs DENSE_RANK, deterministic tie-breakers, QUALIFY (Databricks) vs subquery (Redshift)
- Day 3: Gaps and islands — detecting continuous subscription streaks with the row-number-difference technique
- Day 4: Sessionization — LAG-based session breaks on an inactivity threshold, running sums to assign session IDs
- Day 5: Edge case: Non-deterministic ordering — ties in window ORDER BY giving different results between runs and engines

### Week 2: Query Plans & Optimization
- Day 1: Reading EXPLAIN — Redshift plan nodes (DS_DIST_*, DS_BCAST_INNER) vs Databricks physical plans; what cost estimates hide
- Day 2: Join algorithms — hash vs merge vs nested loop; why a non-equi join becomes a nested loop and how to rewrite it
- Day 3: Predicate pushdown and pruning — sargable predicates, functions on columns blocking pruning, zone maps and data skipping
- Day 4: Aggregation strategy — pre-aggregating before joins, the cost of COUNT(DISTINCT), APPROXIMATE / approx_count_distinct (HyperLogLog)
- Day 5: Edge case: Join fan-out — detecting row multiplication with cardinality checks before aggregating

### Week 3: Redshift Internals
- Day 1: Distribution styles — KEY vs EVEN vs ALL vs AUTO, co-located joins, choosing dist keys from real query patterns
- Day 2: Sort keys — compound vs interleaved, zone maps, why sort-key column order matters, VACUUM SORT
- Day 3: WLM and concurrency — queues, query priorities, concurrency scaling, short query acceleration; reading STL/SVL system tables
- Day 4: Table maintenance — VACUUM, ANALYZE, stats_off, deleted-row bloat; automating checks with system views
- Day 5: Edge case: Disk-based queries — hash joins and aggregates spilling to disk (`svl_query_summary.is_diskbased`), memory slot tuning

### Week 4: Advanced Patterns
- Day 1: Recursive CTEs — hierarchies and graph traversal (plan → order → item), recursion limits on Redshift vs Databricks
- Day 2: Semi-structured data — Redshift SUPER and PartiQL, Databricks VARIANT and JSON functions; performance tradeoffs
- Day 3: Idempotent upserts — MERGE semantics, duplicate source rows breaking MERGE, staging + delete-insert on Redshift
- Day 4: Pivoting — PIVOT/UNPIVOT vs CASE WHEN conditional aggregation, generating dynamic pivots
- Day 5: Edge case: NULL semantics — NOT IN with a NULL returning zero rows, NULLs in joins and aggregates, IS DISTINCT FROM

---

## Block 10: Data Modeling

### Week 1: Dimensional Modeling — Edge Cases
- Day 1: Factless fact tables — coverage facts, bridge facts; modeling subscription entitlements and eligibility correctly
- Day 2: Multi-valued dimensions — customers with multiple cities, products with multiple categories; bridge table vs repeated rows tradeoffs
- Day 3: Accumulating snapshot facts — modeling multi-step processes like order fulfillment; how to handle steps that occur out of order
- Day 4: Grain violations — what happens when you join facts at different grains; detection queries and how to fix fan-out silently introduced by joins
- Day 5: Edge case: Late-arriving dimensions — when a dimension row arrives after the fact row that references it; surrogate key strategies

### Week 2: SCDs at Production Scale
- Day 1: SCD Type 2 at scale — MERGE INTO performance on 100M+ row dimension tables, mini-dimension split for high-change attributes
- Day 2: Bitemporal modeling — business time vs system time; when you need both and how to implement valid_from/valid_to + load_date
- Day 3: Point-in-time correct joins — how to correctly join SCD Type 2 to a fact table without row explosion or incorrect version selection
- Day 4: SCD Type 4 — history table split pattern for high-velocity attributes (e.g., subscription status changing multiple times per day)
- Day 5: Edge case: Retroactive corrections in SCD Type 2 — how to handle a source system correcting historical data after your dimension has versioned it

### Week 3: Data Vault — Production Reality
- Day 1: Raw vault vs business vault discipline — what transformations belong where, why transforming in raw vault breaks auditability
- Day 2: Link table design — composite business keys, link-on-link (relationship of relationships), and same-as links for entity resolution
- Day 3: Multi-active satellites — modeling simultaneous attribute versions (e.g., multiple active prices); load_date vs effective_date distinction
- Day 4: Driving key pattern — resolving the "which hub drives the link" ambiguity in complex cross-domain relationships
- Day 5: Edge case: Sequence-dependent satellites — when attribute history has ordering semantics beyond timestamps (e.g., state machines)

### Week 4: Modern Modeling Challenges
- Day 1: Modeling event streams as dimensions — converting Kafka event log into SCDs; event sourcing meets dimensional modeling
- Day 2: Subscription entity modeling — plan → order → item hierarchy as dimensional vs activity schema; tradeoffs for Furlenco's domain
- Day 3: Handling deletes in immutable stores — soft-delete patterns, tombstone records in Delta Lake, referential integrity enforcement
- Day 4: Surrogate key generation at scale — hash keys vs sequence keys vs UUIDs; collision risk, join performance, and distributed generation
- Day 5: Edge case: Schema drift mid-load — source system adds/removes columns; how to detect, quarantine, and alert without stopping the pipeline

---

## Block 11: Data Quality & Observability

### Week 1: Defining & Measuring Quality
- Day 1: Quality dimensions operationalized — SQL checks for completeness, freshness, consistency, validity, uniqueness with real examples
- Day 2: Expectation suites in Great Expectations — profiler-generated vs hand-curated suites; when profiler expectations are dangerous
- Day 3: Threshold design — static vs dynamic thresholds, rolling window baselines, how to avoid alert fatigue without missing real issues
- Day 4: Quality-as-code — version-controlling checks, running in CI, blocking pipeline deployment on quality gate failure
- Day 5: Edge case: Checks that pass but data is wrong — row count is stable while values silently drift; distribution-based checks

### Week 2: Lineage & Metadata — Deep
- Day 1: Column-level lineage — how dbt generates it, how Databricks Unity Catalog captures it, gaps at transformation boundaries
- Day 2: OpenLineage facets — RunFacet, DatasetFacet, custom facets for business context; integrating with Airflow and Spark
- Day 3: DataHub ingestion — push vs pull, writing a custom source connector, handling metadata freshness and staleness
- Day 4: Metadata TTL — why stale lineage is worse than no lineage, automated staleness detection, metadata lifecycle management
- Day 5: Edge case: Lineage breaks at non-SQL transformations — when Python UDFs or pandas transforms obscure column-level mapping

### Week 3: Anomaly Detection — Practical
- Day 1: Row count monitoring — Z-score over rolling window vs percentage change; handling legitimate volume spikes vs actual gaps
- Day 2: Value distribution monitoring — Jensen-Shannon divergence, KS test for distribution shift; what sample size is needed to be reliable
- Day 3: Null rate and cardinality monitoring — tracking drift over time, distinguishing sparse data from pipeline bugs
- Day 4: Cross-table consistency — referential integrity checks, orphan record detection, cross-system reconciliation (SMS vs Furbooks)
- Day 5: Edge case: Cascade failures — how one upstream table's silent issue corrupts 10 downstream tables before anyone notices

### Week 4: Incident Response
- Day 1: Data quality runbook — triage steps, escalation matrix, communication templates for data incidents
- Day 2: Safe backfill — idempotent write patterns, audit tables, how to replay data without duplication or downstream re-triggering
- Day 3: Root cause analysis — distinguishing source system bug vs pipeline bug vs consumer misuse; decision tree for common patterns
- Day 4: Blameless postmortem — structured format for data incidents, timeline reconstruction, preventing recurrence without blame
- Day 5: Edge case: Silent regressions — quality issues that take weeks to surface because no check covers the affected business logic

---

## Block 12: Cloud Data Architecture

### Week 1: Open Table Formats — Internals
- Day 1: Delta vs Iceberg vs Hudi — manifest structure, transaction log design, concurrency model; where each makes a different tradeoff
- Day 2: Metadata scalability — why large Iceberg tables have slow planning, Delta checkpoint strategy vs Iceberg manifest lists
- Day 3: Compaction compared — Delta OPTIMIZE vs Iceberg rewrite_data_files vs Hudi clustering: when each runs, cost model, blocking behavior
- Day 4: Cross-engine interoperability — reading Delta from Spark, Trino, Athena: what works, what breaks, and why format choice matters
- Day 5: Edge case: Uncommitted files during writes — how a partial write appears to readers in Delta vs Iceberg's atomic swap model

### Week 2: Data Mesh — Practical
- Day 1: Domain boundary design — how to draw ownership lines without creating silos; dependency mapping before carving domains
- Day 2: Data product interfaces — SLA definition, schema contracts, access patterns as a formal contract between producer and consumer
- Day 3: Federated governance — policy-as-code with OPA, Unity Catalog attribute-based access control for cross-domain enforcement
- Day 4: Self-serve platform requirements — what the platform team must provide for domains to own their data without needing ops
- Day 5: Edge case: Distributed monolith anti-pattern — when data mesh creates tight coupling through shared datasets and hidden dependencies

### Week 3: Cost Architecture
- Day 1: Total cost of ownership — compute + storage + egress + people cost model for Databricks vs Redshift vs Snowflake at scale
- Day 2: Databricks cost levers — Photon vs non-Photon, spot vs on-demand, job cluster sizing formulas, DBU cost attribution
- Day 3: Storage cost optimization — compaction ROI calculation, Delta table tiering to low-cost storage, vacuum aggressive tuning
- Day 4: Query cost attribution — identifying which teams/models consume most compute, implementing showback dashboards
- Day 5: Edge case: Runaway autoscaling — how a misconfigured max_workers or unbounded DLT pipeline spends 10× budget overnight

### Week 4: Resilience & Evolution
- Day 1: Data contracts as APIs — schema registries, versioning strategy, breaking vs non-breaking changes, consumer notification
- Day 2: Blue-green pipeline deployments — zero-downtime upgrades with dual-write and atomic cutover
- Day 3: Disaster recovery — RTO/RPO definitions, backup strategies for Delta tables, Kafka topics, and Airflow job state
- Day 4: Multi-region data — replication patterns, consistency tradeoffs, active-active vs active-passive for analytics data
- Day 5: Edge case: Vendor lock-in in data platforms — identifying lock-in risks in Delta/Unity Catalog, exit strategies, open format migration

---

## Step 2 — Calculate today's lesson

The curriculum uses an **anchor-date counter**, not calendar dates.

**Anchor date:** 2026-10-13 = Lesson 1 (Block 0: NumPy, Week 1, Day 1)

**Algorithm:**
1. Count weekdays (Mon–Fri) elapsed from anchor date to today, inclusive → `lesson_number`
   - If today IS the anchor date → lesson_number = 1
   - Each subsequent weekday adds 1 (skip Sat/Sun)
2. `curriculum_index` = lesson_number − 1  (0-indexed)
3. `block` = (curriculum_index // 20) % 13  (0–12, cycles every 13 blocks = 260 lessons)
4. `lesson_within_block` = curriculum_index % 20 + 1  (1–20)
5. `week` = (lesson_within_block − 1) // 5 + 1  (1–4)
6. `day_in_week` = (lesson_within_block − 1) % 5 + 1  (1–5)

**Block → topic mapping** (section `## Block [B]` in the curriculum):
- 0 → NumPy — Array Computing Foundations
- 1 → pandas — Data Manipulation in Depth
- 2 → Statistics for Data Engineers
- 3 → ML I — Applied Machine Learning
- 4 → ML II — Forecasting, Applied Problems & MLOps
- 5 → ML III — Deep Learning
- 6 → PySpark I — Internals
- 7 → PySpark II — Applied PySpark
- 8 → Databricks & Delta Lake
- 9 → Advanced SQL
- 10 → Data Modeling
- 11 → Data Quality & Observability
- 12 → Cloud Data Architecture
- after 12 → back to 0

Look up in `curriculum.md`: block [B] → Week [W] → Day [D] → that is today's topic.

---

## Step 3 — Generate the full lesson

Write a lesson for today's topic. Structure:

### Concept (100–150 words)
Explain the core idea. Assume strong SQL/data background. Explain WHY it matters in practice, not just what it is. Connect to real scenarios a data engineer faces.

### Example
Show a working code/SQL example. Prefer Databricks SQL, Redshift SQL, or PySpark based on the topic. The example should be realistic — not toy data, but something resembling actual analytics or pipeline work.

### Exercise (hands-on, 10–20 min)
One specific thing the learner can do today — query their own tables, run a command, sketch a design. Make it concrete, not vague ("try it on your data" is acceptable; "read about it" is not).

### Go deeper (2–3 resources)
Title + one-line description. Stick to reliable sources:
- Official docs (Databricks docs, AWS Redshift docs, Confluent blog)
- High-quality books (Designing Data-Intensive Applications, Fundamentals of Data Engineering)
- Well-known talks or posts (dbt blog, Martin Kleppmann, Netflix Tech Blog, Databricks blog)

---

## Step 4 — Send Slack DM

Send to DM channel `D07FLSJL007` (user: shyamu.yadav, ID: U07FYGJAGFP).

Format the message exactly as below (use Slack markdown — `*bold*`, `_italic_`, triple backticks for code):

```
:books: *Daily Data Lesson — [Weekday], [DD Mon YYYY]*
*[Block Topic] → Week [W]: [Weekly Sub-topic] → Day [D]: [Daily Topic]*

━━━━━━━━━━━━━━━━━━━

*[Daily Topic Title]*

[Concept: 3–4 paragraphs. Precise and technical. No bullet points — prose.]

*Example:*
```[language]
[working code or SQL — realistic, not toy]
```

*Exercise for today:*
> [one specific, hands-on task — 10–20 min]

*Go deeper:*
• *[Resource 1 title]* — [one-line description]
• *[Resource 2 title]* — [one-line description]
• *[Resource 3 title]* — [one-line description]

━━━━━━━━━━━━━━━━━━━
_Lesson [lesson_within_block] of 20 in this block · [Block Topic] · Next block: [Next Block Topic]_
```

---

## Step 5 — Report

State: which lesson was sent, the topic, and that Slack DM was delivered.

---

## Curriculum management

- **Edit topics:** Change the block in `curriculum.md`, then copy the same change into the embedded curriculum above (this file must stay self-contained for the cloud routine)
- **Add/remove a block:** Update the block count in Step 2 (`% 13`) and the block → topic mapping
- **Restart from Lesson 1:** Change the anchor date in Step 2, in `curriculum.md`, and in the routine prompt

---

## Scheduled routine

Fires automatically Monday–Friday at **8:30 AM IST** via cloud routine.
Slack target: shyamu.yadav (U07FYGJAGFP) · DM channel D07FLSJL007
