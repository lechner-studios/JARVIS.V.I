"""Tests for CloudSkillRunner's create-and-poll loop against the browser-use-sdk API.

The tasks client is autospecced from the installed SDK and returns the SDK's
own response models, so a renamed method, a changed call signature or a
changed status type fails here.
"""

from __future__ import annotations

import uuid
from unittest.mock import AsyncMock, MagicMock, create_autospec, patch

from browser_use_sdk.generated.v2.models import (
    TaskCreatedResponse,
    TaskStatus,
    TaskStatusView,
)
from browser_use_sdk.v2.resources.tasks import AsyncTasks

from agents.cloud_skills import CloudSkillRunner


def _make_runner() -> tuple[CloudSkillRunner, AsyncTasks, uuid.UUID]:
    settings = MagicMock()
    settings.browser_use_api_key = "test-key"
    settings.browser_use_profile_id = None
    settings.op_vault_id = None
    runner = CloudSkillRunner(settings)

    task_id = uuid.uuid4()
    tasks = create_autospec(AsyncTasks, instance=True)
    tasks.create_task.return_value = TaskCreatedResponse.model_validate(
        {"id": str(task_id), "sessionId": str(uuid.uuid4())}
    )
    client = MagicMock()
    client.tasks = tasks
    runner._client = client
    return runner, tasks, task_id


def _status_view(task_id: uuid.UUID, state: TaskStatus, **fields: object) -> TaskStatusView:
    """Build the model the way the SDK does from an API response."""
    return TaskStatusView.model_validate({"id": str(task_id), "status": state.value, **fields})


async def test_create_and_poll_returns_output_when_task_finishes() -> None:
    runner, tasks, task_id = _make_runner()
    tasks.status.side_effect = [
        _status_view(task_id, TaskStatus.started),
        _status_view(task_id, TaskStatus.finished, output="done", isSuccess=True),
    ]

    with patch("agents.cloud_skills.asyncio.sleep", new=AsyncMock()):
        result = await runner._create_and_poll("look something up", timeout=10.0)

    assert result is not None
    assert result["output"] == "done"
    assert result["success"] is True
    assert result["task_id"] == task_id
    assert tasks.status.await_count == 2
    tasks.status.assert_awaited_with(task_id)


async def test_create_and_poll_times_out_while_task_runs() -> None:
    runner, tasks, task_id = _make_runner()
    tasks.status.return_value = _status_view(task_id, TaskStatus.started)

    with patch("agents.cloud_skills.asyncio.sleep", new=AsyncMock()):
        result = await runner._create_and_poll("look something up", timeout=4.0)

    assert result is not None
    assert result["success"] is False
    assert result["timed_out"] is True
    assert tasks.status.await_count == 2
