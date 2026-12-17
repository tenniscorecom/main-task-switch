"""run() 全体: 対象のタスクの絞り込み、書き換え、結果のリスト。Salesforce は偽物に差し替える。"""

import re
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from comken import Config, dry_run
from comken.exceptions import ComkenError, SalesforceError, SalesforceRequestError
from comken.runtime import is_dry_run
from comken.toolbox.excel import Excel

import src.main_task as main_task_module
import src.run as run_module
from src.result_list import Outcome
from src.run import run
from src.salesforce import (
    TASK_BODY,
    TASK_KEY,
    TASK_OBJECT,
    TASK_OWNER,
    TASK_READY_DATE,
    TASK_SUBJECT,
)

NEW_OWNER = "005000000000001"


class FakeSalesforce:
    """``query_rows`` と ``update`` だけを持つ偽の Salesforce。SOQL に書いた条件だけで絞る。"""

    def __init__(self, tasks: list[dict[str, Any]]) -> None:
        self.tasks = tasks
        self.rejected: set[str] = set()  # 書き換えを断るタスク
        self.disconnected: set[str] = set()  # 書き換えると通信が切れるタスク

    def __enter__(self) -> "FakeSalesforce":
        return self

    def __exit__(self, *args: object) -> None:
        return None

    def query_rows(self, soql: str) -> Iterator[dict[str, Any]]:
        assert f"FROM {TASK_OBJECT}\n" in soql
        select = soql.split("FROM")[0]
        excluded = re.findall(rf"NOT {TASK_SUBJECT} LIKE '%(.+?)%'", soql)
        required = re.findall(rf"AND {TASK_SUBJECT} LIKE '%(.+?)%'", soql)
        for task in self.tasks:
            if f"{TASK_READY_DATE} != null" in soql and not task[TASK_READY_DATE]:
                continue
            subject = task[TASK_SUBJECT]
            if any(word in subject for word in excluded):
                continue
            if not all(word in subject for word in required):
                continue
            # SELECT に書いていない項目は返らない（書き忘れをテストで見つけるため）
            yield {field: value for field, value in task.items() if field in select}

    def update(self, object_name: str, record_id: str, data: dict[str, Any]) -> None:
        # dry-run 中に呼ばれたら、変えずに確かめるという約束が破れている
        assert not is_dry_run()
        assert object_name == TASK_OBJECT
        if record_id in self.rejected:
            raise SalesforceRequestError("PATCH", "/x", 400, "変えられません")
        if record_id in self.disconnected:
            raise SalesforceError("Salesforce に接続できませんでした")
        next(task for task in self.tasks if task["Id"] == record_id).update(data)


def _task(
    task_id: str, subject: str = "日程調整依頼（回線）", ready_date: str = "2026-12-05"
) -> dict[str, Any]:
    return {
        "Id": task_id,
        TASK_KEY: "012345678901",
        TASK_READY_DATE: ready_date,
        TASK_SUBJECT: subject,
        TASK_BODY: "元の本文",
        TASK_OWNER: "前の人",
    }


def _read_list(folder: Path) -> list[dict[str, Any]]:
    (path,) = folder.glob("本タスク切替結果_*.xlsx")
    with Excel(path, read_only=True) as book:
        return list(book.read("PY_本タスク切替結果"))


@pytest.fixture
def setup(tmp_path, monkeypatch):
    """config と Salesforce を差し替え、偽の Salesforce を作る関数を渡す。"""

    def _setup(*tasks: dict[str, Any], owner_id: str = NEW_OWNER) -> FakeSalesforce:
        config_path = tmp_path / "config.ini"
        config_path.write_text(
            f"[FILES]\nOUTPUT_FOLDER = {tmp_path / 'out'}\n",
            encoding="utf-8",
        )
        salesforce = FakeSalesforce(list(tasks))
        for module in (main_task_module, run_module):
            monkeypatch.setattr(module, "OWNER_ID", owner_id)
        monkeypatch.setattr(run_module, "config", Config(config_path))
        monkeypatch.setattr(run_module, "SALESFORCE_SITE", lambda sandbox: salesforce)
        return salesforce

    return _setup


class TestRun:
    def test_changes_subject_body_and_owner(self, setup, tmp_path):
        """件名・本文・所有者を変え、変える前の中身をリストに残す。"""
        salesforce = setup(_task("T1"))

        run()

        (changed,) = salesforce.tasks
        assert changed[TASK_SUBJECT] == "【本タスク】日程調整依頼（回線）"
        assert "2026年12月5日" in changed[TASK_BODY]
        assert changed[TASK_OWNER] == NEW_OWNER
        (row,) = _read_list(tmp_path / "out")
        assert row["結果"] == Outcome.CHANGED
        assert (row["前の件名"], row["前の本文"], row["前の所有者"]) == (
            "日程調整依頼（回線）",
            "元の本文",
            "前の人",
        )
        assert (row["後の件名"], row["後の所有者"]) == (changed[TASK_SUBJECT], NEW_OWNER)

    def test_ignores_other_tasks(self, setup, tmp_path):
        """工事準備完了日が空のタスクと、日程調整依頼ではないタスクは触らない。"""
        salesforce = setup(_task("T1", ready_date=""), _task("T2", subject="請求の確認"))

        assert run() == []

        assert [task[TASK_OWNER] for task in salesforce.tasks] == ["前の人", "前の人"]
        assert not (tmp_path / "out").exists()

    def test_second_run_does_not_change_again(self, setup):
        """切り替えたタスクは、次の実行で対象にならない（人が直した本文を上書きしない）。"""
        setup(_task("T1"))
        assert len(run()) == 1

        assert run() == []

    def test_dry_run_only_writes_list(self, setup, tmp_path):
        salesforce = setup(_task("T1"))

        with dry_run():
            run()

        assert salesforce.tasks == [_task("T1")]
        assert _read_list(tmp_path / "out")[0]["結果"] == Outcome.NOT_YET

    def test_rejected_task_does_not_stop_others(self, setup, tmp_path):
        salesforce = setup(_task("T1"), _task("T2"))
        salesforce.rejected = {"T1"}

        run()

        rows = _read_list(tmp_path / "out")
        assert [row["結果"] for row in rows] == [Outcome.REJECTED, Outcome.CHANGED]
        assert "変えられません" in rows[0]["理由"]

    def test_disconnection_stops_but_writes_list(self, setup, tmp_path):
        """通信が切れたら止まるが、変えたタスクと変えていないタスクはリストで分かる。"""
        salesforce = setup(_task("T1"), _task("T2"), _task("T3"))
        salesforce.disconnected = {"T2"}

        with pytest.raises(SalesforceError):
            run()

        assert [row["結果"] for row in _read_list(tmp_path / "out")] == [
            Outcome.CHANGED,
            Outcome.INTERRUPTED,
            Outcome.NOT_YET,
        ]

    def test_empty_owner_stops(self, setup):
        setup(_task("T1"), owner_id="")

        with pytest.raises(ComkenError, match="OWNER_ID"), dry_run():
            run()
