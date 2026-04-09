"use client";

import { useEffect, useState } from "react";

import { PageHeader } from "./components/page-header";
import { apiFetch, formatDateTime } from "@/lib/api";

interface DashboardTodayClass {
  course_id: number;
  course_name: string;
  period: number;
  start_time: string;
  end_time: string;
  classroom_name?: string | null;
}

interface DashboardOverview {
  timestamp: string;
  today_classes: DashboardTodayClass[];
  current_status: string;
  today_location_checks: number;
  needs_review_count: number;
  latest_gps_at?: string | null;
  system_state: string;
}

interface LocationCheck {
  id: number;
  checked_at: string;
  course_session_id?: number | null;
  source_status: string;
  latitude?: number | null;
  longitude?: number | null;
  retry_count: number;
}

export default function DashboardPage() {
  const [overview, setOverview] = useState<DashboardOverview | null>(null);
  const [locations, setLocations] = useState<LocationCheck[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [isReloading, setIsReloading] = useState(false);

  const load = async (showReloading = false) => {
    if (showReloading) setIsReloading(true);
    try {
      setError(null);
      const today = new Date().toISOString().slice(0, 10);
      const [overviewData, locationData] = await Promise.all([
        apiFetch<DashboardOverview>("dashboard/overview"),
        apiFetch<LocationCheck[]>(`location-checks?target_date=${today}&limit=80`),
      ]);
      setOverview(overviewData);
      setLocations(locationData);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load dashboard");
    } finally {
      if (showReloading) setIsReloading(false);
    }
  };

  useEffect(() => {
    void load();
  }, []);

  return (
    <>
      <PageHeader title="Dashboard" />
      <div className="toolbar">
        <button onClick={() => void load(true)} disabled={isReloading}>
          {isReloading ? "再読込中..." : "再読込"}
        </button>
        <span className="timestamp">今日の運用状況とGPSチェック履歴</span>
      </div>

      {error ? <div className="error">{error}</div> : null}

      <section className="grid-two">
        <div className="panel">
          <h2 className="panel-title">Today Classes</h2>
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Period</th>
                  <th>Course</th>
                  <th>Time</th>
                  <th>Classroom</th>
                </tr>
              </thead>
              <tbody>
                {(overview?.today_classes || []).map((course) => (
                  <tr key={course.course_id}>
                    <td className="mono">{course.period}</td>
                    <td>{course.course_name}</td>
                    <td className="mono">
                      {course.start_time} - {course.end_time}
                    </td>
                    <td>{course.classroom_name || "-"}</td>
                  </tr>
                ))}
                {!overview?.today_classes?.length ? (
                  <tr>
                    <td colSpan={4}>該当授業なし</td>
                  </tr>
                ) : null}
              </tbody>
            </table>
          </div>
        </div>

        <div className="panel">
          <h2 className="panel-title">Operational Status</h2>
          <div className="table-wrap">
            <table>
              <tbody>
                <tr>
                  <th>Current</th>
                  <td>{overview?.current_status || "-"}</td>
                </tr>
                <tr>
                  <th>Checks Today</th>
                  <td className="mono">{overview?.today_location_checks ?? "-"}</td>
                </tr>
                <tr>
                  <th>Needs Review</th>
                  <td className="mono">{overview?.needs_review_count ?? "-"}</td>
                </tr>
                <tr>
                  <th>Latest GPS</th>
                  <td className="mono">{formatDateTime(overview?.latest_gps_at)}</td>
                </tr>
                <tr>
                  <th>System</th>
                  <td>{overview?.system_state || "-"}</td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>
      </section>

      <section className="panel" style={{ marginTop: 14 }}>
        <h2 className="panel-title">Today Location Checks</h2>
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>ID</th>
                <th>Checked At</th>
                <th>Session</th>
                <th>Status</th>
                <th>Retry</th>
                <th>Coordinate</th>
              </tr>
            </thead>
            <tbody>
              {locations.map((check) => (
                <tr key={check.id}>
                  <td className="mono">{check.id}</td>
                  <td className="mono">{formatDateTime(check.checked_at)}</td>
                  <td className="mono">{check.course_session_id || "-"}</td>
                  <td>{check.source_status}</td>
                  <td className="mono">{check.retry_count}</td>
                  <td className="mono">
                    {check.latitude && check.longitude
                      ? `${check.latitude.toFixed(5)}, ${check.longitude.toFixed(5)}`
                      : "-"}
                  </td>
                </tr>
              ))}
              {!locations.length ? (
                <tr>
                  <td colSpan={6}>位置チェックデータなし</td>
                </tr>
              ) : null}
            </tbody>
          </table>
        </div>
      </section>
    </>
  );
}
