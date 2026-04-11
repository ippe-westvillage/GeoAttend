# GeoAttend UI 操作ガイド

このガイドは GitHub 公開版（汎用運用）向けです。  
京都産業大学用の機能は `kyoto_su` 拡張を有効化した場合のみ表示/利用します。

## 1. 事前準備

- `docker compose up -d --build` が完了していること
- ブラウザから `http://<host>:3000` にアクセスできること
- `.env` で認証情報を設定済みであること
  - `APP_AUTH_PASSWORD`
  - `FRONTEND_BASIC_PASS`
  - `PROXY_BASIC_PASS`

任意:

- `APP_ENABLED_EXTENSIONS=kyoto_su`（京都産業大学拡張）
- `LOCATION_PROVIDER=pyicloud`（本番）/ `mock`（開発）

## 2. まず最初にやること

1. `Settings`
   - `Period Definitions` を運用時間割に合わせる
   - 必要なら `System Settings` の半径・間隔を調整
2. `Classrooms`
   - 建物/教室/座標を登録
3. `Courses`
   - 授業を登録（曜日・開始時限・連続コマ・教室）
4. `Calendar`
   - 振替日、例外授業回、長期休み、授業期間を設定
5. `Attendance`
   - `いますぐチェック` で判定を実行

## 3. 画面別

### Dashboard

- 当日授業、現在ステータス、GPS取得件数を確認
- `Needs Review` があれば `Attendance` で精査

### Classrooms

- 汎用運用: 教室を手動登録
- `kyoto_su` 拡張有効時:
  - 建物/教室カタログ候補をフォームへ反映可能

### Courses

- 時限は `Settings` の `Period Definitions` に連動
- 教室は `Classrooms` で登録済みの一覧から選択
- `all ondemand` / `weekly auto schedule` を授業単位で設定
- `kyoto_su` 拡張有効時:
  - シラバス候補検索が利用可能

### Calendar

- `Overrides`: 振替授業日
- `Course Sessions`: 日付指定回・集中回・オンデマンド回
- `Calendar Config`:
  - 週開始曜日
  - 長期休み
  - 授業期間（学期ごと）

### Attendance

- 自動判定結果を確認
- 必要に応じて手動確定（監査ログ対象）

### Maps

- 教室位置と取得位置点を可視化
- 欠席/要確認判定の根拠確認に使用

### Settings

- `System Settings`: 閾値や間隔の更新
- `Period Definitions`: 時限追加/削除
- `PyiCloud Session`: `pyicloud` 利用時の認証管理

## 4. トラブルシュート

1. `Settings` の `PyiCloud Session` 状態
2. `Dashboard` の `System`
3. `docker compose ps`
4. `docker compose logs --tail=200 backend`

## 5. 運用注意

- 手動確定時は理由入力を推奨
- 座標精度は判定品質に直結
- 時限を削除する場合、該当時限を使う授業/授業回がない状態にすること
