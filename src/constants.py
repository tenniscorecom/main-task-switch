"""社内に合わせて直すところ。名前・文面・場所を変えるときは、このファイルだけを直す。

今の値は仮。上から、よく直す順に並べてある。
タスクの変える項目を増やすときだけは、``src/main_task.py`` の ``build_changes`` に足す。
"""

from pathlib import Path

from comken.core.files import project_dir
from comken.toolbox.salesforce.sites import Solution

# ━━ 1. 動かし方 ━━

# True の間はタスクを変えず、ログと結果のリストに出すだけ。リストを確かめてから False にする
IS_DRY_RUN = True
# 接続する組織。本番の組織で動かすとき SALESFORCE_SANDBOX を False にする
SALESFORCE_SITE = Solution
SALESFORCE_SANDBOX = True
# 結果のリスト（Excel）を書くフォルダ（無ければ作る）。書き方の例: Path(r"C:\作業\結果")
OUTPUT_FOLDER: Path = project_dir() / "output"

# ━━ 2. 対象のタスクの見分け方 ━━

# 件名にこの言葉があるタスクだけを見る（schedule-task-sync が作るタスクの件名に入っている）
SCHEDULE_SUBJECT = "日程調整依頼"
# 本タスクに切り替えた印。件名にこの言葉があるタスクは、もう触らない
MAIN_MARK = "本タスク"

# ━━ 3. 本タスクの中身 ━━

# 所有者にするユーザー（かキュー）の Salesforce の ID。空のままだと動かずに止まる
OWNER_ID = ""
# 今の件名の前に付ける言葉（例: 【本タスク】日程調整依頼（回線））。{MAIN_MARK} は残す
# （無いと、次の実行で同じタスクをもう一度変えてしまう）
SUBJECT_PREFIX = f"【{MAIN_MARK}】"
# 本文。{ready_date} には工事準備完了日（例: 2026年12月5日）が入る。今の本文は置き換える
MAIN_BODY = "工事の準備が完了しました（工事準備完了日: {ready_date}）。工事日の調整をお願いします。"

# ━━ 4. Salesforce の API 名 ━━

TASK_OBJECT = "Task2__c"
TASK_SUBJECT = "Subject__c"
TASK_BODY = "Body__c"
TASK_OWNER = "OwnerId"
TASK_KEY = "LinkKey__c"  # 連携キー。リストでどの案件か分かるように出すだけ
# 工事準備完了日（日付型）。タスク2 の項目でなければ、参照先からたどる名前にする
# （例: コンタクトにあるなら Contact__r.ReadyDate__c）
TASK_READY_DATE = "ReadyDate__c"
