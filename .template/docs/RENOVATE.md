# Renovate の初期設定

初めてなら、対象リポジトリごとに有効期限付きの Fine-grained personal access token（PAT）を発行し、同じリポジトリの Actions に登録します。テンプレートからファイルをコピーしても Secret は引き継がれません。

## 何が実行されるか

[Renovate](../../.github/workflows/renovate.yml) は毎日 18:17 UTC（翌日 03:17 日本時間）に起動予定です。依存ファイルを検出し、対応するパッケージの新しい版を調べ、更新ブランチと Pull Request（PR）を作って手作業での確認を減らします。設定導入用の PR は作らず、個別の Renovate 設定がなくても動きます。派生先の設定があれば対象や PR 作成条件も確認してください。

GitHub Actions の参照更新は [Dependabot](../../.github/dependabot.yml) が毎週担当します。Renovate は github-actions マネージャーを無効にしています。監視範囲を変える際は重複を確認してください。

ワークフローは permissions: {} で組み込みの GITHUB_TOKEN に書き込み権限を付けず、Action の token 入力に `secrets.RENOVATE_TOKEN` を渡します。リポジトリを読み、変更を push して PR を開ける認証情報が必要です。

## 1. PAT を作る

1. 対象に書き込みできる GitHub アカウントでログインします。右上のプロフィール画像 → Settings → Developer settings → Personal access tokens → Fine-grained tokens → Generate new token を開きます。[発行画面へ直接移動](https://github.com/settings/personal-access-tokens/new)もできます。求められたら再認証します。
2. Token name に `renovate-example-api` など用途と対象が分かる名前を入力します。Expiration は更新できる短い期間（例として 90 日）を選び、組織の上限に従います。失効前の更新日をカレンダーに登録します。
3. Resource owner は GitHub の URL の OWNER/repo の OWNER です。自分の所有なら自分、組織所有なら所属する Organization を選びます。組織が出ない場合は所属と PAT 利用ポリシーを管理者に確認します。外部コラボレーターには制約があります。発行者自身の権限を超える操作はできません。
4. 以下の Repository access と Permissions を設定してから Generate token を押します。表示された値をその場で安全にコピーし、次節の Secret に登録します。再表示できません。組織で承認が必要なら管理者に申請の承認を依頼します。Pending の間は公開情報の読み取りに限られます。

### Repository access を選ぶ

| 選択肢 | 範囲と利点 | 注意点 |
| --- | --- | --- |
| Public repositories (read-only) | 公開情報の調査用で書き込みリスクが低い | 公開リポジトリでも更新を push できないため使用不可 |
| Only select repositories | Select repositories で名前を検索して選択。複数なら繰り返して選択一覧を確認。被害を限定できるため推奨 | 対象追加時に PAT の編集が必要 |
| All repositories | 選んだ所有者の現在と将来の全リポジトリを対象にでき、追加作業が少ない | 将来の非公開リポジトリにも権限が及び得る。全件を同じ信頼範囲で管理できる場合に限定 |

公開リポジトリの読み取りは選択外にも及びます。書き込み対象を個人と組織、または複数組織にまたがって指定できません。所有者ごとに PAT を分けます。

### Permissions を設定する

Add permissions から下表の名前を検索して追加し、アクセスレベルを選びます。[Renovate の Fine-grained token 必須一覧](https://docs.renovatebot.com/modules/platform/github/#running-using-a-fine-grained-token) は GitHub App 用の一覧と異なります。公式列は PAT の指定、本構成列は実際に必要になる操作です。条件付きの項目も公式一覧には含まれ、省略した構成で全機能の動作は保証されません。

| 区分 | 権限 | 公式の指定 | 本構成での用途 |
| --- | --- | --- | --- |
| Repository permissions | Contents | Read and write | 必須。依存ファイルの取得と更新ブランチへの push |
| Repository permissions | Pull requests | Read and write | 必須。PR の検索・作成・更新 |
| Repository permissions | Commit statuses | Read and write | 公式必須。コミットの状態確認とステータスの設定 |
| Repository permissions | Issues | Read and write | 公式必須。Dependency Dashboard などの Issue の作成・更新 |
| Repository permissions | Dependabot alerts | Read-only | 公式必須。脆弱性アラートの参照。Actions の定期更新とは独立 |
| Repository permissions | Metadata | Read-only（自動） | 必須。GitHub が付与する基本情報の参照権限 |
| Repository permissions | Workflows | Read and write | 条件付き。ワークフローファイル自体を変更するとき |
| Organization permissions | Members | Read-only | 組織所有時に公式指定。組織メンバーの照会に使用。個人所有では不要 |
| Account permissions | 追加なし | 指定なし | 不要。個人アカウントの設定変更は行わない |

通常の依存ファイルだけを更新する場合は Workflows を付けずに開始できます。Actions 上での実行自体には不要です。別のマネージャーや独自ルールが .github/workflows/ 内を書き換える場合は、更新を許可するか確認してから追加します。ワークフローを書き換えられると Secret を扱う処理まで変更できるためです。Actions や Administration など表にない権限は追加しません。

根拠は GitHub の [PAT の作成と制限](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/managing-your-personal-access-tokens)、[API 別の権限](https://docs.github.com/en/rest/authentication/permissions-required-for-fine-grained-personal-access-tokens)、[ファイル更新権限](https://docs.github.com/en/rest/repos/contents#create-or-update-file-contents)、Renovate の[脆弱性アラート設定](https://docs.renovatebot.com/configuration-options/#vulnerabilityalerts)です。

## 2. GitHub Actions に登録する

登録名は必ず `RENOVATE_TOKEN` です。Variables には保存しません。

- **Repository secrets**（標準）。個人の example/api でも組織の team/api でも、対象リポジトリの Settings → Secrets and variables → Actions → Secrets → New repository secret を開きます。Name に登録名、Secret に PAT の値だけを貼り付け、Add secret を押して一覧で名前を確認します。
- **Organization secrets**（組織で共有）。Organization の管理者が組織の Settings → Secrets and variables → Actions → New organization secret を開きます。Name と Secret を同様に入力し、Repository access で Selected repositories を選び、選択画面で team/api と team/web などを指定して保存し、Add secret を押します。全件（All repositories）や非公開のみ（Private repositories）にも配布できますが、将来条件に合うものにも渡ります。GitHub Free の組織では非公開リポジトリから組織 Secret を利用できないため、個別登録します。同名の Repository secret があるとそちらが優先されます。
- **Environment secrets** は Settings → Environments で指定した環境を使うジョブ向けです。現行ジョブには environment 指定がないため、ここだけに登録しても届きません。

画面が見えない場合はリポジトリまたは組織の管理者に登録を依頼してください。[GitHub の Secrets 操作手順](https://docs.github.com/en/actions/how-tos/write-workflows/choose-what-workflows-do/use-secrets)

## 3. 複数リポジトリに展開する場合

| 方式 | 新規リポジトリを追加するとき | 管理コストと漏洩時の影響 |
| --- | --- | --- |
| 個別 PAT と個別 Secret | 新しい PAT で手順 1、2 を繰り返す | 更新作業は多いが書き込み被害は原則 1 件。管理者や機密性が異なる場合に推奨 |
| 共有 PAT と個別 Secret | PAT の対象に追加し、同じ値を新しいリポジトリにも登録 | 個人所有など少数の信頼できる対象向け。交換時は全登録先を更新。漏洩すると PAT 全対象に影響 |
| 共有 PAT と組織 Secret | PAT の対象と組織 Secret の配布先の両方に追加 | 同じ管理体制の組織向け。交換は一か所。どの配布先から漏れても PAT 全対象に影響 |

全件指定なら該当する側の追加操作は不要です。各リポジトリにワークフローがあり Actions が有効か確認し、個別に手動実行します。共有値を安全に保管していない場合、既存 Secret から取り出せないため、新規発行か共有分の交換が必要です。

`RENOVATE_REPOSITORIES` は `github.repository`（実行元の OWNER/repo）だけを今回の処理対象にします。PAT の権限は縮小されません。組織 Secret の配布先を絞っても、値を取得した人は PAT が許す他のリポジトリにもアクセスできます。

## 4. 動作確認と切り分け

書き込み権限のある人が、既定ブランチにワークフローがあることを確認し、対象の Actions → Renovate → Run workflow → Branch で信頼できる既定ブランチを選び、Run workflow を押します。[手動実行の条件](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/manually-run-a-workflow)

実行履歴から今回の実行 → renovate →「依存関係の更新を確認」を開きます。緑の Success に加えて、ログで対象名、依存関係の検出結果、処理完了と警告の有無を確認します。Pull requests で更新内容を確認します。対象や新版がなければ新しい更新 PR がなくても正常です。その場合、書き込み権限までは確認できません。

| 症状 | 確認と対応 |
| --- | --- |
| Run workflow がない | Actions の有効化、既定ブランチの renovate.yml、実行者の書き込み権限を確認 |
| token が空、未設定 | Secret 名、登録階層、組織の配布先とプランを確認して再登録 |
| 401、Bad credentials | 発行画面の一覧で期限・削除の有無を確認し、新しい値に交換。同名の古い個別 Secret も確認 |
| 403、対象が 404、push や PR 作成に失敗 | Resource owner、選択リポジトリ、発行者の権限、失敗した操作の Permissions、ブランチ保護を確認。組織で Pending なら承認後に再実行 |
| 成功しても想定した PR がない | 対応する依存ファイル、除外ルール、既存 PR、派生先の設定、ログの警告を確認。Actions の更新は Dependabot 側を確認 |

## 5. 交換と失効

値を含めずに担当者、期限、対象、登録先を記録します。期限前に新しい PAT を別名で作成し、必要な承認を受けます。各登録先の同名 Secret を編集して Update secret で差し替え、全対象で新しく手動実行します。確認後、[Fine-grained tokens 一覧](https://github.com/settings/personal-access-tokens) で旧 PAT の Delete を選び、確認して失効させます。Secret の削除だけでは PAT は失効しません。

漏洩が疑われる場合は直ちに旧 PAT を失効させ、全対象の変更履歴と Actions の実行履歴を調査してから再発行します。値はコード、設定ファイル、コミット、ログ、チャット、画面共有に出さず、確認のための出力もしません。共有時は全配布先のワークフロー変更権限を定期的に見直し、不要な対象を PAT と Secret の両方から外します。
