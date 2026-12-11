import statistics
import time
from datetime import datetime, timezone

from neuralflow.jobs.types import JobType
from neuralflow.workers.execution import execute_job

LIMIT = 700_000
RUNS = 7

print("NeuralFlow local prime sieve benchmark")
print(f"Limit: {LIMIT:,}")
print(f"Runs: {RUNS}")
print(f"Start UTC: {datetime.now(timezone.utc).isoformat()}")

# Warm-up (not included in results)
execute_job(JobType.PRIME_SIEVE, {"limit": LIMIT})

times = []

for i in range(1, RUNS + 1):
    start_wall = datetime.now(timezone.utc)
    start = time.perf_counter()

    result = execute_job(JobType.PRIME_SIEVE, {"limit": LIMIT})

    elapsed = time.perf_counter() - start
    end_wall = datetime.now(timezone.utc)

    times.append(elapsed)

    print(
        f"Run {i}: {elapsed * 1000:.3f} ms | "
        f"primes={len(result['primes'])} | "
        f"start={start_wall.isoformat()} | "
        f"end={end_wall.isoformat()}"
    )

print("\nSummary")
print(f"Mean:   {statistics.mean(times) * 1000:.3f} ms")
print(f"Median: {statistics.median(times) * 1000:.3f} ms")
print(f"Min:    {min(times) * 1000:.3f} ms")
print(f"Max:    {max(times) * 1000:.3f} ms")
