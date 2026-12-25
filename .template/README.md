# テンプレートの管理用ファイル

アプリケーションの開発に必要な説明は、リポジトリ直下の README と `docs/` を参照してください。ここには複数のリポジトリで共用する仕組みと、その管理情報を置きます。

| 用途 | 場所 |
| --- | --- |
| 開発者向け | [初期設定](docs/SETUP.md) ・ [環境](docs/ENVIRONMENT.md) ・ [Paseo](docs/PASEO.md) ・ [Codex スキル](docs/SKILLS.md) |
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
