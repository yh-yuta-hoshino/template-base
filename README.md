# 個人開発用テンプレート

[テンプレート管理](.template/README.md) ・ [Codex スキル一覧と依頼例](.template/docs/SKILLS.md)

GitHub の **Use this template** で新しいリポジトリを作り、そのリポジトリを Paseo などの開発エージェントで開きます。最初に作りたいものを一文で伝えてください。事前のファイル編集は不要です。

> AGENTS.md に従ってこの派生リポジトリを初期化し、最初の機能まで実装してください。CSV の支出を月別に集計する CLI が欲しいです。日付と金額を読み、同じ月の金額を合算して表示してください。

目的が決まっていない場合は「この派生リポジトリの初期化を始めて」と伝えると、必要な情報から確認します。別セッションでは「プロジェクト記録を読んで続きから進めて」と伝えられます。

- [初回の引き渡し手順](.template/docs/SETUP.md)
- [開発環境と必要ツール](.template/docs/ENVIRONMENT.md)
- [Renovate の初期設定](.template/docs/RENOVATE.md)
- [プロジェクト記録](.template/docs/PROJECT.md)
- [エージェント向け指示](AGENTS.md)
- [個人開発の進め方](.github/CONTRIBUTING.md)
- [Paseo での開発](.template/docs/PASEO.md)
- [テンプレートの変更履歴](.template/CHANGELOG.md)
- [セキュリティ対応](.github/SECURITY.md)

## テンプレート本体を保守する

派生先の初期化と区別するため、エージェントには「テンプレートの保守」と伝えます。[プロジェクト記録](.template/docs/PROJECT.md) は未着手のままにします。

- 環境を確認するには `sh .template/scripts/doctor.sh` を実行します。
- 変更後は `sh .paseo/check.sh` で差分と構成を確認します。未着手では製品テストが未設定と表示されます。
- [テンプレートの回帰テスト](.template/docs/TEMPLATE.md#構成検査) は CI が一時リポジトリで実行します。

## 既存のプロジェクトに導入する

対象リポジトリをエージェントで開き、次のように依頼する。対象にまだない手順は取得したテンプレート側から読む。

> https://github.com/yh-yuta-hoshino/template-base.git の指定版（指定がなければ既定ブランチ）を別ディレクトリに取得し、.template/docs/agents/ADOPTION.md に従ってこの既存リポジトリへ統合してください。既存の機能と設定を保持し、導入前後のテスト結果を比較してください。

[エージェント用の導入手順](.template/docs/agents/ADOPTION.md) · [管理方針](.template/docs/TEMPLATE.md)

## 導入後の更新

更新依頼を受けたエージェントは、最初に[ローカル main を同期](.template/docs/agents/UPGRADE.md#更新開始時の-main-同期)します。変更があれば内容を示し、更新方針を確認します。

> .template/state.json の sourceUrl からテンプレートの更新先（指定がなければ既定ブランチ）を別ディレクトリに取得し、更新先の .template/docs/agents/UPGRADE.md に従って変更を統合してください。派生先独自の設定を保持して検証してください。

[エージェント用の更新手順](.template/docs/agents/UPGRADE.md) · [構成検査](.template/docs/TEMPLATE.md)
