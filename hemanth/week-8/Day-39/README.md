# PySpark File-Source Structured Streaming Assignment

## Environment
Designed for local PySpark on Windows. Activate your existing `.spark` virtual environment before running.

## Files
- `streaming_job.py`: standalone streaming application.
- `streaming_assignment.ipynb`: guided notebook.
- `decision_table.md`: configuration decision table.
- `input/*.json`: sample newline-delimited JSON event files.
- `output/`: streaming output location (created/used by exercises).
- `checkpoints/`: persistent checkpoint locations.

## Run the standalone job
From this project directory in PowerShell:

```powershell
.\.spark\Scripts\Activate.ps1
python .\streaming_job.py
```

If your virtual environment is outside this project, activate it using its actual path first.

While the query is running, copy a NEW JSON file into `input` using a new filename. The query is configured with a 30-second processing-time trigger and processes at most one new file per micro-batch.

## Notebook
Open `streaming_assignment.ipynb` in Jupyter or VS Code. Run cells in order. The notebook starts a query in a background thread so you can add a file and inspect progress. Stop the query before rerunning the streaming cells.

## Reset for a fresh exercise
Stop the query first. To reset state for a completely fresh run, remove the relevant checkpoint directory and output directory only after confirming you no longer need recovery from the previous run. Never delete a live query's checkpoint.

## Watermark demonstration
The sample `late_event_example.json` contains an old event. It is an illustration only: whether Spark drops it depends on the watermark already advanced by newer event-time data. Run the query, let newer event times advance the watermark, then add the late file under a new filename. Compare with a fresh checkpoint run.

## Notes
- The sample timestamps are fixed for reproducibility; the stream does not depend on wall-clock time.
- A file source discovers new files. Existing files present before the query starts may be processed as initial backlog.
- For production, use a durable sink and operational monitoring rather than console output.
