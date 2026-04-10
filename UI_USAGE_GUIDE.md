# ClassAttendTrack UI 操作ガイド

このドキュメントは、ClassAttendTrack の Web UI を日常運用で使うための詳細手順です。
対象は「授業設定から出席確定まで」を実際に回す運用担当者です。

## 1. 事前準備

- `docker compose up -d --build` が完了していること
- ブラウザから `http://<ホスト>:3000` にアCouクセスできること
- `.env` の以下が設定済みであること
  - `APP_AUTH_PASSWORD`
  - `FRONTEND_BASIC_PASS`
  - `PROXY_BASIC_PASS`
  - `LOCATION_PROVIDER`（本番は `pyicloud`）

## 2. ログインと画面構成

### 2.1 ログイン

- URL にアクセスすると Basic 認証が表示されます
- ユーザー名は通常 `admin`
- パスワードは `.env` の `FRONTEND_BASIC_PASS`

### 2.2 画面構成

左サイドバーから以下画面へ移動します。

- `Dashboard`
- `Courses`
- `Classrooms`
- `Calendar`
- `Attendance`
- `Maps`
- `Settings`

各画面上部の `再読込` は、現在表示中のデータを再取得します。

## 3. まず最初にやるべき設定

初回は次の順で設定するとスムーズです。

1. `Settings`: pyicloud 接続確認
2. `Classrooms`: 教室座標登録
3. `Courses`: 授業マスタ登録
4. `Calendar`: 振替日・授業回例外登録
5. `Attendance`: 試験チェック実行
6. `Maps`: 判定理由の地図確認

## 4. 画面別の使い方

## 4.1 Dashboard

用途:
- 今日の授業一覧と現在状態の確認
- 今日のGPS取得件数・要確認件数の確認

主な見方:
- `Today Classes`: 当日授業（時限・教室）
- `Operational Status`:
  - `Current`: `in_class: ...` なら授業時間帯
  - `Checks Today`: 当日位置チェック数
  - `Needs Review`: 手動確認が必要な件数
  - `Latest GPS`: 最終取得時刻
  - `System`: `ready` / `attention`
- `Today Location Checks`: 当日の生GPSログ

運用ポイント:
- `Needs Review` が 0 でない場合は `Attendance` 画面で確認する

## 4.2 Courses（授業管理）

用途:
- 授業の作成・編集・削除
- 曜日・限・学期ごとの授業定義

操作:
- 右側 `Create Course` で新規登録
- 左側テーブル `編集` でフォームに反映
- `削除` は確認ダイアログ後に実行

項目意味:
- `Course Name`: 科目名
- `Semester`: `spring` / `fall`
- `Weekday`: 曜日（Mon-Sat）
- `Period`: 1-5限
- `連続コマ数`: 1日あたりの連続時限数（例: 3限開始・2コマ連続で 3-4限）
- `Classroom`: 教室紐付け
- `all ondemand`: 授業全回オンデマンド
- `weekly auto schedule`: 曜日ベースの自動回割当を有効化（特殊日程はOFF）
- `total_sessions`: 全授業回数（通常 15）

注意:
- 同一 `semester + weekday` 内で時限範囲が重なる科目は登録不可

## 4.3 Classrooms（教室管理）

用途:
- 建物・教室・座標の管理（京都産業大学キャンパスマップ由来）

操作:
- `Building Name` は入力ではなく選択
- `Room Name` は選択した建物に連動して候補が切り替わる
- 緯度経度は建物選択時に自動セットされる
- 必要に応じて `建物座標の参照元リンク（Google Maps）` で確認
- 左テーブルの `編集` / `削除` で管理

項目意味:
- `Building Name`: 京都産業大学キャンパスマップの館名
- `Room Name`: 上記館に紐づく教室名
- `Latitude`, `Longitude`: 館座標（自動入力）
- `Note`: 補足メモ

注意:
- 判定半径は `Settings` の `attendance_radius_m`（初期50m）

## 4.4 Calendar（授業回 / 振替管理）

用途:
- 振替授業日、特定日回、集中回、オンデマンド回の管理

上段 `Calendar Overrides (振替)`:
- `Date`: 実日付
- `actual`: 実際の曜日
- `apply`: 授業上適用する曜日
- 例: 水曜を月曜授業として扱う

下段 `Course Sessions (回管理)`:
- 授業ごとの回番号、日付、フラグ管理
- `ondemand`: 特定回オンデマンド
- `intensive`: 集中実施フラグ
- `group code`: 集中回のグルーピング用識別

注意:
- 同じ回番号の重複は避ける
- 日付指定回は通常曜日より優先される

## 4.5 Attendance（出席確認）

用途:
- 自動判定結果の確認
- 手動確定（監査ログ対象）

主操作:
- `いますぐチェック`: その時点で判定ジョブを手動実行
- 左 `Judgements`: 授業回単位の判定一覧
- 右 `Detail`: 選択中判定の詳細と手動確定

判定見方:
- `Auto`: 自動判定
- `Final`: 手動確定値（未確定なら空）
- `Nearest(m)`: 最短距離
- `Check Points (10min)`: 10分ごとの個別判定

手動確定手順:
1. 判定行を選択
2. `final status` を選ぶ
3. `override reason` を記入（推奨）
4. `手動確定`

状態値の意味:
- `present`: 50m以内点が1つ以上
- `absent`: 有効点はあるが全て50m超
- `gps_failed`: 有効点なし・取得失敗のみ
- `ondemand`: 当該回オンデマンド
- `all_ondemand`: 授業全回オンデマンド
- `manual_override_present`: 手動で出席確定
- `manual_override_absent`: 手動で欠席確定
- `not_applicable`: 教室未設定など判定対象外

## 4.6 Maps（地図可視化）

用途:
- 判定理由を地理的に確認

見方:
- 左 `Sessions`: 表示対象授業回を選択
- 右 `Folium Map`:
  - 教室位置マーカー
  - 判定半径円
  - 取得位置点
  - 複数点時の軌跡ライン
- 左下 `Point Logs`: 時系列ログと座標

活用:
- `absent` になった理由を距離で説明できる
- `gps_failed` 時の点欠損も確認可能

## 4.7 Settings（システム設定）

用途:
- システム値更新
- pyicloud ログイン / 2FA

### System Settings

- `key` / `value` を入力して `更新`
- 代表キー:
  - `attendance_radius_m`
  - `gps_retry_count`
  - `gps_interval_minutes`
  - `log_retention_days`

### PyiCloud Session

- `Provider`: `mock` か `pyicloud`
- `Authenticated`: 認証済みか
- `Requires 2FA`: 2FAが必要か
- `Message`: 失敗理由や状態

### Apple Login / 2FA

1. Apple ID と Password を入力して `Login`
2. `Requires 2FA = yes` なら、6桁コードを `Verify`

注意:
- `Internal Server Error` が出る実装不具合は修正済み
- 失敗時は `Message` に理由が表示される

## 5. 日常運用の推奨ルーチン

毎日:
1. `Dashboard` で `Needs Review` と `Latest GPS` を確認
2. 授業終了後に `Attendance` で未確定分を確認
3. 必要に応じて手動確定
4. 根拠確認が必要なら `Maps`

週次:
1. `Calendar` で翌週の振替・例外を確認
2. `Courses` / `Classrooms` 変更があれば更新

## 6. トラブル時の確認順

1. `Settings` の `Provider` と `Message`
2. `Dashboard` の `System`
3. `docker compose ps` で backend 状態
4. `docker compose logs --tail=200 backend`

よくあるケース:
- `authenticated: no`: ID/Password/2FA未完了
- `Failed to reach Apple iCloud...`: backend コンテナから外部DNS/通信が不安定
- `gps_failed` 多発: 端末の位置情報設定・電波・iCloud接続状態を確認

## 7. データ運用の注意

- 手動確定は監査対象として扱う（理由記入推奨）
- `Classrooms` 座標精度は判定品質に直結する
- 時限や半径を変更したら、運用チームで基準を統一する

## 8. 参考: 最小運用チェックリスト

- [ ] `Provider=pyicloud`
- [ ] `Authenticated=yes`
- [ ] `PYICLOUD_DEVICE_ID` が固定済み
- [ ] 当日授業が `Dashboard` に表示
- [ ] `Attendance` の `いますぐチェック` が成功
- [ ] `Maps` に教室と取得点が表示
