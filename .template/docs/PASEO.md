# Paseo での開発

Paseo を実行するホストまたはコンテナに Git、Python 3.9 以上と POSIX 互換の sh を用意する。設定の入口はリポジトリ直下の [paseo.json](../../paseo.json)。リポジトリの .paseo/ は連携用の入口で、ホストの設定ディレクトリ `~/.paseo` とは別に管理する。

## 作業を始める

1. この設定を含むブランチから Paseo で新しい Git worktree を作成する。セットアップの実行を求められたら、対象ブランチの設定とスクリプトを確認してから実行する。
2. [setup.sh](../../.paseo/setup.sh) が共通環境と構成を検査し、一時領域を準備する。既存の作業ツリーでは必要に応じてルートで `sh .paseo/setup.sh` を実行する。
3. Scripts メニューで作業状況を確認する。並行作業ではタスクごとに worktree とブランチを分ける。
4. コミット前に `status` と `check` を実行し、実際の差分とプロジェクト固有のテスト結果も確認する。

| Scripts | 確認できること |
| --- | --- |
| doctor | 必須ツールの検査 |
| setup | 作業環境の再準備 |
| cleanup | 空の専用一時ディレクトリの削除 |
| template-check | テンプレートの必須ファイル、導入記録、Paseo の設定 |
| template-source | テンプレート元の URL |
| project-status | 初期化の進行状態 |
| verify | 初期化の完了条件とローカル検査 |
| status | 現在のブランチ、変更、未追跡ファイル |
| branches | ローカルブランチと取得済みのリモート追跡ブランチ |
| worktrees | 各作業ディレクトリと使用中のブランチ |
| history | 現在の履歴を最大20件 |
| changes | 未ステージ、ステージ済みの順にファイル別の変更量 |
| check | 差分・共通構成・ローカル検査（最初の失敗で停止） |
| pr-status | GitHub 上の自分に関連する PR の状況 |

`pr-status` だけは GitHub のリモートと、Paseo 実行ユーザーで認証済みの GitHub CLI が必要。認証状態は同じ環境で `gh auth status` を使って確認する。GitHub を使わない場合はこの項目を削除してよい。

## 派生プロジェクトでの変更

- 依存関係の準備は scripts/dependencies.sh、高速な検査は `scripts/test-local.sh`、CI の全体検査は `scripts/test.sh` に追加する。setup は不足する必須ツールを導入する。check は未追跡ファイルの内容やコミット済みの変更も検査しない。
- 言語固有のコマンドは `paseo.json` の `scripts` に追加する。常駐サーバーは `type` を `service` にし、ポートには `$PASEO_PORT` を使う。
- 認証情報、個人用の絶対パス、ホスト設定をコミットしない。Paseo のスクリプトでは .env の複製、ブランチ切り替え、コミット、push、PR 作成を自動化しない。

[公式の worktree とスクリプトの仕様](https://paseo.sh/docs/worktrees)

作業ツリー作成時に setup、ワークスペースのアーカイブ時に teardown を実行する。エージェントの会話が終了するたびに実行されるわけではない。終了処理の範囲は [開発環境](ENVIRONMENT.md) を参照する。
