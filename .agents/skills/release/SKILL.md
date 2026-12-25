---
name: release
description: 依頼されたバージョンへの更新、変更履歴の整理、リリース用パッチの準備に使う。テンプレートへの追従は除く。
---

# リリースを準備する

1. 対象がテンプレート本体か派生先の製品かを確認し、現在版と依頼版、前回からの変更を確認する。不明な版は推測しない。
2. 製品では製品の版だけを更新し、導入元の .template/ は保持する。テンプレート本体では .template/manifest.json と .template/state.json の templateVersion を同じ値にする。sourceCommit は変更しない。
3. テンプレート本体は .template/CHANGELOG.md、製品は製品側の CHANGELOG.md に日付、利用者への影響、必要な移行手順を整理する。未リリースの別件は残す。関連する版の一致とローカル検査を確認する。
4. パッチを求められたら基点と適用結果を検証する。タグ作成、push、GitHub Releases 公開はそれぞれ明示された場合だけ行う。
