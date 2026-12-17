"""工事準備完了日が入った日程調整依頼タスクを、本タスクに切り替える。全体の流れ。

1. 工事準備完了日が入っていて、まだ切り替えていないタスクを Salesforce から取る
2. 件名・本文・所有者を 1 件ずつ書き換える
3. 全部のタスクの結果と、変える前の中身を Excel のリストに書く
"""

import logging
from collections import Counter

from comken.exceptions import ComkenError, SalesforceError, SalesforceRequestError
from comken.runtime import is_dry_run
from comken.toolbox.salesforce.client import SalesforceBase

from src.constants import OUTPUT_FOLDER, OWNER_ID, SALESFORCE_SANDBOX, SALESFORCE_SITE, TASK_OBJECT
from src.main_task import build_changes
from src.result_list import Outcome, Switch, write_result_list
from src.salesforce import find_ready_tasks

logger = logging.getLogger(__name__)


def run() -> list[Switch]:
    """対象のタスクを本タスクに切り替え、タスクごとの結果を返す。"""
    # 所有者を書き忘れたまま動かすと全件が断られるので、先に止める
    if not OWNER_ID:
        raise ComkenError(
            "本タスクの所有者が決まっていません。\n"
            "対処: src/constants.py の OWNER_ID に、所有者にするユーザーの Salesforce の ID を"
            "書いてください。"
        )

    # ── 1. 対象のタスクを取り、タスクごとに書き込む中身を組み立てる ──
    with SALESFORCE_SITE(sandbox=SALESFORCE_SANDBOX) as salesforce:
        tasks = find_ready_tasks(salesforce)
        result = [Switch(task, build_changes(task)) for task in tasks]
        try:
            # ── 2. 1 件ずつ書き換える ──
            # dry-run 中は変えない。結果は「まだ変えていない」のままリストに出る
            if not is_dry_run():
                for row in result:
                    switch_task(salesforce, row)
        finally:
            # ── 3. 結果をログと Excel のリストに出す ──
            # 途中で止まっても、そこまでに変えたタスクを後から追えるようにする
            log_result(result)
            write_result_list(result, OUTPUT_FOLDER)
    return result


def switch_task(salesforce: SalesforceBase, row: Switch) -> None:
    """タスク 1 件を書き換え、結果を書き込む。断られても、残りのタスクは続ける。"""
    try:
        salesforce.update(TASK_OBJECT, row.task.task_id, row.changes)
    except SalesforceRequestError as error:
        # このタスクだけ断られた（権限が無い、項目名が違うなど）
        row.outcome = Outcome.REJECTED
        row.reason = str(error)
    except SalesforceError as error:
        # 返事が来る前に切れると、Salesforce 側では変わっていることがある
        row.outcome = Outcome.INTERRUPTED
        row.reason = str(error)
        raise
    else:
        row.outcome = Outcome.CHANGED


def log_result(result: list[Switch]) -> None:
    """タスクを 1 件ずつ、最後に結果ごとの件数をログに出す。"""
    # 断られたタスクは、目立つように警告で出す
    for row in result:
        level = logging.WARNING if row.reason else logging.INFO
        logger.log(level, "%s: タスク %s %s", row.outcome, row.task.task_id, row.reason)
    logger.info("[件数] 対象: %d 件", len(result))
    # 最後に、結果ごとの件数を出す
    for outcome, count in Counter(row.outcome for row in result).items():
        logger.info("[件数] %s: %d 件", outcome, count)
