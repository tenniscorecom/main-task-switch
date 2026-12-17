"""main-task-switch のエントリポイント。

既定は dry-run（Salesforce のタスクを変えず、判定をログと結果のリストに出すだけ）。
リストの「まだ変えていない」を確かめてから、本番では ``IS_DRY_RUN`` を False にして動かす。
"""

import logging

from comken import comken_logger, dry_run
from comken.exceptions import ComkenError

from src.run import run

logger = logging.getLogger(__name__)

# 変えたタスクをまとめて元へ戻すのは手間なので、既定は変えずに確かめるだけにする
IS_DRY_RUN = True


def main() -> None:
    with dry_run(IS_DRY_RUN):
        run()


if __name__ == "__main__":
    comken_logger.setup_local_logging()
    try:
        main()
    except ComkenError as error:
        logger.error("処理を中断しました: %s", error)
        raise
    except Exception:
        logger.exception("予期しないエラーが発生しました")
        raise
