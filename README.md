# main-task-switch

Salesforce の日程調整依頼タスク（カスタムオブジェクト「タスク2」）のうち、**工事準備完了日が入ったもの**を
本タスクに切り替える（件名・本文・所有者を変える）業務ツールです。

日程調整依頼タスクを作るのは別のツール
[schedule-task-sync](https://github.com/tenniscorecom/schedule-task-sync) です。

## 流れ

1. Salesforce から、次の全部に当てはまるタスクを取る
   - 工事準備完了日が入っている（先の日付でも対象）
   - 件名に「日程調整依頼」がある
   - 件名に「本タスク」が無い（あれば切り替え済み）
2. 件名・本文・所有者を 1 件ずつ書き換える
3. 結果を Excel のリスト（`OUTPUT_FOLDER` の `本タスク切替結果_日時.xlsx`）に書く

| 項目 | 変えた後（今は仮） |
|---|---|
| 件名 | `【本タスク】` + 今の件名（例: 【本タスク】日程調整依頼（回線）） |
| 本文 | 工事の準備が完了しました（工事準備完了日: 2026年12月5日）。工事日の調整をお願いします。 |
| 所有者 | `config.ini` の `OWNER_ID` |

| ファイル | 中身 |
|---|---|
| `src/run.py` | 上の流れとログ |
| `src/salesforce.py` | 対象のタスクを取る（API 名・対象の条件） |
| `src/main_task.py` | 変えた後の件名・本文・所有者 |
| `src/result_list.py` | 結果のリスト（Excel） |

## 件名を直すときの注意

件名には、次の言葉を必ず残します。

| 残す言葉 | 無くなるとどうなるか |
|---|---|
| `日程調整依頼` と、`回線` か `光テレビ` | schedule-task-sync が「タスクがまだ無い」とみなし、**同じ案件のタスクをもう 1 つ作る** |
| `本タスク`（`src/salesforce.py` の `MAIN_MARK`） | 次の実行で、同じタスクをもう一度変えてしまう（人が直した本文も上書きする） |

「本タスク」を別の言葉にするときは、`MAIN_MARK` を直せば件名と対象の条件の両方が変わります。

## 結果のリスト

対象のタスク 1 件につき 1 行です（dry-run でも書く）。変える前の件名・本文・所有者も残すので、
間違えて変えたときは、これを見て元へ戻せます。**今の本文は置き換わる**ので、リストは捨てないでください。

| 結果 | 意味 |
|---|---|
| 変えた | 切り替えた |
| まだ変えていない | dry-run か、前のタスクで通信が切れて止まった |
| Salesforce に断られた | 理由の列を見て直す。ほかのタスクは変わっている |
| 途中で止まった | 通信が切れた。変わっていることもあるので、もう一度動かす（変わっていれば対象から外れる） |

## 設定

`config.ini.example` をコピーして `config.ini` を作ります。

- `[FILES] OUTPUT_FOLDER`: 結果のリストを書くフォルダ
- `[SALESFORCE] OWNER_ID`: 本タスクの所有者にするユーザー（かキュー）の Salesforce の ID

### 社内で直すところ（今は仮の名前）

- `src/salesforce.py` の先頭: API 名。工事準備完了日は `TASK_READY_DATE`（日付型の項目）
- `src/main_task.py`: 件名（`main_subject`）と本文（`main_body`）の文面
- `src/run.py` の先頭: 接続先（`SALESFORCE_SITE`）とサンドボックスか（`SALESFORCE_SANDBOX`、既定は `True`）

### 初めて本番で動かす前に

**工事準備完了日が入っている古いタスクも、全部が対象になります。** もう終わったタスクまで変わらないか、
先に dry-run のリストで件数と中身を確かめてください。外すときは `src/salesforce.py` の SOQL に条件
（状況が完了ではない、工事準備完了日がいつ以降、など）を足します。

## 実行

```powershell
実行.bat
```

**既定は dry-run です。** Salesforce のタスクを変えず、対象をログ（画面と `logs` フォルダ）と結果のリストに出すだけです。
リストの「まだ変えていない」を確かめてから、`main.py` の `IS_DRY_RUN` を `False` にして動かします。

## 検証

```powershell
python -m ruff check .
python -m ruff format --check .
python -m pytest tests
```

`PYTHONPATH` に comken の場所が要ります（`実行.bat` の `PYTHON_LIBRARY` と `.vscode/settings.json`）。
