"""本タスクにするとき、タスクに書き込む中身を組み立てる。文面は ``src/constants.py`` にある。"""

import datetime as dt
from typing import Any

from src.constants import (
    MAIN_BODY,
    OWNER_ID,
    SUBJECT_PREFIX,
    TASK_BODY,
    TASK_OWNER,
    TASK_SUBJECT,
)
from src.salesforce import Task


def build_changes(task: Task) -> dict[str, Any]:
    """タスク2 に書き込む項目と値を返す。"""
    # 左が Salesforce の項目、右が入れる値。変える項目を増やすときは、ここに 1 行足す
    return {
        # 今の件名は消さずに、前に印を付ける。「日程調整依頼」や「回線」が件名から無くなると、
        # schedule-task-sync が「タスクがまだ無い」とみなして、もう 1 つ作ってしまうため
        TASK_SUBJECT: f"{SUBJECT_PREFIX}{task.subject}",
        TASK_BODY: MAIN_BODY.format(ready_date=_japanese_date(task.ready_date)),
        TASK_OWNER: OWNER_ID,
    }


def _japanese_date(date: dt.date) -> str:
    """2026-12-05 → 2026年12月5日"""
    return f"{date.year}年{date.month}月{date.day}日"
