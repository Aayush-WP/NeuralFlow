"""Command-line entry point for the single scheduler process."""

import argparse
import logging

from redis import Redis

from neuralflow.config import get_settings
from neuralflow.db.session import get_session_factory
from neuralflow.scheduler.policies import SchedulingPolicy, make_policy
from neuralflow.scheduler.service import Scheduler


def main() -> None:
    """Run one scheduler using Round Robin or Least-Loaded worker selection."""

    parser = argparse.ArgumentParser(description="Run the NeuralFlow scheduler")
    parser.add_argument(
        "--policy",
        choices=[policy.value for policy in SchedulingPolicy],
        default=SchedulingPolicy.LEAST_LOADED.value,
        help="worker selection policy (ML policy uses least-loaded if model is absent)",
    )
    parser.add_argument(
        "--model-path",
        default="models/runtime_model.json",
        help="measured runtime model used by ml-earliest-completion",
    )
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO)
    settings = get_settings()
    redis_client = Redis.from_url(settings.valkey_url, decode_responses=True)
    runtime_model = None
    if args.policy == SchedulingPolicy.ML_EARLIEST_COMPLETION.value:
        from neuralflow.ml.runtime_model import RuntimeModel

        runtime_model = RuntimeModel.load(args.model_path)
        if runtime_model is None:
            logging.getLogger(__name__).warning(
                "no valid runtime model at %s; using Least-Loaded policy", args.model_path
            )
    scheduler = Scheduler(
        redis_client,
        get_session_factory(settings.database_url),
        settings,
        policy=make_policy(args.policy, runtime_model),
    )
    try:
        scheduler.run_forever()
    except KeyboardInterrupt:
        logging.getLogger(__name__).info("scheduler stopping")
    finally:
        redis_client.close()


if __name__ == "__main__":
    main()
