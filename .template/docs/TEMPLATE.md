# テンプレートの管理

[管理対象一覧](../manifest.json) の版はテンプレートのリリース単位で更新する。同じ版でも比較の基点は Git のコミット ID とする。アプリケーションのバージョンや [開発状態](PROJECT.md) とは独立して扱う。

| 方針 | 導入と更新 |
| --- | --- |
| merge | 必須。既存の設定や機能を残して統合する。 |
| optional | 利用していなければ省略できる。導入済みなら差分を確認する。 |
| local | 派生先が管理する。既存内容を優先し、欠けていれば派生先の内容で作成する。 |

導入・更新の比較では、テンプレート元の各コミットから一覧にあるファイルを一括取得する。配布元では optional も通常ファイルとしてコミットする。欠落やリンクがあれば比較を中止する。

一覧外のファイルは自動移行しない。特にアプリケーション本体と固有のテストは派生先で管理する。新しい管理対象を追加するときは一覧も更新する。

[導入記録](../state.json) の installationMode は新規なら bootstrap、既存への導入なら adoption。更新後も元の導入方法を維持する。sourceCommit はテンプレート元の完全なコミット ID。GitHub でコピーした派生先の初回コミットとは区別する。テンプレート本体と出典未確定の新規コピーは null とし、推測で埋めない。認証情報やホスト固有のパスは記録しない。

## 構成検査

Python 3.9 以上を用意する。ルートで `sh .template/scripts/template-check.sh` を実行すると、管理一覧にある必須ファイルの存在、導入記録の版・形式、状態行、Paseo の主要項目を確認する。Paseo の template-check、check と GitHub Actions からも実行できる。構成の検査だけでは、設定内容の同等性や製品の動作は保証できない。テストは別途 verify で実行する。

テンプレート本体の保守時は、変更をコミットした検証用コピーで `sh .template/scripts/test-template.sh` を実行する。Git、Python 3.9 以上、GNU sed を使い、一時リポジトリで導入・更新、プロジェクト記録、Paseo の設定、テストの選択、CI の件名検査を確認する。OS 依存の導入は [test-install.sh](../scripts/test-install.sh) で模擬検証する。派生先での製品テストには含めない。

## テンプレート元の URL

配布前にテンプレート本体の `.template/state.json` で `sourceUrl` を一度設定してコミットする。例は `https://github.com/OWNER/REPO.git`、`git@github.com:OWNER/REPO.git`、`ssh://git@host:2222/owner/repo.git`。派生先からも見えるため、非公開の組織名やホスト名を公開できない場合は null のままにする。トークン、パスワード、クエリ、フラグメントは含めない。

`python3 .template/scripts/template.py source-url` は設定済みの URL だけを出力する。未設定では非ゼロで終了する。旧版で項目がない場合も未設定として扱い、通常の構成検査は警告だけで継続する。URL は取得先を示し、sourceCommit は三者比較の基点を示す。URL を設定しても基点は変わらない。

## 文書の配置

[配置と用途](../README.md) を参照してください。共通文書は .template/docs/、共通の作業指示は .template/docs/agents/ にまとめています。派生先で持つ管理記録は更新で置き換えません。
