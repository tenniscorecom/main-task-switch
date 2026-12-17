"""本タスクにするとき、タスクの件名・本文・所有者を何に変えるか。"""

import datetime as dt
from typing import Any

from src.salesforce import MAIN_MARK, TASK_BODY, TASK_OWNER, TASK_SUBJECT, Task

# 本タスクの所有者にするユーザー（かキュー）の Salesforce の ID。TODO: 実際の ID を書く
OWNER_ID = ""


def build_changes(task: Task) -> dict[str, Any]:
    """タスク2 に書き込む項目と値を返す。"""
    return {
        TASK_SUBJECT: main_subject(task.subject),
        TASK_BODY: main_body(task.ready_date),
        TASK_OWNER: OWNER_ID,
    }


def main_subject(subject: str) -> str:
    """件名。今の件名の前に印を付ける（例: 【本タスク】日程調整依頼（回線））。

    今の件名は消さない。「日程調整依頼」や「回線」「光テレビ」が無くなると、schedule-task-sync が
    「タスクがまだ無い」とみなして、同じ案件のタスクをもう 1 つ作るため。
    ``MAIN_MARK`` も必ず入れる。入っていないと、次の実行でもう一度変えてしまう。
    TODO: 実際の件名に直す。
    """
    return f"【{MAIN_MARK}】{subject}"


def main_body(ready_date: dt.date) -> str:
    """本文。今の本文は置き換える（元の本文は結果のリストに残る）。

    TODO: 本文の文面は社内で決める。
    """
    return (
        "工事の準備が完了しました"
        f"（工事準備完了日: {ready_date.year}年{ready_date.month}月{ready_date.day}日）。"
        "工事日の調整をお願いします。"
    )
