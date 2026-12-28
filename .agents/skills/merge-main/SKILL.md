---
name: merge-main
description: 現在の作業ブランチに最新の origin/main をマージし、競合を解消するときに使う。リベースや PR のマージは対象外。
---

# 作業ブランチに main を取り込む

1. [Git 規約](../../../.template/docs/agents/GIT.md) に従う。マージの明示依頼がある場合だけ実行する。push は別途指示が必要。調査のみなら読み取りに留める。
2. `git status` と `git status -sb --untracked-files=all` でブランチ、HEAD の ID、既存差分と進行中の操作を確認する。main、既定ブランチ、detached HEAD、未コミット変更や進行中の操作がある場合は開始しない。勝手に退避・破棄・中断しない。
3. `git fetch origin refs/heads/main:refs/remotes/origin/main` が失敗したら止める。取得した `git rev-parse refs/remotes/origin/main` の ID を控える。既に HEAD の祖先なら変更不要と報告する。
4. 作業ブランチと HEAD、変更なしの状態を再確認し、`git merge --no-autostash --no-commit origin/main` を実行する。早送りでは HEAD が移動するため追加コミットは不要。失敗時は MERGE_HEAD が取得した ID と一致し、競合がある場合だけ解消に進む。
5. `git diff --name-only --diff-filter=U` と `git ls-files -u` で競合を特定する。各パスの共通祖先・作業側・main 側（存在する :1:、:2:、:3:）と関連テスト、呼び出し元を比較する。両側の意図を保ち、削除・改名も参照先まで整合させる。一括で片側を採用しない。判断できない仕様は未解決のまま選択肢を示す。解消したパスだけ git add または git rm で記録する。
6. 未解決エントリがなく、意図しない変更や競合マーカーが残っていないことを確認する。早送りなら元の HEAD からの差分、それ以外はステージ差分をレビューし、git diff の --check も同じ範囲で実行する。[開発・検証](../../../.template/docs/agents/DEVELOPMENT.md) に沿って必須検査と統合箇所のテストを行う。失敗時は原因と現在の状態を報告し、履歴を巻き戻さない。
7. 検証合格後、早送り以外で、今回開始したマージのブランチ・元の HEAD・MERGE_HEAD・確認済み差分が想定どおりなら、明示依頼されたマージを `git commit --no-edit` で完了する。通常の変更コミットは作らない。取得した ID が HEAD の祖先であることを git merge-base --is-ancestor で確認し、git status -sb、取り込み結果、競合ごとの判断、検証結果と残作業を報告する。
