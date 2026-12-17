"""Salesforce から、本タスクに切り替えるタスク2を取る。API 名は ``src/constants.py`` にある。"""

import datetime as dt
from dataclasses import dataclass

from comken.toolbox.salesforce.client import SalesforceBase

from src.constants import (
    MAIN_MARK,
    SCHEDULE_SUBJECT,
    TASK_BODY,
    TASK_KEY,
    TASK_OBJECT,
    TASK_OWNER,
    TASK_READY_DATE,
    TASK_SUBJECT,
)


@dataclass(frozen=True)
class Task:
    """工事準備完了日が入った、まだ切り替えていないタスク2。"""

    task_id: str
    key: str  # 連携キー
    ready_date: dt.date  # 工事準備完了日
    subject: str
    body: str
    owner_id: str


def find_ready_tasks(salesforce: SalesforceBase) -> list[Task]:
    """工事準備完了日が入っていて、まだ本タスクにしていない日程調整依頼タスクを取る。"""
    # WHERE の 3 行が「対象にする条件」。上から
    # 1. 工事準備完了日が入っている
    # 2. 日程調整依頼のタスクである
    # 3. まだ本タスクに切り替えていない
    # 終わったタスクを外すなど、条件を増やすときは、AND の行を足す
    rows = salesforce.query_rows(f"""
SELECT Id, {TASK_KEY}, {TASK_READY_DATE}, {TASK_SUBJECT}, {TASK_BODY}, {TASK_OWNER}
FROM {TASK_OBJECT}
WHERE {TASK_READY_DATE} != null
AND {TASK_SUBJECT} LIKE '%{SCHEDULE_SUBJECT}%'
AND (NOT {TASK_SUBJECT} LIKE '%{MAIN_MARK}%')
ORDER BY {TASK_READY_DATE}, Id
""")
    # Salesforce の 1 件を、項目名ではなく分かりやすい名前で扱えるようにする
    return [
        Task(
            task_id=str(row["Id"]),
            key=str(row[TASK_KEY]),
            # Salesforce の日付は「2026-12-05」の形で届く
            ready_date=dt.date.fromisoformat(str(row[TASK_READY_DATE])),
            subject=str(row[TASK_SUBJECT]),
            body=str(row[TASK_BODY]),
            owner_id=str(row[TASK_OWNER]),
        )
        for row in rows
    ]
