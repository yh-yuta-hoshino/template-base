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
| check-verbose | 通常の check で失敗したときの詳細ログ |
| branch-check | 現在の作業ブランチ名の確認（改名なし） |
| pr-checks | 現在のブランチに対応する PR の検査状況 |
| pr-status | GitHub 上の自分に関連する PR の状況 |

`pr-status` と `pr-checks` は GitHub のリモートと、Paseo 実行ユーザーで認証済みの GitHub CLI が必要。認証状態は同じ環境で `gh auth status` を使って確認する。GitHub を使わない場合は両項目を削除してよい。

`template-check` は setup・teardown と scripts 内の単純な呼び出し（例 `sh .paseo/check.sh --verbose`、`python3 .template/scripts/branch_name.py`）について、リポジトリ内の参照先を実行せずに確認する。変数展開やパイプなどを含む複合コマンドは個別に動作を確認する。

## 派生プロジェクトでの変更

- 依存関係の準備は scripts/dependencies.sh、高速な検査は `scripts/test-local.sh`、CI の全体検査は `scripts/test.sh` に追加する。setup は不足する必須ツールを導入する。check は未追跡ファイルの内容やコミット済みの変更も検査しない。
- 言語固有のコマンドは `paseo.json` の `scripts` に追加する。常駐サーバーは `type` を `service` にし、ポートには `$PASEO_PORT` を使う。
- 認証情報、個人用の絶対パス、ホスト設定をコミットしない。Paseo のスクリプトでは .env の複製、ブランチ切り替え、コミット、push、PR 作成を自動化しない。

[公式の worktree とスクリプトの仕様](https://paseo.sh/docs/worktrees)

作業ツリー作成時に setup、ワークスペースのアーカイブ時に teardown を実行する。エージェントの会話が終了するたびに実行されるわけではない。終了処理の範囲は [開発環境](ENVIRONMENT.md) を参照する。

## メタデータ生成とブランチの確認

設定を含むブランチから新しい作業を始める。Paseo のプロジェクト設定で「メタデータ生成」を開き、次の4項目を確認できる。既存の作業名やコミットは書き換えない。

| 生成対象 | 例 |
| --- | --- |
| ワークスペース名 | ログイン処理の修正 |
| ブランチ名 | `fix/login-error` |
| コミットメッセージ | `fix(auth): ログイン失敗時の表示を直す` |
| プルリクエスト | 同形式のタイトルと「変更内容と理由」「確認結果」を含む本文 |

[生成設定](https://paseo.sh/docs/configuration) は各項目の既定スタイルを置き換える。日本語の指定は AI の生成用で、Bot の PR を言語で制限しない。生成結果にはばらつきがあるため、新規作業時は branch-check で確認する。候補だけを確認する例は次のとおり。

```sh
python3 .template/scripts/branch_name.py fix/login-error
```

変更作業の着手時、エージェントは規約違反の作業ブランチが未 push と確認できれば[自動改名する](agents/GIT.md#作業着手時の自動改名)。手動の `branch-check` は名前の検査だけを行う。

初回依頼が調査・計画のみなら `investigate/login-error` のように命名する。branch-check は調査名も受け付ける。後から編集に移る際は [Git 手順](agents/GIT.md) に従い `python3 .template/scripts/branch_name.py --change` で確認し、同じブランチを改名する。変更用ブランチには PR と同じ種別と、小文字の英数字をハイフンで区切った説明を使う。既定ブランチや Bot 専用名はこの手動検査の対象外。一般の check や PR の CI はブランチ名を理由に停止しない。

## 開発コマンドを追加する例

Codex に「$maintain-paseo 開発コマンドを現在の構成に合わせて」と依頼できる。下記は依存導入と高速テストがあり、Vite を使う場合の scripts への追加例。コマンドが存在する項目だけを既存の scripts に統合する。

```json
{
  "dependencies": { "command": "sh .template/scripts/install.sh" },
  "test-local": { "command": "sh .template/scripts/project.sh check --compact" },
  "dev": {
    "type": "service",
    "command": "npm run dev -- --host 127.0.0.1 --port \"$PASEO_PORT\" --strictPort"
  }
}
```

- 依存導入は共通ツールも対象になる。test-local を登録する前に scripts/test-local.sh を用意する。未設定時は互換処理で全体検査に切り替わる。
- dev は手動で起動する。固定ポートを省くと作業ごとに分離できる。上の例はループバック限定。別コンテナからの接続が必要な場合は公開範囲を確認して待受先を決める。
- API を api という service で登録した場合、同じ作業内の別サービスからは `$PASEO_SERVICE_API_URL` を参照できる。TCP の稼働表示に加え、必要な API の応答もテストする。
- Compose を使う場合は起動と終了で同じ作業ツリー固有のプロジェクト名を指定する。共有データを削除しない。終了に既定の60秒を超える場合だけ worktree.teardownTimeoutMs を調整する。終了処理に失敗した場合は残った作業ツリーを確認する。

## ローカルファイルの引き継ぎ

[.worktreeinclude](../../.worktreeinclude) は初期状態ではコメントのみ。必要ならコピー元で Git が無視している非機密のファイルをルート基準で個別指定する。新規作成時の setup 前にコピーされ、後からの変更は同期されない。秘密値や大きな依存ディレクトリを含む広いパターンは避ける。

既存リポジトリへの導入・更新時は、独自の指示やサービスを残し、共有対象が意図せず増えていないことを確認する。template-check は必須項目、単純なシェルファイル参照、サービスの設定を確認する。複合コマンドや独自フックの動作は別途確認する。

## テンプレート更新時の設定反映

この運用では、Paseo がローカルの `main` にある `paseo.json` を読み込むことを前提にする。テンプレートの更新依頼を受けると、エージェントが[更新開始時の同期](agents/UPGRADE.md#更新開始時の-main-同期)を行う。比較だけの依頼や作業ツリー作成時には実行しない。

`main` の作業ツリーに未ステージ・ステージ済み・未追跡の変更がなければ、派生先の `main` が追跡するリモートの `main` を fetch する。ローカル固有のコミットがなく、取得中にも変更がなければ、取得した版に `git pull --ff-only` で早送りする。変更があるときは内容を示し、更新方法を確認する。

同期の対象は依頼時点でリモートの `main` に入っている設定と関連スクリプト。今回の作業ブランチだけにある変更は、リモートの `main` に統合された後の同期で反映される。
