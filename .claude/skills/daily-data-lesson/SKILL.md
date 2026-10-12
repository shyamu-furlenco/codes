# Daily Data Lesson

Activate when:
- Cloud routine fires at 7:00 AM IST on a weekday (Mon–Fri)
- User says "send today's lesson", "give me today's data lesson", or `/daily-data-lesson`

---

## Purpose

Generate and send a personalized data engineering lesson to Slack every weekday morning. One lesson per day, covering a different topic each month. Full lesson format: concept explanation + working code example + hands-on exercise + resources to go deeper.

Audience: a senior data person at Furlenco who works daily with Databricks, Redshift, Kafka, and Python. Use precise technical language — no hand-holding, no unexplained jargon.

---

## Step 1 — Curriculum

The full 12-month topic breakdown is below (4 weeks × 5 days per month):

---

# Daily Data Lesson — 12-Month Curriculum

> **Anchor-date based** (NOT calendar-month based):
> Lesson 1 = 2026-10-12. Count elapsed weekdays from that date to determine the current lesson.
> 4 weeks × 5 days (Mon–Fri) = 20 lessons per topic block.
> After 12 blocks (240 lessons), the cycle repeats from block 0.
> The "Month N" labels below are section names only — Step 2 maps block → section.
>
> Depth standard: every lesson must cover the WHY, edge cases, and practical scenarios —
> not surface-level definitions. Assume strong data engineering background.
>
> **Topic block sequence (0-indexed from anchor date):**
> 0=Databricks · 1=PySpark · 2=Statistics · 3=Kafka & Streaming
> 4=Data Modeling · 5=Python for DE · 6=Airflow & Orchestration
> 7=dbt · 8=Data Quality & Observability · 9=Cloud Data Architecture
> 10=Databricks (cycle) · 11=PySpark (cycle) → then repeats from 0

---

## Month 6 (June): Databricks & Delta Lake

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

## Month 7 (July): PySpark Internals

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

## Month 8 (August): Statistics for Data Engineers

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

## Month 9 (September): Apache Kafka & Streaming

### Week 1: Kafka Internals
- Day 1: Log segment anatomy — .log, .index, .timeindex files; how consumers locate offsets efficiently without scanning the full log
- Day 2: Replication deep dive — ISR, acks=all, min.insync.replicas; what happens during leader failure, unclean leader election risks
- Day 3: Consumer group rebalancing — eager vs cooperative (incremental) rebalance; stop-the-world cost, rebalance storms and how to prevent them
- Day 4: Exactly-once semantics — producer idempotence, transaction API, two-phase commit across multiple topics/partitions
- Day 5: Edge case: Log compaction races — how a compacted topic can briefly return duplicate or missing messages during active compaction

### Week 2: Kafka Performance & Operations
- Day 1: Producer tuning — batch.size, linger.ms, buffer.memory, compression algorithm tradeoffs (snappy vs lz4 vs zstd) by use case
- Day 2: Consumer tuning — fetch.min.bytes, max.poll.records, session.timeout.ms, heartbeat.interval.ms and their interactions
- Day 3: Partition count decisions — throughput formula, over-partitioning costs, rebalancing overhead, and partition count immutability problem
- Day 4: Consumer lag deep dive — distinguishing healthy lag (burst absorption) from dangerous lag (consumer falling behind), alert thresholds
- Day 5: Edge case: Consumer group split-brain — what happens when two processes share the same group.id and how Kafka resolves it

### Week 3: Stream Processing Patterns
- Day 1: Windowing edge cases — late arrivals after watermark, allowed.lateness semantics, what Flink/Kafka Streams drop vs retains
- Day 2: Stateful streaming — RocksDB in Kafka Streams, state store sizing, changelog topic compaction, rebalance state restoration cost
- Day 3: Stream-table join semantics — KStream-KTable, ordering guarantees, co-partitioning requirements, foreign-key joins in KS 2.5+
- Day 4: Exactly-once end-to-end — source idempotence + Kafka EOS + sink idempotence chain; where each link can silently break
- Day 5: Edge case: Zombie fencing in Kafka transactions — what happens when a producer restarts mid-transaction, how epoch fencing prevents duplicates

### Week 4: Kafka at Scale
- Day 1: Schema evolution without downtime — full vs backward vs forward compatibility, how to execute a breaking schema change safely
- Day 2: Kafka Connect internals — SMTs (Single Message Transforms), error handling, dead letter queue, offset storage semantics
- Day 3: Tiered storage — infinite retention without disk cost, read-path impact, compaction behavior with tiered storage enabled
- Day 4: MirrorMaker 2 — active-active replication, offset translation, consumer group migration across clusters without re-reading from start
- Day 5: Practical design: SMS → Kafka → Furbooks pipeline with exactly-once guarantees, schema versioning, and dead letter handling

---

## Month 10 (October): Data Modeling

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

## Month 11 (November): Python for Data Engineering

### Week 1: pandas Internals & Scale
- Day 1: Copy-on-write semantics in pandas 2.x — SettingWithCopyWarning explained, how CoW changes mutation behavior, upgrading safely
- Day 2: Memory layout — contiguous vs non-contiguous arrays, why column operations are fast and row operations slow, memory_profiler in practice
- Day 3: pandas extension types — Arrow-backed StringDtype, nullable integers, their performance implications vs object dtype
- Day 4: Chunked processing — iterating large files with chunksize, generator-based pipelines, tracking progress without loading everything
- Day 5: Edge case: Implicit dtype casting in merge — how pandas silently upcasts int64 to float64 and corrupts join keys

### Week 2: Python for Pipeline Engineering
- Day 1: Generator patterns for ETL — lazy evaluation, yield-based pipelines for large datasets, memory-safe transformation chains
- Day 2: Concurrency model — asyncio vs threading vs multiprocessing; which to use for I/O-bound (API calls) vs CPU-bound (transforms)
- Day 3: Decorators for observability — timing, retry with backoff, circuit-breaker, idempotency guard as reusable decorators
- Day 4: Pydantic for schema validation — runtime type checking at pipeline boundaries, model validators, handling partial data
- Day 5: Edge case: Pickling failures in multiprocessing — what can't be pickled (lambda, closures, locks) and how to restructure

### Week 3: MLflow — Production Depth
- Day 1: MLflow tracking server architecture — local vs remote tracking, artifact store separation, backend store options and their failure modes
- Day 2: Model signatures and input examples — why they matter for serving, how to debug signature mismatches at inference time
- Day 3: Custom model flavors — wrapping a non-standard model (e.g., a SQL-based scorer or ensemble) as an MLflow artifact
- Day 4: MLflow Projects — reproducible training runs, Conda vs Docker environments, entry points for parameter sweeps
- Day 5: Edge case: Model registry race conditions — concurrent model version transitions, stage conflicts, and locking behavior

### Week 4: Production Python Patterns
- Day 1: Type hints for data code — Protocol, TypeVar, overload for pipeline function signatures; mypy integration in CI
- Day 2: Property-based testing — Hypothesis library for data transformations; generating edge-case inputs automatically
- Day 3: Profiling Python — cProfile for CPU, py-spy for live profiling, memory_profiler for RAM; finding the real bottleneck
- Day 4: Dependency management — pip vs conda vs uv, lock files, reproducible environments for Databricks jobs
- Day 5: Edge case: Import-time side effects in Spark — why module-level code breaks when pickled to executors; lazy import patterns

---

## Month 12 (December): Data Orchestration & Apache Airflow

### Week 1: Airflow Internals
- Day 1: Scheduler internals — DAG bag, DAG file parsing loop, how scheduling decisions are made, heartbeat mechanism
- Day 2: Executor comparison — LocalExecutor process model, CeleryExecutor worker pools, task state machine and state transitions
- Day 3: Metadata database — what's stored, growth patterns, how to purge safely (db clean) without losing audit history
- Day 4: DAG serialization — SerializedDAG purpose, how it affects dynamic DAG patterns, pitfalls with runtime-computed values
- Day 5: Edge case: DAG import errors — why one broken import pauses scheduling for all DAGs, and how to guard with try/except

### Week 2: Advanced DAG Patterns
- Day 1: Dynamic task mapping — expand() over unknown-size inputs in Airflow 2.3+, cross-product mapping, downstream dependency with mapped tasks
- Day 2: Dataset-based scheduling — how Dataset triggers work vs time-based crons, cross-DAG dependencies without ExternalTaskSensor polling
- Day 3: Setup and teardown tasks (Airflow 2.7+) — resource lifecycle management, teardown on failure, clearing behavior
- Day 4: Deferrable operators — suspending a task to free a worker slot while waiting on external events (Kafka message, S3 file, API result)
- Day 5: Edge case: ExternalTaskSensor deadlock — circular waits between DAGs, and how Dataset-based scheduling avoids them

### Week 3: Airflow in Production Data Stacks
- Day 1: Airflow + dbt integration — BashOperator vs DbtCloudRunJobOperator vs cosmos (Astronomer); manifest.json DAG generation
- Day 2: Airflow + Databricks — DatabricksRunNowOperator, DatabricksSubmitRunOperator, polling behavior, cluster reuse
- Day 3: Connection pooling and rate limiting — preventing 50 concurrent tasks from hammering an API; pool slots, connection limits
- Day 4: SLA misses — configuring SLA callbacks, distinguishing SLA miss from task failure, SLA in dynamic task mapped environments
- Day 5: Edge case: Timezone handling bugs — UTC vs local in start_date, execution_date vs data_interval_start behavior change in Airflow 2.2+

### Week 4: Scaling & Observability
- Day 1: KubernetesExecutor deep dive — pod templates, resource requests, node affinity, pod recycling for warm starts
- Day 2: Critical Airflow metrics — scheduler heartbeat, zombie task count, DAG parsing duration; StatsD + Prometheus setup
- Day 3: High-availability setup — multiple schedulers with HA, database HA, what happens during leader failover
- Day 4: Airflow vs Prefect vs Dagster — architectural philosophy differences, deployment model, observability out of the box
- Day 5: Edge case: Zombie tasks — what causes zombies (worker death, network partition), how the scheduler detects and reaps them

---

## Month 1 (January): dbt — Data Build Tool

### Week 1: dbt Core Internals
- Day 1: dbt graph construction — how ref() and source() build the DAG at parse time, why circular references fail at compile not runtime
- Day 2: Jinja compilation order — rendering phases, why you can't use ref() inside a macro that runs at parse time vs execute time
- Day 3: Incremental strategies deep — append, delete+insert, merge, insert_overwrite: idempotency guarantees, failure recovery for each
- Day 4: Microbatch (dbt 1.9+) — how it differs from time-filtered incremental, lookback window behavior, restatement handling
- Day 5: Edge case: Full refresh in CI — why running --full-refresh in CI against production is dangerous; environment isolation patterns

### Week 2: Testing & Data Contracts
- Day 1: dbt contract enforcement — contract: true, column-level constraints, what breaks at compile vs runtime when contract fails
- Day 2: Storing test failures — --store-failures mode, building a test result history table, alerting on test regressions
- Day 3: Threshold-parameterized tests — generic tests that accept config (e.g., max null pct, max row count delta); writing them correctly
- Day 4: Unit tests (dbt 1.8+) — testing model SQL logic with mocked input data without hitting the warehouse
- Day 5: Edge case: Flaky tests in dbt — non-deterministic failures from floating point, timezone drift, or data arrival ordering

### Week 3: Advanced dbt Patterns
- Day 1: Macro internals — Jinja context variables (this, model, graph, builtins), execute flag, compile-time vs run-time macro behavior
- Day 2: Adapter dispatch — how dbt macros resolve differently for Databricks vs Redshift, writing cross-platform macros safely
- Day 3: Semantic layer and MetricFlow — defining metrics, dimensions, grain; querying via dbt sl; limitations vs a full metrics layer
- Day 4: dbt Mesh — cross-project refs, public models, version pinning between producer/consumer projects
- Day 5: Edge case: Cross-project circular dependencies — how to restructure a mesh when two projects inadvertently reference each other

### Week 4: dbt Operations
- Day 1: State-based selection — --select state:modified+, how state comparison works via manifest diffing, what it misses (config changes)
- Day 2: Slim CI — defer + state to run only modified + downstream models against prod; risks of deferred reads on stale prod data
- Day 3: dbt + Airflow — parsing manifest.json to generate Airflow tasks, dependency-aware DAG from dbt graph
- Day 4: Model performance — identifying slow models via timing artifacts, warehouse-side optimization, materialization strategy review
- Day 5: Edge case: Partial run recovery — how to cleanly resume a failed dbt run without re-running upstream or duplicating incremental loads

---

## Month 2 (February): Data Quality & Observability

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

## Month 3 (March): Cloud Data Architecture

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

## Months 4 & 5 (April, May): Cycle restarts

> April = Databricks & Delta Lake (same content as June, revisited with a year of experience)
> May = PySpark Internals (same content as July)
> The curriculum then repeats from June onward.

---

---

## Step 2 — Calculate today's lesson

The curriculum uses an **anchor-date counter**, not calendar dates.

**Anchor date:** 2026-10-12 = Lesson 1 (Databricks & Delta Lake, Week 1, Day 1)

**Algorithm:**
1. Count weekdays (Mon–Fri) elapsed from anchor date to today, inclusive → `lesson_number`
   - If today IS the anchor date → lesson_number = 1
   - Each subsequent weekday adds 1 (skip Sat/Sun)
2. `curriculum_index` = lesson_number − 1  (0-indexed)
3. `month_block` = (curriculum_index // 20) % 12  (0–11, cycles every 12 blocks)
4. `lesson_within_month` = curriculum_index % 20 + 1  (1–20)
5. `week` = (lesson_within_month − 1) // 5 + 1  (1–4)
6. `day_in_week` = (lesson_within_month − 1) % 5 + 1  (1–5)

**Month block → topic mapping:**
- 0 → Databricks & Delta Lake (curriculum Month 6 section)
- 1 → PySpark Internals (Month 7)
- 2 → Statistics for Data Engineers (Month 8)
- 3 → Apache Kafka & Streaming (Month 9)
- 4 → Data Modeling (Month 10)
- 5 → Python for Data Engineering (Month 11)
- 6 → Airflow & Orchestration (Month 12)
- 7 → dbt (Month 1)
- 8 → Data Quality & Observability (Month 2)
- 9 → Cloud Data Architecture (Month 3)
- 10 → Databricks & Delta Lake again (same as block 0)
- 11 → PySpark Internals again (same as block 1)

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
*[Month Topic] → Week [W]: [Weekly Sub-topic] → Day [D]: [Daily Topic]*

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
_Lesson [N] of 20 this month · [Month Topic] · Topic changes in [Next Month]_
```

---

## Step 5 — Report

State: which lesson was sent, the topic, and that Slack DM was delivered.

---

## Curriculum management

- **Add/replace a monthly topic:** Edit `curriculum.md` and replace the month entry with new topic + 4-week breakdown
- **Remove a topic:** Replace it with a different topic you want instead (keep 12 entries total)
- **Reorder topics:** Swap month numbers between entries in `curriculum.md`

---

## Scheduled routine

Fires automatically Monday–Friday at **8:30 AM IST** via cloud routine.
Slack target: shyamu.yadav (U07FYGJAGFP) · DM channel D07FLSJL007
