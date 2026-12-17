"""結果のリスト（Excel）。対象のタスクを 1 件ずつ、変える前と後の中身を書く。"""

import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from comken.core.dates import now
from comken.core.table import Table
from comken.runtime import dry_run
from comken.toolbox.excel import Excel

from src.constants import TASK_BODY, TASK_OWNER, TASK_SUBJECT
from src.salesforce import Task

logger = logging.getLogger(__name__)


class Outcome:
    """タスク 1 件をどうしたか。結果のリストの「結果」列。"""

    NOT_YET = "まだ変えていない"
    CHANGED = "変えた"
    REJECTED = "Salesforce に断られた"
    INTERRUPTED = "途中で止まった（変わったか不明）"


@dataclass
class Switch:
    """タスク 1 件の切り替え。"""

    task: Task
    changes: dict[str, Any]  # 書き込む項目と値
    outcome: str = Outcome.NOT_YET
    reason: str = ""


def write_result_list(result: list[Switch], folder: Path) -> None:
    """対象のタスクを全部書く。変える前の件名・本文・所有者も残し、手で元へ戻せるようにする。"""
    # 対象が 0 件なら、空のリストは作らない
    if not result:
        return
    # タスク 1 件を 1 行にする。左がリストの列の名前で、この順に並ぶ
    rows = [
        {
            "タスクID": row.task.task_id,
            "連携キー": row.task.key,
            "工事準備完了日": f"{row.task.ready_date:%Y-%m-%d}",
            "結果": row.outcome,
            "理由": row.reason,
            "前の件名": row.task.subject,
            "後の件名": row.changes[TASK_SUBJECT],
            "前の本文": row.task.body,
            "後の本文": row.changes[TASK_BODY],
            "前の所有者": row.task.owner_id,
            "後の所有者": row.changes[TASK_OWNER],
        }
        for row in result
    ]
    # 前のリストを上書きしないよう、ファイル名に日時を入れる
    path = folder / f"本タスク切替結果_{now():%Y%m%d_%H%M%S}.xlsx"
    # 変える前に中身を確かめるためのリストでもあるので、dry-run でもファイルは書く
    with dry_run(False), Excel(path) as book:
        # 先に sheet() で名前を付ける（write だけだと、空の「Sheet」が前に残る）
        book.sheet("PY_本タスク切替結果").freeze_panes("A2")
        book.write("PY_本タスク切替結果", "PY_T_本タスク切替結果", Table(list(rows[0]), rows))
    logger.info("結果のリストを書きました: %d 件 %s", len(rows), path)
