"""Regression test: Celery workers must know the orchestrator task.

The v7 live run failed because ``backend/queue/celery_app.py`` did not import
``backend.queue.tasks``; the worker booted with an empty task registry and
discarded ``run_orchestrator_task`` as unregistered.
"""
from backend.queue.celery_app import celery_app


def test_worker_import_default_modules_registers_orchestrator_task():
    celery_app.loader.import_default_modules()
    assert "run_orchestrator_task" in celery_app.tasks
    assert celery_app.conf.task_routes["run_orchestrator_task"]["queue"] == "high_priority"
