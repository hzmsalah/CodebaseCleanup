# SQL Server performance evidence

## Choose a comparable statement

Trace a hot endpoint to its EF Core call site or stored procedure and the specific statement it runs. Use existing, sanitized traces and the DBA's local mapping to associate a stable name such as `orders.list.page` with one Query Store query ID per build. Verify the operation, parameter types, filters, context settings, database and replica scope. IDs are local and can change after a rewrite or reset. A matching hash alone cannot establish identity. Include every plan for the ID.

If one statement splits into several, report each separately and compare the whole operation with per-request traces. Leave ambiguous matches unscored. Keep SQL text, plans, values, connection details and personal identifiers out of the report.

## Collect only with authorization

Prefer an existing approved aggregate export. [query-store.sql](query-store.sql) is an optional read-only template for SQL Server 2016+ with Query Store already available. A DBA must review and authorize its use on the intended database. Use a least-privileged session and a short client timeout. Catalog reads still have a cost. Never enable, clear, flush or reconfigure capture for this audit.

Bind `@query_id` as a positive `bigint` and `@start_utc`, `@end_utc` as `datetimeoffset(7)` with explicit `+00:00` offsets. Use a completed window of at most 24 hours. Match both windows to stored interval boundaries, load, data size, tenant mix and warm-up state. Exclude deployments and allow time for capture to settle.

## Interpret the single result row

- Only whole intervals inside `[start, end)` contribute. Require `coverage = aligned` and `sample_status = observed` before comparison. Check `first_start`, `last_end`, `full_buckets` and `sampled_buckets`. Fewer sampled buckets can mean inactivity or missed capture. Check capture policy, read-only periods, retention and resets. Omit unavailable or unreliable evidence and record why. Never substitute zero.
- `calls` counts regular executions. For each cost, the template sums each runtime row's mean multiplied by its execution count across all intervals and plans, then divides by total regular calls. Elapsed and CPU times convert from microseconds to milliseconds. Logical reads count 8 KiB pages per execution. Some counters can be unavailable or reported as zero for memory-optimized workloads.
- Keep aborted calls, exceptions and plan counts alongside the comparison. Faster successful calls can hide timeouts, cancellations, retries or rejected work. Check API errors and tail latency separately. Compare calls per matched request and total CPU and reads as well as the means. Query Store averages cannot recover p95 or attribute shared SQL to one endpoint.

Copy only the four fields below into the evidence under the stable name. This example is synthetic.

```json
{"sql":{"orders.list.page":{"calls":120,"avg_ms":4.5,"cpu_ms":2.1,"logical_reads":18.0}}}
```

## Verify changes

Look for EF Core queries in loops, repeated enumeration, oversized joins, early materialization and unbounded paging. In isolated tests, compare result sets, stable ordering, tenant and permission filters, nulls and totals. Exercise concurrent readers and writers, retries and rollbacks. Check for duplicates, lost updates, deadlocks and longer lock holds. Preserve transaction boundaries and isolation.

For PostgreSQL, use approved before/after snapshots of existing `pg_stat_statements` counters within each window. Check for resets and evictions. Divide the change in `total_exec_time` by the positive change in `calls`. Report block hits and reads separately. Leave the SQL Server metric group absent if equivalent CPU and logical reads are unavailable.
