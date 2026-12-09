# Streaming configuration decision table

| Decision | Selected choice | Why | Alternatives / trade-offs |
|---|---|---|---|
| Source | JSON files | Easy to inspect and suitable for event records | CSV is compact but has weaker nested-data support; Kafka is common for event brokers |
| Schema | Explicit `StructType` | Avoids inference overhead and stabilizes production parsing | Inference is convenient for exploration, not recommended for a stable stream |
| File arrival | New files in input directory | File source processes newly discovered files | Do not repeatedly overwrite/reuse filenames; use unique file names |
| Files per trigger | `maxFilesPerTrigger=1` | Makes micro-batches easy to observe | Increase for higher throughput |
| Event-time column | `event_time` | Business time when the event happened, not processing time | Processing time can misrepresent delayed events |
| Window | 10-minute tumbling | Non-overlapping reporting intervals | Sliding windows overlap and increase computation/state |
| Watermark | 10 minutes | Bounds state and allows events arriving up to the configured lateness threshold to contribute, subject to watermark progress | Longer watermark retains more state; shorter watermark may drop more late data |
| Trigger | `processingTime="30 seconds"` | Repeated micro-batches while the query is active | `availableNow=True` is useful for finite file backlogs; `once=True` is legacy/deprecated in newer Spark versions |
| Output mode | `append` | Emit finalized window aggregates after watermark makes them final | `update` emits changed rows; `complete` emits the full aggregate result each trigger |
| Sink | Console for learning | Immediate visibility during local practice | Production usually writes to a durable sink such as Delta/Parquet or a database |
| Checkpoint | Dedicated persistent directory | Stores offsets/progress and state for recovery | Do not delete it if you need to resume the same query; use a new checkpoint for a logically new query |
| Restart | Same query + same checkpoint | Allows recovery from recorded progress/state | Changing stateful query semantics may require a new checkpoint and controlled migration |
| Late events | Watermark-bounded handling | Limits how long old window state is kept | Watermark is not an exact per-row timer; late-data acceptance depends on global watermark progress |

## Trigger/output-mode quick selection

| Situation | Trigger | Output mode | Reason |
|---|---|---|---|
| Always-on event processing | Processing-time interval | Append for finalized windows | Repeated micro-batches with low-latency results |
| Process current file backlog and stop | Available-now | Append for finalized windows | Drains available input in one or more micro-batches, then terminates |
| Show changing aggregates | Processing-time interval | Update | Emits rows whose aggregate values changed |
| Periodically publish the entire aggregate table | Processing-time interval | Complete | Rewrites/emits all aggregate rows each trigger; can be expensive |
| Stateless row filtering | Any suitable trigger | Append | Each input row can be emitted once |
| Stateful window aggregation | Depends on sink and aggregation | Append, Update, or Complete where supported | Mode must be supported by the query and sink |

## Important correctness notes

1. `withWatermark("event_time", "10 minutes")` does not mean every event exactly 10 minutes late is guaranteed to be accepted or every older event is immediately dropped. Spark advances a query watermark based on observed event-time progress and the configured delay.
2. For aggregation on event-time windows, `append` waits until the window is finalized by watermark progress. A small input may appear to produce no output until later event-time data advances the watermark.
3. Output-mode compatibility depends on the operation and sink. Always check the exact Spark version and sink.
4. A checkpoint is not an output-data backup. It stores query progress and state needed for recovery.
5. File-source streaming expects newly arriving files. Copy new files into the input folder while the query runs; do not edit a file after Spark has processed it.
