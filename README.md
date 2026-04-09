# ClassAttendTrack

Python + `pyicloud` で iPhone 位置情報を取得し、京都産業大学の授業出席を 10 分ごとに自動判定する運用向けシステムです。

- Backend: FastAPI / SQLAlchemy / Alembic / APScheduler
- Frontend: Next.js + TypeScript
- DB: PostgreSQL
- Infra: Docker Compose

## 1. ディレクトリ構成

```text
.
├── docker-compose.yml
├── .env.example
├── backend
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── alembic.ini
│   ├── alembic/
│   │   ├── env.py
│   │   └── versions/0001_initial.py
│   ├── app/
│   │   ├── api/
│   │   ├── core/
│   │   ├── db/
│   │   ├── jobs/
│   │   ├── models/
│   │   ├── repositories/
│   │   ├── schemas/
│   │   ├── services/
│   │   ├── utils/
│   │   └── main.py
│   └── tests/
└── frontend
    ├── Dockerfile
    ├── package.json
    ├── middleware.ts
    ├── app/
    │   ├── api/[...path]/route.ts
    │   ├── components/
    │   ├── page.tsx
    │   ├── courses/page.tsx
    │   ├── classrooms/page.tsx
    │   ├── calendar/page.tsx
    │   ├── attendance/page.tsx
    │   ├── maps/page.tsx
    │   └── settings/page.tsx
    └── lib/
```

## 2. 主な実装要点

- 10分間隔スケジューラ: `backend/app/jobs/scheduler.py`
- 授業判定対象解決（振替・日付指定優先）: `backend/app/services/schedule_resolver_service.py`
- GPS 失敗時 1 回再試行: `backend/app/services/pyicloud_services.py`
- 自動判定ロジック（present/absent/gps_failed/ondemand/all_ondemand）: `backend/app/services/attendance_service.py`
- 手動確定 + 監査ログ: `attendance_judgements` + `audit_logs`
- 地図可視化: Folium HTML API (`/api/maps/course-sessions/{id}/folium`) + UI埋め込み
- UI保護: Next.js middleware による Basic 認証

## 3. 初期セットアップ

### 3.1 環境変数

```bash
cp .env.example .env
```

最低限以下を編集してください。

- `APP_AUTH_PASSWORD`
- `FRONTEND_BASIC_PASS`
- `PROXY_BASIC_PASS`
- `PYICLOUD_APPLE_ID`
- `PYICLOUD_PASSWORD`
- `PYICLOUD_DEVICE_ID`（固定運用する iPhone の ID）
- `LOCATION_PROVIDER=pyicloud`（本番）

開発で擬似位置を使う場合は `LOCATION_PROVIDER=mock`。

### 3.2 起動

```bash
docker compose up --build -d
```

起動後:

- Frontend: `http://<host>:3000`
- Backend API: `http://<host>:8000/api`

## 4. 初回 pyicloud 2FA 手順

1. UI の `Settings` 画面を開く
2. `Apple Login` に Apple ID / Password を入力して `Login`
3. `requires_2fa = yes` の場合、Apple デバイスに届いた 6 桁コードを `2FA` に入力
4. `Verify` 実行
5. `authenticated = yes` を確認
6. `PYICLOUD_DEVICE_ID` を固定設定（`.env`）し、対象 iPhone を固定運用

セッションは `backend_sessions` ボリューム（`/data/pyicloud`）に永続化されます。

## 5. 日常運用フロー

1. `Classrooms` で建物・教室座標を登録（地図クリック可）
2. `Courses` で曜日・限・教室を登録
3. `Calendar` で振替日、集中回、オンデマンド回を管理
4. 授業時間中は 10 分ごとに自動チェック
5. `Attendance` で自動判定・チェックポイントを確認
6. 必要時は手動確定（監査ログ自動記録）
7. `Maps` で判定理由を地図で確認

## 6. API 概要

- `GET/POST/PUT/DELETE /api/courses`
- `GET/POST/PUT/DELETE /api/classrooms`
- `GET/POST/PUT/DELETE /api/calendar/overrides`
- `GET/POST/PUT/DELETE /api/calendar/sessions`
- `GET /api/attendance/judgements`
- `POST /api/attendance/judgements/{id}/finalize`
- `POST /api/attendance/run-check`
- `GET /api/location-checks`
- `GET /api/maps/course-sessions/{id}/folium`
- `GET /api/maps/course-sessions/{id}/data`
- `GET/PUT /api/system-settings`
- `GET/POST /api/pyicloud/*`

## 7. テスト

ローカル検証例:

```bash
cd backend
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/pytest -q
```

実装済みテスト:

- 距離計算
- 授業時間判定
- 振替授業判定
- オンデマンド判定
- GPS失敗時再試行
- 出席自動判定
- 主要 CRUD API
- 手動確定 + 監査ログ

## 8. Raspberry Pi 5 起動確認手順

1. Raspberry Pi OS で Docker / Compose を導入
2. リポジトリ配置後 `.env` 作成
3. `docker compose up --build -d`
4. `docker compose ps` で `backend/frontend/postgres` が `Up` を確認
5. `docker compose logs -f backend` で `Scheduler started` と API 起動を確認
6. Tailscale 接続端末から `http://<pi-tailscale-ip>:3000` へアクセス
7. Basic 認証でログインし、Dashboard の更新を確認

## 9. 補足

- 半径判定デフォルト: `50m`
- GPS 再試行回数デフォルト: `1`
- チェック間隔デフォルト: `10分`
- 時限デフォルト:
  - 1限 09:00-10:30
  - 2限 10:45-12:15
  - 3限 13:15-14:45
  - 4限 15:00-16:30
  - 5限 16:45-18:15
