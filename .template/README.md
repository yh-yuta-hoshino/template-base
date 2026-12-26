# テンプレートの管理用ファイル

アプリケーションの開発に必要な説明は、リポジトリ直下の README と `docs/` を参照してください。ここには複数のリポジトリで共用する仕組みと、その管理情報を置きます。

| 用途 | 場所 |
| --- | --- |
| 開発者向け | [初期設定](docs/SETUP.md) ・ [環境](docs/ENVIRONMENT.md) ・ [Renovate](docs/RENOVATE.md) ・ [Paseo](docs/PASEO.md) ・ [Codex スキル](docs/SKILLS.md) |
| テンプレート保守 | [管理方針](docs/TEMPLATE.md) ・ [変更履歴](CHANGELOG.md) ・ [管理対象](manifest.json) |
| エージェント向け | [初期化](docs/agents/BOOTSTRAP.md) ・ [導入](docs/agents/ADOPTION.md) ・ [更新](docs/agents/UPGRADE.md) ・ [開発](docs/agents/DEVELOPMENT.md) ・ [Git](docs/agents/GIT.md) |
| 派生先ごとに保持する記録 | [導入元](state.json) ・ [開発状態と引き継ぎ](docs/PROJECT.md) |

## 作業場所

以下のパスはリポジトリのルートを基準にしています。

- 製品の説明、運用手順、製品の履歴は README.md、docs/、CHANGELOG.md に置きます。固有の開発指示は必要に応じて docs/agents/ に追加します。
- 製品のテストと依存準備は scripts/test-local.sh、scripts/test.sh、scripts/dependencies.sh、scripts/requirements.txt を使います。既存の命名と衝突する場合は導入前に内容を確認し、呼び出し先を調整します。
- テンプレート共通の処理は .template/scripts/ にあります。Paseo の設定、GitHub の設定、AGENTS.md、.agents/skills/ は各ツールから参照できる位置に残しています。

## よく使うコマンド

```sh
sh .template/scripts/doctor.sh
sh .template/scripts/setup.sh
sh .paseo/check.sh
sh .template/scripts/cleanup.sh
```

setup は依存関係のインストールを伴います。検査だけを行う場合は doctor を使用してください。

## 旧版からの移行

このテンプレート本体に適用するパッチと、派生先の更新手順は異なります。派生先では製品独自の変更を保持し、次の順で確認してください。

1. 更新先のテンプレートを別のディレクトリに取得し、[更新手順](docs/agents/UPGRADE.md) に従って比較します。比較コマンドは移動候補を表示するだけです。
2. 旧版で管理対象だった共通ファイルだけを移します。製品と混在した文書は内容を分け、製品用の追記を元の場所に残します。旧 docs/PROJECT.md の状態と引き継ぎ内容は .template/docs/PROJECT.md に保持します。既存の docs/ や scripts/ を丸ごと移動・削除しないでください。
3. ルートの CHANGELOG.md にある製品履歴を保持します。旧テンプレート由来と確認できる項目だけを整理し、共通履歴には更新先の .template/CHANGELOG.md を使います。
4. 旧 scripts/test-template.sh と scripts/test-install.sh は以前の管理一覧に含まれません。共通の回帰検査を使う場合は新しい .template/scripts/ から取得し、元のファイルは固有の修正と参照元を確認してから整理します。
5. 外部ジョブ、手元のコマンド、独自の CI やスキルにある旧パスも確認します。旧パスに互換スクリプトは置きません。製品側の scripts/test.sh などは移動不要です。
