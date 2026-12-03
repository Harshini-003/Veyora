"""Redis-backed forecast dispatch for the full Compose profile."""
import os

from celery import Celery, Task

broker = Celery("veyora", broker=os.environ["VEYORA_REDIS_URL"])
broker.conf.update(
    task_serializer="json",
    accept_content=["json"],
    task_ignore_result=True,
    worker_prefetch_multiplier=1,
    task_soft_time_limit=165,
    task_time_limit=180,
    broker_connection_retry_on_startup=True,
)


class ForecastTask(Task):
    def on_failure(self, exc, task_id, args, kwargs, einfo):
        from main import store_state

        if args:
            store_state(args[0], "failed", {"error": "The forecast worker could not complete the run."})


@broker.task(name="veyora.forecast", base=ForecastTask)
def process_forecast(key):
    from main import process_queued_forecast

    process_queued_forecast(key)
