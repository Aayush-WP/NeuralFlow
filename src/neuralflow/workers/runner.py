"""Command-line entry point for one registered worker process."""

import argparse
import logging

from redis import Redis

from neuralflow.config import get_settings
from neuralflow.db.session import get_session_factory
from neuralflow.workers.stream import WorkerStreamConsumer


def main() -> None:
    """Run one worker process for the supplied stable worker ID."""

    parser = argparse.ArgumentParser(description="Run a NeuralFlow worker")
    parser.add_argument("--worker-id", required=True, help="registered worker identity")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO)
    settings = get_settings()
    redis_client = Redis.from_url(settings.valkey_url, decode_responses=True)
    consumer = WorkerStreamConsumer(
        worker_id=args.worker_id,
        redis_client=redis_client,
        session_factory=get_session_factory(settings.database_url),
        settings=settings,
    )
    try:
        consumer.run_forever()
    except KeyboardInterrupt:
        logging.getLogger(__name__).info("worker %s stopping", args.worker_id)
    finally:
        try:
            consumer.stop()
        except Exception:
            logging.getLogger(__name__).exception(
                "could not mark worker %s offline", args.worker_id
            )
        redis_client.close()


if __name__ == "__main__":
    main()
