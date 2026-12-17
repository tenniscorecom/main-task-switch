"""Salesforce のタスク2を取る。API 名はここにだけ書く。

API 名は全部仮。ここだけ直せば、SOQL も書き換える項目も変わる。
"""

import datetime as dt
from dataclasses import dataclass

from comken.toolbox.salesforce.client import SalesforceBase

# ── API 名 ── TODO: 実際の名前に直す
TASK_OBJECT = "Task2__c"
TASK_SUBJECT = "Subject__c"
TASK_BODY = "Body__c"
TASK_OWNER = "OwnerId"
TASK_KEY = "LinkKey__c"  # 連携キー。リストでどの案件か分かるように出すだけ
# 工事準備完了日（日付型）。タスク2 の項目でなければ、参照先からたどる名前にする
# （例: コンタクトにあるなら Contact__r.ReadyDate__c）
TASK_READY_DATE = "ReadyDate__c"

# 日程調整依頼のタスクだけを見る。schedule-task-sync が作るタスクの件名に入っている言葉
SCHEDULE_SUBJECT = "日程調整依頼"
# 本タスクに切り替えた印。件名にこの言葉があるタスクは、もう触らない
MAIN_MARK = "本タスク"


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
    rows = salesforce.query_rows(f"""
SELECT Id, {TASK_KEY}, {TASK_READY_DATE}, {TASK_SUBJECT}, {TASK_BODY}, {TASK_OWNER}
FROM {TASK_OBJECT}
WHERE {TASK_READY_DATE} != null
AND {TASK_SUBJECT} LIKE '%{SCHEDULE_SUBJECT}%'
AND (NOT {TASK_SUBJECT} LIKE '%{MAIN_MARK}%')
ORDER BY {TASK_READY_DATE}, Id
""")
    return [
        Task(
            task_id=str(row["Id"]),
            key=str(row[TASK_KEY]),
            ready_date=dt.date.fromisoformat(str(row[TASK_READY_DATE])),
            subject=str(row[TASK_SUBJECT]),
            body=str(row[TASK_BODY]),
            owner_id=str(row[TASK_OWNER]),
        )
        for row in rows
    ]
