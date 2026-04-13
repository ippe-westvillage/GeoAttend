# GeoAttend

位置情報ベースの授業出席確認システムです。  
GitHub 公開向けに、以下の2層構成で利用できます。

- コア機能（デフォルト有効）
  - 授業/教室/カレンダー/出席判定の運用
  - 曜日・時限・授業回の手動設定
  - 任意組織（大学以外も含む）での利用
- 拡張機能（任意有効）
  - `kyoto_su`: 京都産業大学向けキャンパスカタログ・シラバス補助

## 1. Stack

- Backend: FastAPI / SQLAlchemy / Alembic / APScheduler
- Frontend: Next.js + TypeScript
- DB: PostgreSQL
- Infra: Docker Compose

## 2. Core と Extension

### コアでできること

- 教室を手動登録（建物名・教室名・座標）
- 授業を手動登録（曜日・開始時限・連続コマ数・教室）
- 時限定義を編集/追加/削除（Settings 画面）
- カレンダーの振替・授業回例外・休講期間設定
- 位置取得に基づく出席判定（手動確定・監査ログ付き）

### 京都産業大学拡張（`kyoto_su`）

- `/api/classrooms/catalog`（キャンパス建物/教室候補）
- `/api/syllabus/*`（シラバス候補検索）

拡張未有効時は上記 API は `404` を返します。

## 3. Setup

### 3.1 環境変数

```bash
cp .env.example .env
```

最低限変更:

- `APP_AUTH_PASSWORD`
- `FRONTEND_BASIC_PASS`
- `PROXY_BASIC_PASS`

任意:

- `APP_ENABLED_EXTENSIONS=kyoto_su`  
  京都産業大学拡張を有効化する場合のみ設定（複数はカンマ区切り）
- `APP_CAMPUS_CATALOG_SNAPSHOT_PATH`  
  `kyoto_su` 拡張で使うカタログスナップショット保存先を変更したい場合
- `LOCATION_PROVIDER=pyicloud`  
  iCloud 実運用時。開発は `mock` 推奨

### 3.2 起動

```bash
docker compose up --build -d
```

- Frontend: `http://<host>:3000`
- Backend API: `http://<host>:8000/api`

## 4. 初期運用フロー（汎用）

1. `Settings` で時限定義を確認（必要なら追加）
2. `Classrooms` で教室を手動登録
3. `Courses` で授業を登録
4. `Calendar` で振替・休業期間・授業回例外を設定
5. `Attendance` でチェック実行・結果確認

## 5. API 概要

- `GET/POST/PUT/DELETE /api/courses`
- `GET/POST/PUT/DELETE /api/classrooms`
- `GET/POST/PUT/DELETE /api/calendar/overrides`
- `GET/POST/PUT/DELETE /api/calendar/sessions`
- `GET/PUT /api/calendar/config`
- `GET /api/calendar/closed-days`
- `GET/POST/PUT/DELETE /api/periods`
- `GET /api/meta/weekdays`
- `GET /api/attendance/judgements`
- `POST /api/attendance/judgements/{id}/finalize`
- `POST /api/attendance/run-check`
- `GET /api/location-checks`
- `GET /api/dashboard/overview`
- `GET /api/maps/course-sessions/{id}/folium`
- `GET /api/maps/course-sessions/{id}/data`
- `GET/PUT /api/system-settings`
- `GET /api/extensions`

拡張 API（`APP_ENABLED_EXTENSIONS=kyoto_su` 時のみ）:

- `GET /api/classrooms/catalog`
- `GET /api/syllabus/options`
- `GET /api/syllabus/courses`

## 6. テスト

### Backend

```bash
cd backend
. ../.venv/bin/activate
pytest -q
```

### Frontend

```bash
cd frontend
npm run build
```

## 7. 補足

- デフォルト時限は初回に 1-5 限が seed されますが、運用に合わせて編集可能です。
- `frontend` は `.next` をコンテナ専用ボリューム (`frontend_next`) に分離しているため、`Cannot find module './xxx.js'` のような壊れたチャンク参照を回避できます。
- 過去の起動で `frontend/.next` が root 所有になっている場合は、初回のみ以下で掃除してください。

```bash
docker run --rm -v "$(pwd)/frontend:/app" alpine sh -lc "rm -rf /app/.next"
```
