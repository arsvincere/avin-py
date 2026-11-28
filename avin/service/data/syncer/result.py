# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from dataclasses import dataclass

from avin.service.data.syncer.task import (
    ConvertTask,
    DownloadTask,
    UpdateTask,
)
from avin.service.format import Align, format_int, format_table


@dataclass(frozen=True, slots=True)
class DataSyncResult:
    downloaded: tuple[DownloadTask, ...]
    updated: tuple[UpdateTask, ...]
    converted: tuple[ConvertTask, ...]
    is_status: bool = False

    def __post_init__(self) -> None:
        _check_tasks(self.downloaded, DownloadTask, "downloaded")
        _check_tasks(self.updated, UpdateTask, "updated")
        _check_tasks(self.converted, ConvertTask, "converted")

        if not isinstance(self.is_status, bool):
            raise TypeError(
                f"Expected bool for 'is_status', "
                f"got {type(self.is_status).__name__}"
            )

    @property
    def is_empty(self) -> bool:
        return not (self.downloaded or self.updated or self.converted)

    @property
    def total(self) -> int:
        return len(self.downloaded) + len(self.updated) + len(self.converted)

    def report(self) -> str:
        if self.is_empty:
            return "Everything is up to date."

        labels = (
            (
                ("To download", self.downloaded),
                ("To update", self.updated),
                ("To convert", self.converted),
            )
            if self.is_status
            else (
                ("Downloaded", self.downloaded),
                ("Updated", self.updated),
                ("Converted", self.converted),
            )
        )

        headers = ("Action", "Tasks")
        aligns: tuple[Align, ...] = ("left", "right")
        rows = [
            (label, format_int(len(tasks)))
            for label, tasks in labels
            if tasks
        ]
        summary_label = (
            "Total planned:" if self.is_status else "Total synced:"
        )
        summary = (summary_label, f"{format_int(self.total)} tasks")

        return format_table(
            headers,
            rows,
            alignments=aligns,
            summary=summary,
        )


def _check_tasks(tasks: object, task_type: type, name: str) -> None:
    if not isinstance(tasks, tuple):
        raise TypeError(
            f"Expected tuple for '{name}', got {type(tasks).__name__}"
        )

    for task in tasks:
        if not isinstance(task, task_type):
            raise TypeError(
                f"Expected {task_type.__name__} in '{name}', "
                f"got {type(task).__name__}"
            )
