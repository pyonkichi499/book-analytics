# セットアップガイド

book-analytics を実環境で動かすために必要な外部サービス設定。

## 1. Python 環境

```bash
# Rye が未インストールなら
curl -sSf https://rye.astral.sh/get | bash

# プロジェクトセットアップ
cd book-analytics
rye sync
```

## 2. 読書メーターのユーザーID確認

1. https://bookmeter.com にログイン
2. 右上のアイコン → マイページ
3. URL `https://bookmeter.com/users/{USER_ID}` の `{USER_ID}` 部分(数字)を控える

(認証情報は不要です。本ツールは公開 JSON API のみ利用します)

## 3. Google Cloud Project + Sheets API

### 3.1 プロジェクト作成

1. https://console.cloud.google.com にアクセス
2. 上部のプロジェクト選択 → 「新しいプロジェクト」
3. プロジェクト名: `book-analytics`(任意)、作成

### 3.2 API有効化

1. 左メニュー → 「APIとサービス」 → 「ライブラリ」
2. 以下2つを検索して有効化:
   - **Google Sheets API**
   - **Google Drive API**

### 3.3 認証方式を選択

**A. サービスアカウント方式**(CI/CD 向け、ヘッドレス):

1. 左メニュー → 「APIとサービス」 → 「認証情報」
2. 「+ 認証情報を作成」 → 「サービスアカウント」
3. 名前: `book-analytics-bot`(任意)
4. 役割: 不要(スキップ)→ 「完了」
5. 作成したサービスアカウントをクリック → 「キー」タブ → 「鍵を追加」 → 「JSON」
6. ダウンロードされた JSON を `credentials/service_account.json` に保存
   - ⚠️ **このファイルは .gitignore 対象。絶対にコミットしない**
7. (§4 で)対象スプレッドシートに SA email を**編集権限で共有**

**B. OAuth ユーザー方式**(ローカル個人利用向け、初回ブラウザ認証):

1. 左メニュー → 「APIとサービス」 → 「OAuth 同意画面」
   - ユーザータイプ: 外部
   - アプリ名: `book-analytics`(任意)
   - サポートメール / デベロッパー連絡先: 自分のメール
   - スコープ追加: `.../auth/spreadsheets` と `.../auth/drive.file`
   - **テストユーザー**に自分のメールを追加
2. 左メニュー → 「認証情報」 → 「+ 認証情報を作成」 → 「OAuth クライアント ID」
3. アプリケーションの種類: **デスクトップアプリ**
4. 名前: `book-analytics-cli`(任意)→ 「作成」
5. ダウンロードした JSON を `credentials/oauth_client.json` に保存
   - ⚠️ **このファイルも .gitignore 対象**
6. SA と違い、自分のアカウントの Sheets ならそのまま書ける(共有設定不要)
7. 初回 upload 実行時にブラウザが開き Google ログイン → 承認 → `credentials/authorized_user.json` にトークンキャッシュ
8. 2回目以降は無認証で実行可能(refresh token で自動更新)

## 4. Google Sheets テンプレ作成

詳細は [sheets_template.md](sheets_template.md) 参照。要約:

1. https://sheets.google.com で新規スプレッドシート作成
2. 名前を `book-analytics-records` に
3. シート名を `Sheet1` → `books` にリネーム
4. 1行目に [data_model.md](data_model.md) 準拠の13列ヘッダを貼り付け
5. **(SA 方式の場合のみ)サービスアカウント email を編集権限で共有**
   - これを忘れると CLI から書き込めない
   - OAuth 方式の場合は自分のアカウントなので共有設定不要

## 5. 環境変数設定

```bash
cp .env.example .env
# エディタで .env を編集して値を埋める
```

主要変数:
- `BOOKMETER_USER_ID`: 手順 2 の数字
- `SHEETS_SPREADSHEET_NAME`: `book-analytics-records`
- 認証(以下のどちらか1つだけ設定):
  - `GOOGLE_APPLICATION_CREDENTIALS`: `credentials/service_account.json`(SA 方式)
  - `OAUTH_CLIENT_SECRET`: `credentials/oauth_client.json`(OAuth 方式)

## 6. 動作確認

```bash
# 1. JSON API + OpenBD で全件取得(books.json が生成される)
rye run book-analytics scrape --user-id YOUR_USER_ID --output books.json

# 2-A. Sheets へアップロード(SA 方式)
rye run book-analytics upload \
  --spreadsheet book-analytics-records \
  --credentials credentials/service_account.json \
  --input books.json

# 2-B. Sheets へアップロード(OAuth 方式、初回はブラウザ認証)
rye run book-analytics upload \
  --spreadsheet book-analytics-records \
  --oauth-client credentials/oauth_client.json \
  --input books.json
```

想定実行時間: 約 30 秒(books/read.json 9 ページ + reviews.json 17 ページ + OpenBD 1 リクエスト)

## 7. Data Studio 接続

[dashboard_design.md](dashboard_design.md) 参照。

## トラブルシューティング

### スクレイピングで 0 件 / 取得失敗

- bookmeter の JSON API URL が変更された可能性。`src/book_analytics/scraper.py` の `BASE_URL` とパスを確認
- ブラウザで `https://bookmeter.com/users/YOUR_USER_ID/books/read.json` に直接アクセスして JSON が返るか確認

### Sheets書き込みで権限エラー

- スプレッドシートをサービスアカウント email に**編集権限**で共有しているか確認
- Sheets API / Drive API が有効化されているか確認(手順 3.2)
- サービスアカウント JSON のプロジェクトと API 有効化したプロジェクトが同じか確認

### OpenBD で書誌情報が取れない

- 古い本や同人誌は OpenBD に登録がない場合あり → `publisher` / `published_year` が NULL になるだけ、エラーではない
- `--no-openbd` でスキップして書誌補完なしで動かす選択肢もあり

### CI(GitLab) で実行したい

[§8 GitLab CI で定期同期(WIF 推奨)](#8-gitlab-ci-で定期同期wif-推奨) 参照。

---

## 8. GitLab CI で定期同期(WIF 推奨)

長期秘密(SA 鍵 JSON)を GitLab に置かない方式。GitLab が発行する OIDC JWT を GCP の Workload Identity Federation で交換 → SA を impersonate して Sheets 書込。

### 8.1 GCP 側設定(初回のみ)

> 以降のコマンドはシェル環境変数を前提に書いてある。先に §8.1.0 を実行してから順に進めること(同じターミナルセッション内で実行)。

#### 8.1.0 環境変数の設定(以降のコマンドで使い回し)

```bash
# === 必須: 自分の環境に合わせて編集 ===
export GCP_PROJECT_ID="my-proj-1234"        # GCP プロジェクト ID
export GITLAB_PROJECT_ID="12345678"         # GitLab Project の Settings → General → Project ID

# === 派生: 通常は触らない ===
export GCP_PROJECT_NUMBER=$(gcloud projects describe "$GCP_PROJECT_ID" --format='value(projectNumber)')
export WIF_POOL_ID="gitlab-pool"
export WIF_PROVIDER_ID="gitlab"
export WIF_SA_NAME="book-analytics-to-sheets"
export SA_EMAIL="${WIF_SA_NAME}@${GCP_PROJECT_ID}.iam.gserviceaccount.com"

# === 確認(値が全部埋まっていればOK)===
cat <<EOF
GCP_PROJECT_ID     = $GCP_PROJECT_ID
GCP_PROJECT_NUMBER = $GCP_PROJECT_NUMBER
GITLAB_PROJECT_ID  = $GITLAB_PROJECT_ID
WIF_POOL_ID        = $WIF_POOL_ID
WIF_PROVIDER_ID    = $WIF_PROVIDER_ID
WIF_SA_NAME        = $WIF_SA_NAME
SA_EMAIL           = $SA_EMAIL
EOF
```

`gcloud config set project "$GCP_PROJECT_ID"` を最初に1回流しておくと以後 `--project` 省略可。

#### 8.1.1 必要な API の有効化

データ書込用 2つ(§3.2 の GUI 操作と同等)+ WIF 関連 2つ:

```bash
gcloud services enable \
    sheets.googleapis.com \
    drive.googleapis.com \
    iamcredentials.googleapis.com \
    sts.googleapis.com \
    --project="$GCP_PROJECT_ID"
```

| API | 用途 |
|---|---|
| `sheets.googleapis.com` | Sheets 読み書き |
| `drive.googleapis.com` | ファイル検索(`client.open(name)` 用) |
| `iamcredentials.googleapis.com` | SA impersonation(WIF の `:generateAccessToken`) |
| `sts.googleapis.com` | WIF の OIDC JWT → GCP token 交換 |

#### 8.1.2 Service Account 作成

```bash
gcloud iam service-accounts create "$WIF_SA_NAME" \
    --project="$GCP_PROJECT_ID" \
    --display-name="book-analytics CI bot"
```

鍵 JSON は**生成不要**(WIF では鍵レス)。

#### 8.1.3 Workload Identity Pool 作成

```bash
gcloud iam workload-identity-pools create "$WIF_POOL_ID" \
    --project="$GCP_PROJECT_ID" \
    --location=global \
    --display-name="GitLab CI Pool"
```

#### 8.1.4 OIDC Provider 作成

```bash
gcloud iam workload-identity-pools providers create-oidc "$WIF_PROVIDER_ID" \
    --project="$GCP_PROJECT_ID" \
    --location=global \
    --workload-identity-pool="$WIF_POOL_ID" \
    --display-name="GitLab.com OIDC" \
    --issuer-uri="https://gitlab.com" \
    --attribute-mapping="google.subject=assertion.sub,attribute.project_id=assertion.project_id,attribute.ref=assertion.ref,attribute.ref_type=assertion.ref_type" \
    --attribute-condition="assertion.project_id=='${GITLAB_PROJECT_ID}' && assertion.ref_type=='branch' && assertion.ref=='main'"
```

#### 8.1.5 SA に impersonate 権限を付与

```bash
gcloud iam service-accounts add-iam-policy-binding "$SA_EMAIL" \
    --project="$GCP_PROJECT_ID" \
    --role=roles/iam.workloadIdentityUser \
    --member="principalSet://iam.googleapis.com/projects/${GCP_PROJECT_NUMBER}/locations/global/workloadIdentityPools/${WIF_POOL_ID}/attribute.project_id/${GITLAB_PROJECT_ID}"
```

#### 8.1.6 Sheets に SA email を共有

§4 と同じく、対象スプシに以下の SA email を**編集権限**で共有。WIF でも結局 SA を経由するので必須。

```bash
echo "Sheets で共有する email: $SA_EMAIL"
```

### 8.2 GitLab 側設定

> 前提: GitLab 15.7 以降(`id_tokens` 機能)。gitlab.com なら自動で満たす。

#### 8.2.1 事前準備: GitLab に登録する値を確認

§8.1.0 で設定したシェル変数からそのまま読める:

```bash
cat <<EOF
=== GitLab Project Variables (Settings → CI/CD → Variables) に登録 ===
BOOKMETER_USER_ID         = (読書メーターのユーザーID 例 1383338)
SHEETS_SPREADSHEET_NAME   = (§4 で作成した Sheets ファイル名 例 book-analytics-records)
GCP_PROJECT_ID            = $GCP_PROJECT_ID
GCP_PROJECT_NUMBER        = $GCP_PROJECT_NUMBER
EOF
```

`WIF_AUDIENCE`(OIDC token の audience)と `WIF_SERVICE_ACCOUNT`(impersonate 先 SA email)は
**`.gitlab-ci.yml` 側で `${GCP_PROJECT_ID}` / `${GCP_PROJECT_NUMBER}` 等から自動構築する** ため、
あなたが手で組み立てる必要はない。

#### 8.2.2 Project Variables 登録

以下4つを登録する。**A. GUI** または **B. glab CLI** のどちらか。

##### 登録する値

| Key | Value 例 | Type | Protected | Masked | Expanded |
|---|---|---|---|---|---|
| `BOOKMETER_USER_ID` | `1383338` | Variable | Off | Off | On |
| `SHEETS_SPREADSHEET_NAME` | `book-analytics-records` | Variable | Off | Off | On |
| `GCP_PROJECT_ID` | `my-proj-1234` | Variable | Off | Off | On |
| `GCP_PROJECT_NUMBER` | `123456789012` | Variable | Off | Off | On |

備考:
- **Protected** を On にすると Protected branch(main など)のジョブからしか参照できなくなる。安全側に倒したいなら On
- **Masked** はログ伏字化だが、値の形式制約(改行/空白不可、最低 8 文字、Base64 文字)に引っかかる場合 Off で OK。これらは秘密ではない識別子なので Masked 必須ではない
- **Expanded** は `$VAR` 展開を許可する設定、デフォ On で OK

##### A. GitLab GUI で登録

1. GitLab で対象プロジェクトを開く
2. 左サイドバー: **Settings → CI/CD**
3. **Variables** セクションを展開 → **Add variable** を 4回繰り返し、上表通り入力

##### B. glab CLI で登録(推奨、コピペで一発)

前提: `glab auth login` 済み、プロジェクトのワーキングディレクトリで実行。

```bash
# §8.1.0 の env vars に加えて、これら2つも export
export BOOKMETER_USER_ID="1383338"
export SHEETS_SPREADSHEET_NAME="book-analytics-records"

# upsert ヘルパ(set は既存だとエラーなので delete してから set)
upsert() {
  glab variable delete "$1" 2>/dev/null || true
  glab variable set "$1" "$2"
}

upsert BOOKMETER_USER_ID       "$BOOKMETER_USER_ID"
upsert SHEETS_SPREADSHEET_NAME "$SHEETS_SPREADSHEET_NAME"
upsert GCP_PROJECT_ID          "$GCP_PROJECT_ID"
upsert GCP_PROJECT_NUMBER      "$GCP_PROJECT_NUMBER"

# 確認
glab variable list
```

Protected branch (main 限定) で動かしたい場合は `glab variable set --protect` を使う。

##### 既定とは別の WIF 名を使う場合(任意)

`.gitlab-ci.yml` の `sync_bookmeter.variables` で以下を固定値として持っている:

| 変数 | 既定 |
|---|---|
| `WIF_POOL_ID` | `gitlab-pool` |
| `WIF_PROVIDER_ID` | `gitlab` |
| `WIF_SA_NAME` | `book-analytics-bot` |

別の名前で WIF を作った場合、これらと同名の Project Variable を追加すれば上書きできる(GitLab の変数優先順は Project > Job)。
あるいは `.gitlab-ci.yml` を編集してデフォルト値を変えても OK。

#### 8.2.3 .gitlab-ci.yml の確認

リポジトリの `.gitlab-ci.yml` に既に `sync_bookmeter` ジョブを定義済み。
push されてれば次のパイプライン以降で自動認識。

```bash
# まだ push してなければ
git push origin main
```

push 後、Project → Pipelines に最新パイプラインが現れる。lint / test ステージは通常通り走るが、**sync_bookmeter は `rules` で schedule / web 起動のみ** に限定してあるので、push 単体では走らない。

#### 8.2.4 手動実行で動作確認

1. 左サイドバー: **Build → Pipelines**
2. 右上 **Run pipeline**
3. **Run for branch**: `main`
4. Variables: 何も追加せず空のまま(Project Variables が読まれる)
5. **Run pipeline** クリック
6. 新規パイプラインが起動 → `sync_bookmeter` ジョブをクリック
7. ログを確認(成功時の出力例):
   ```
   $ source .venv/bin/activate
   $ echo "$GCP_ID_TOKEN" > /tmp/oidc.jwt
   $ cat > /tmp/cred_config.json <<EOF ...
   $ book-analytics scrape --user-id "$BOOKMETER_USER_ID" --interval 1.0 --output /tmp/books.json
   books/read.json: 164 冊取得
   reviews.json: 163 感想取得
   OpenBD: 150 件補完
   取得 164 件を /tmp/books.json に保存しました
   $ book-analytics upload --spreadsheet "$SHEETS_SPREADSHEET_NAME" --credentials /tmp/cred_config.json --input /tmp/books.json
   Authenticating via credentials file: /tmp/cred_config.json
   追加: N 件 (重複スキップ済)
   Job succeeded
   ```
8. Sheets を開いて新規行が追加されているか確認

#### 8.2.5 定期実行スケジュール設定

1. 左サイドバー: **Build → Pipeline schedules**
2. **New schedule**
3. 設定項目:
   - **Description**: `Weekly Bookmeter Sync`
   - **Interval Pattern**: `0 9 * * MON`(毎週月曜 09:00)
     - 「Custom」を選び、`0 9 * * MON` のように cron 式を入力
     - 他の例: `0 9 * * *`(毎日)、`0 9 1 * *`(毎月1日)
   - **Cron Timezone**: `[UTC+09:00] Tokyo`
   - **Target Branch or tag**: `main`
   - **Variables**: 追加なし(Project Variables を使う)
   - **Activated**: チェック ON
4. **Save pipeline schedule**
5. 一覧に新しいスケジュールが出る → 右側の ▶ アイコンで即時実行も可能

#### 8.2.6 トラブルシューティング

| エラー | 原因 / 対処 |
|---|---|
| `Unable to acquire impersonated credentials` | WIF_AUDIENCE と GCP Provider URI の不一致、または attribute_condition が現在の GitLab project_id / branch にマッチしてない |
| `Caller does not have permission` (impersonation) | §8.1.4 の `roles/iam.workloadIdentityUser` 付与忘れ、または principalSet の GitLab project_id がズレてる |
| `SpreadsheetNotFound` | SA email を Sheets に編集権限で共有してない、または `SHEETS_SPREADSHEET_NAME` がファイル名と不一致 |
| `Permission denied on resource project ...` | Sheets API / Drive API が GCP で未有効、または SA が別プロジェクト |
| `id_tokens` が認識されない / `$GCP_ID_TOKEN` が空 | GitLab 15.7 未満。gitlab.com なら問題なし、Self-managed なら要バージョン確認 |
| `invalid_grant: AUDIENCE_MISMATCH` | `aud` クレームと Provider URI の文字列完全一致が必要。末尾スラッシュ・改行・タイポをチェック |

#### 8.2.7 後片付け / 運用ヒント

- スケジュール実行のログは Project → Build → Pipelines で履歴閲覧可能
- スケジュールを止めたいときは Pipeline schedules → 該当行の `Activated` を Off
- 認証エラーで失敗が続く場合、SA email を変えずに WIF Provider を作り直すと `attribute_condition` をやり直せる(SA 自体は再利用可)

### 8.3 既存 SA 鍵 JSON 方式を使い続ける場合(WIF を使わない代替)

- GitLab Variables に `SERVICE_ACCOUNT_JSON`(Type: **File**、Value: SA 鍵 JSON 全体)を登録
- `.gitlab-ci.yml` の sync ジョブで `book-analytics upload --credentials $SERVICE_ACCOUNT_JSON ...` に置換(File type の Variable は中身のパスが `$VAR` に入る)
- WIF より簡単だが、長期秘密を GitLab に保管するリスクあり
