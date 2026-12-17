-- SQL Server 2016+ Query Store. DBA review and authorization required.
-- Bind @query_id bigint, @start_utc datetimeoffset(7), @end_utc datetimeoffset(7).
-- One database-local query ID, [start, end), at most 24 hours. See sql-server.md.
IF @query_id IS NULL OR @query_id <= 0
   OR @start_utc IS NULL OR @end_utc IS NULL
   OR DATEPART(TZOFFSET, @start_utc) <> 0 OR DATEPART(TZOFFSET, @end_utc) <> 0
   OR @end_utc <= @start_utc OR @end_utc > SYSDATETIMEOFFSET()
   OR @start_utc < DATEADD(DAY, -1, @end_utc)
BEGIN
    THROW 50001, 'Supply a positive query ID and a completed UTC window of at most 24 hours.', 1;
END;

WITH buckets AS (
    SELECT i.runtime_stats_interval_id, i.start_time, i.end_time,
           LAG(i.end_time) OVER (ORDER BY i.start_time, i.runtime_stats_interval_id) AS prior_end
    FROM sys.query_store_runtime_stats_interval AS i
    WHERE i.start_time >= @start_utc AND i.end_time <= @end_utc
),
samples AS (
    SELECT r.runtime_stats_interval_id, r.plan_id,
           CASE WHEN r.execution_type = 0 THEN r.count_executions END AS n,
           CASE WHEN r.execution_type = 3 THEN r.count_executions ELSE 0 END AS aborted,
           CASE WHEN r.execution_type = 4 THEN r.count_executions ELSE 0 END AS exceptions,
           r.avg_duration, r.avg_cpu_time, r.avg_logical_io_reads
    FROM sys.query_store_plan AS p
    JOIN sys.query_store_runtime_stats AS r ON r.plan_id = p.plan_id
    WHERE p.query_id = @query_id
),
totals AS (
    SELECT MIN(b.start_time) AS first_start, MAX(b.end_time) AS last_end,
           MAX(CASE WHEN b.prior_end <> b.start_time THEN 1 ELSE 0 END) AS discontinuity,
           COUNT_BIG(DISTINCT b.runtime_stats_interval_id) AS full_buckets,
           COUNT_BIG(s.plan_id) AS runtime_rows,
           COUNT_BIG(DISTINCT CASE WHEN s.n > 0 THEN s.runtime_stats_interval_id END) AS sampled_buckets,
           COUNT_BIG(DISTINCT CASE WHEN s.n > 0 THEN s.plan_id END) AS regular_plans,
           SUM(s.aborted) AS aborted_calls, SUM(s.exceptions) AS exception_calls,
           SUM(s.n) AS calls,
           MAX(CASE WHEN s.n > 0 AND (s.avg_duration IS NULL OR s.avg_cpu_time IS NULL
                                      OR s.avg_logical_io_reads IS NULL) THEN 1 ELSE 0 END) AS missing_cost,
           SUM(s.n * s.avg_duration) AS total_us,
           SUM(s.n * s.avg_cpu_time) AS total_cpu_us,
           SUM(s.n * s.avg_logical_io_reads) AS total_reads
    FROM buckets AS b
    LEFT JOIN samples AS s ON s.runtime_stats_interval_id = b.runtime_stats_interval_id
)
SELECT @query_id AS query_id, first_start, last_end, full_buckets, sampled_buckets,
       CASE WHEN full_buckets = 0 THEN 'no_full_buckets'
            WHEN discontinuity = 1 THEN 'gap_or_overlap'
            WHEN first_start <> @start_utc OR last_end <> @end_utc THEN 'partial_window'
            ELSE 'aligned' END AS coverage,
       CASE WHEN runtime_rows = 0 THEN 'no_rows'
            WHEN calls IS NULL OR calls <= 0 THEN 'no_regular_calls'
            WHEN missing_cost = 1 THEN 'missing_cost'
            ELSE 'observed' END AS sample_status,
       regular_plans, aborted_calls, exception_calls, calls,
       CASE WHEN missing_cost = 0 THEN total_us / NULLIF(calls, 0) / 1000.0 END AS avg_ms,
       CASE WHEN missing_cost = 0 THEN total_cpu_us / NULLIF(calls, 0) / 1000.0 END AS cpu_ms,
       CASE WHEN missing_cost = 0 THEN total_reads / NULLIF(calls, 0) END AS logical_reads
FROM totals;
