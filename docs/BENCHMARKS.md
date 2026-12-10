# NeuralFlow benchmark methodology and results

## What was measured

The M9 benchmark measures service times for NeuralFlow's three fixed, bounded job types by executing each workload once in a spawned child process. It then replays the same generated arrivals and measured service times against Round Robin, Least-Loaded, and ML-earliest-completion scheduling policies. This isolates scheduling decisions from runtime variability; it is **not** a live multi-worker throughput benchmark.

Recorded run: **2026-12-10**, Python 3.12.3, WSL2, 20 logical CPUs.

| Setting | Value |
|---|---:|
| Seed | `20261210` |
| Calibration executions | 24 total; 8 sizes per job type |
| Workload traces | Uniform small, mixed high variance, bursty |
| Jobs per trace | 30 |
| Simulated workers | 3 |
| Replays per policy and trace | 5 |
| Measured trace executions | 90 total |

Calibration samples train one per-type runtime model. Trace jobs use deterministic parameters and arrival times for a given seed. Each trace job's service time is measured once, then held identical across all three policies and all five replays. Makespan is reported as the median across replays; wait time, throughput, utilization, and scheduler decision overhead are averages from the replay report.

## Results

The table reports the measured run's median makespan and mean replay metrics. Times are milliseconds; utilization is a percentage. `ML Δ` compares ML makespan with Least-Loaded.

| Workload | Policy | Median makespan | Mean wait | P95 wait | Throughput (jobs/s) | Worker utilization | Decision overhead |
|---|---|---:|---:|---:|---:|---:|---:|
| Uniform small | Round Robin | 1312.34 | 216.85 | 468.82 | 22.86 | 95.42% | 0.009 ms |
| Uniform small | Least-Loaded | 1324.68 | 221.65 | 486.57 | 22.65 | 94.54% | 0.020 ms |
| Uniform small | ML earliest completion | 1306.79 | 221.37 | 474.91 | 23.02 | 95.83% | 2.136 ms |
| Mixed high variance | Round Robin | 2234.37 | 0.00 | 0.00 | 13.43 | 54.95% | 0.010 ms |
| Mixed high variance | Least-Loaded | 2234.37 | 0.00 | 0.00 | 13.43 | 54.95% | 0.021 ms |
| Mixed high variance | ML earliest completion | 2234.37 | 0.00 | 0.00 | 13.43 | 54.95% | 0.578 ms |
| Bursty | Round Robin | 2211.34 | 54.16 | 149.50 | 13.57 | 58.88% | 0.009 ms |
| Bursty | Least-Loaded | 2211.34 | 54.16 | 149.50 | 13.57 | 58.88% | 0.020 ms |
| Bursty | ML earliest completion | 2211.34 | 49.36 | 128.43 | 13.57 | 58.88% | 0.796 ms |

ML changed median makespan by **-1.35%** on uniform-small and **0.00%** on the other two traces versus Least-Loaded. ML also used more decision time in this run. These results do not demonstrate a general ML speedup.

## Limits and interpretation

- The replay does not model simultaneous CPU contention, worker-to-worker hardware differences, network delays, or Valkey/PostgreSQL load.
- Runtime measurements include child-process startup and IPC. A rerun measures service times again, so exact timing results can change even with the same workload seed.
- The three simulated workers are replay slots; this benchmark does not start three live worker services.
- Results are preliminary and specific to this machine, Python version, trace sizes, and measured sample set.

## Reproduce

From the repository root, run:

```bash
PYTHONPATH=src .venv/bin/python -m neuralflow.ml.benchmark \
  --seed 20261210 --jobs-per-workload 30 --workers 3 --repetitions 5 \
  --output data/generated/scheduler_benchmark.json \
  --model-output models/runtime_model.json
```

The generated report and model are ignored by Git. The checked-in table above records the measured run used for the M9 implementation; do not treat a new rerun as an exact reproduction of measured durations.
