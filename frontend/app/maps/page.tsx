"use client";

import { useEffect, useMemo, useState } from "react";

import { CurrentLocationMap } from "@/app/components/current-location-map";
import { PageHeader } from "@/app/components/page-header";
import { StatusChip } from "@/app/components/status-chip";
import { apiFetch, formatDateTime } from "@/lib/api";
import {
  AttendanceJudgement,
  CalendarClosedDay,
  CalendarOverride,
  Course,
  CourseSession,
} from "@/lib/types";
import { WeekRange, buildWeekRange, buildWeeklySessionRows } from "@/lib/weekly-sessions";

interface MapData {
  course_session_id: number;
  course_name: string;
  classroom: {
    building_name?: string | null;
    room_name?: string | null;
    latitude?: number | null;
    longitude?: number | null;
  };
  radius_m: number;
  points: Array<{
    id: number;
    checked_at: string;
    latitude?: number | null;
    longitude?: number | null;
    status: string;
    accuracy?: number | null;
  }>;
  judgement: {
    auto_status?: string | null;
    final_status?: string | null;
    reason_text?: string | null;
  };
}

type MapsTab = "session-map" | "current-location";

type SessionMapRow = {
  key: string;
  dateKey: string;
  courseName: string;
  sessionId: number | null;
  sessionNumber: number | null;
  periodLabel: string;
  judgement: AttendanceJudgement | null;
};

interface CurrentLocationSnapshot {
  latitude: number;
  longitude: number;
  accuracy: number | null;
  fetchedAt: string;
}

function geolocationErrorMessage(error: GeolocationPositionError): string {
  if (error.code === error.PERMISSION_DENIED) {
    return "位置情報の利用が許可されていません。ブラウザ設定で位置情報を許可してください。";
  }
  if (error.code === error.POSITION_UNAVAILABLE) {
    return "位置情報を取得できませんでした。GPS/ネットワーク状態を確認してください。";
  }
  if (error.code === error.TIMEOUT) {
    return "位置情報の取得がタイムアウトしました。しばらくして再実行してください。";
  }
  return "位置情報の取得に失敗しました。";
}

function formatDateKey(dateKey: string): string {
  const [year, month, day] = dateKey.split("-").map((value) => Number(value));
  const date = new Date(year, month - 1, day);
  return new Intl.DateTimeFormat("ja-JP", {
    month: "2-digit",
    day: "2-digit",
    weekday: "short",
  }).format(date);
}

export default function MapsPage() {
  const [activeTab, setActiveTab] = useState<MapsTab>("session-map");
  const [dateFilter, setDateFilter] = useState(new Date().toISOString().slice(0, 10));
  const [rows, setRows] = useState<SessionMapRow[]>([]);
  const [selectedRowKey, setSelectedRowKey] = useState<string | null>(null);
  const [mapData, setMapData] = useState<MapData | null>(null);
  const [sessionMapError, setSessionMapError] = useState<string | null>(null);
  const [currentLocation, setCurrentLocation] = useState<CurrentLocationSnapshot | null>(null);
  const [locationError, setLocationError] = useState<string | null>(null);
  const [isLocating, setIsLocating] = useState(false);
  const [isReloading, setIsReloading] = useState(false);

  const weekRange: WeekRange = useMemo(() => buildWeekRange(dateFilter), [dateFilter]);

  const loadSessionRows = async (showReloading = false) => {
    if (showReloading) setIsReloading(true);
    const targetWeek = buildWeekRange(dateFilter);

    try {
      setSessionMapError(null);
      const [judgementData, sessionData, courseData, overrideData, closedData] = await Promise.all([
        apiFetch<AttendanceJudgement[]>("attendance/judgements"),
        apiFetch<CourseSession[]>("calendar/sessions"),
        apiFetch<Course[]>("courses"),
        apiFetch<CalendarOverride[]>("calendar/overrides"),
        apiFetch<CalendarClosedDay[]>(
          `calendar/closed-days?start_date=${targetWeek.startKey}&end_date=${targetWeek.endKey}`,
        ),
      ]);

      const judgementBySessionId = new Map<number, AttendanceJudgement>();
      for (const judgement of judgementData) {
        judgementBySessionId.set(judgement.course_session_id, judgement);
      }

      const weekRows = buildWeeklySessionRows(targetWeek, courseData, sessionData, overrideData, closedData).map(
        (row) => ({
          key: row.key,
          dateKey: row.dateKey,
          courseName: row.courseName,
          sessionId: row.sessionId,
          sessionNumber: row.sessionNumber,
          periodLabel: row.periodLabel,
          judgement: row.sessionId !== null ? judgementBySessionId.get(row.sessionId) || null : null,
        }),
      );

      setRows(weekRows);
      setSelectedRowKey((prev) => {
        if (prev && weekRows.some((row) => row.key === prev)) {
          return prev;
        }
        return weekRows[0]?.key || null;
      });
    } catch (err) {
      setSessionMapError(err instanceof Error ? err.message : "Failed to load map sessions");
    } finally {
      if (showReloading) setIsReloading(false);
    }
  };

  const loadMapData = async (sessionId: number) => {
    try {
      setSessionMapError(null);
      const data = await apiFetch<MapData>(`maps/course-sessions/${sessionId}/data`);
      setMapData(data);
    } catch (err) {
      setSessionMapError(err instanceof Error ? err.message : "Failed to load map data");
      setMapData(null);
    }
  };

  const loadCurrentLocation = () => {
    if (typeof window === "undefined" || !("geolocation" in navigator)) {
      setLocationError("このブラウザでは位置情報が利用できません。");
      return;
    }

    setIsLocating(true);
    setLocationError(null);

    navigator.geolocation.getCurrentPosition(
      (position) => {
        setCurrentLocation({
          latitude: position.coords.latitude,
          longitude: position.coords.longitude,
          accuracy: Number.isFinite(position.coords.accuracy) ? position.coords.accuracy : null,
          fetchedAt: new Date().toISOString(),
        });
        setIsLocating(false);
      },
      (error) => {
        setLocationError(geolocationErrorMessage(error));
        setIsLocating(false);
      },
      {
        enableHighAccuracy: true,
        timeout: 15000,
        maximumAge: 0,
      },
    );
  };

  useEffect(() => {
    void loadSessionRows();
  }, [dateFilter]);

  const selectedRow = useMemo(
    () => rows.find((row) => row.key === selectedRowKey) || null,
    [rows, selectedRowKey],
  );

  useEffect(() => {
    if (activeTab !== "session-map") return;
    if (selectedRow?.sessionId !== null && selectedRow?.sessionId !== undefined) {
      void loadMapData(selectedRow.sessionId);
      return;
    }
    setMapData(null);
  }, [activeTab, selectedRow?.sessionId]);

  const iframeSrc = useMemo(() => {
    if (selectedRow?.sessionId === null || selectedRow?.sessionId === undefined) return "";
    return `/api/maps/course-sessions/${selectedRow.sessionId}/folium`;
  }, [selectedRow?.sessionId]);

  return (
    <>
      <PageHeader title="Map Visualization" onReload={() => void loadSessionRows(true)} isReloading={isReloading} />
      <div className="tab-row" role="tablist" aria-label="map tabs" style={{ marginBottom: 10 }}>
        <button
          className={`tab-btn ${activeTab === "session-map" ? "active" : ""}`.trim()}
          onClick={() => setActiveTab("session-map")}
          role="tab"
          aria-selected={activeTab === "session-map"}
        >
          授業マップ
        </button>
        <button
          className={`tab-btn ${activeTab === "current-location" ? "active" : ""}`.trim()}
          onClick={() => {
            setActiveTab("current-location");
            if (!currentLocation && !isLocating) {
              loadCurrentLocation();
            }
          }}
          role="tab"
          aria-selected={activeTab === "current-location"}
        >
          現在地確認
        </button>
      </div>

      {activeTab === "session-map" ? (
        <>
          <div className="toolbar">
            <input type="date" value={dateFilter} onChange={(e) => setDateFilter(e.target.value)} />
            <span className="timestamp">
              表示週: {weekRange.startKey} - {weekRange.endKey}
            </span>
          </div>
          {sessionMapError ? <div className="error">{sessionMapError}</div> : null}

          <section className="split">
            <div className="panel">
              <h2 className="panel-title">Sessions</h2>
              <div className="table-wrap" style={{ maxHeight: 300 }}>
                <table>
                  <thead>
                    <tr>
                      <th>Date</th>
                      <th>Course</th>
                      <th>Session</th>
                      <th>No</th>
                      <th>Period</th>
                      <th>Auto</th>
                      <th>Final</th>
                      <th>Reason</th>
                    </tr>
                  </thead>
                  <tbody>
                    {rows.map((row) => (
                      <tr
                        key={row.key}
                        className="clickable-row"
                        onClick={() => setSelectedRowKey(row.key)}
                        style={{ background: selectedRowKey === row.key ? "#f9efe7" : undefined }}
                      >
                        <td className="mono">{formatDateKey(row.dateKey)}</td>
                        <td>{row.courseName}</td>
                        <td className="mono">{row.sessionId ?? "-"}</td>
                        <td className="mono">{row.sessionNumber ?? "-"}</td>
                        <td className="mono">{row.periodLabel}</td>
                        <td>
                          {row.judgement ? (
                            <StatusChip status={row.judgement.auto_status} />
                          ) : (
                            <span className="timestamp">判定未定</span>
                          )}
                        </td>
                        <td>
                          {row.judgement?.final_status ? (
                            <StatusChip status={row.judgement.final_status} />
                          ) : (
                            <span className="timestamp">判定未定</span>
                          )}
                        </td>
                        <td>{row.judgement?.reason_text || "判定未定"}</td>
                      </tr>
                    ))}
                    {!rows.length ? (
                      <tr>
                        <td colSpan={8}>地図表示可能な授業回がありません</td>
                      </tr>
                    ) : null}
                  </tbody>
                </table>
              </div>

              <h3 className="panel-title" style={{ marginTop: 12 }}>
                Point Logs
              </h3>
              <div className="table-wrap" style={{ maxHeight: 260 }}>
                <table>
                  <thead>
                    <tr>
                      <th>ID</th>
                      <th>Checked At</th>
                      <th>Status</th>
                      <th>Coord</th>
                    </tr>
                  </thead>
                  <tbody>
                    {(mapData?.points || []).map((point) => (
                      <tr key={point.id}>
                        <td className="mono">{point.id}</td>
                        <td className="mono">{formatDateTime(point.checked_at)}</td>
                        <td>{point.status}</td>
                        <td className="mono">
                          {point.latitude && point.longitude
                            ? `${point.latitude.toFixed(5)}, ${point.longitude.toFixed(5)}`
                            : "-"}
                        </td>
                      </tr>
                    ))}
                    {!mapData?.points?.length ? (
                      <tr>
                        <td colSpan={4}>位置データなし</td>
                      </tr>
                    ) : null}
                  </tbody>
                </table>
              </div>
            </div>

            <div className="panel">
              <h2 className="panel-title">Folium Map</h2>
              {selectedRow?.sessionId ? (
                <iframe
                  title="session-map"
                  src={iframeSrc}
                  style={{ width: "100%", height: 540, border: "1px solid #1f1b19" }}
                />
              ) : (
                <div>この行は判定未定のため、地図表示対象のセッションIDがありません。</div>
              )}
            </div>
          </section>
        </>
      ) : (
        <>
          <div className="toolbar">
            <button onClick={loadCurrentLocation} disabled={isLocating}>
              {isLocating ? "取得中..." : "現在地を取得"}
            </button>
          </div>
          {locationError ? <div className="error">{locationError}</div> : null}

          <section className="split">
            <div className="panel">
              <h2 className="panel-title">現在地データ</h2>
              <div className="table-wrap">
                <table>
                  <tbody>
                    <tr>
                      <th>Latitude</th>
                      <td className="mono">{currentLocation ? currentLocation.latitude.toFixed(7) : "-"}</td>
                    </tr>
                    <tr>
                      <th>Longitude</th>
                      <td className="mono">{currentLocation ? currentLocation.longitude.toFixed(7) : "-"}</td>
                    </tr>
                    <tr>
                      <th>Accuracy (m)</th>
                      <td className="mono">
                        {currentLocation && currentLocation.accuracy != null
                          ? currentLocation.accuracy.toFixed(1)
                          : "-"}
                      </td>
                    </tr>
                    <tr>
                      <th>Fetched At</th>
                      <td className="mono">
                        {currentLocation ? formatDateTime(currentLocation.fetchedAt) : "-"}
                      </td>
                    </tr>
                  </tbody>
                </table>
              </div>
            </div>

            <div className="panel">
              <h2 className="panel-title">現在地マップ</h2>
              {currentLocation ? (
                <CurrentLocationMap
                  latitude={currentLocation.latitude}
                  longitude={currentLocation.longitude}
                  accuracyM={currentLocation.accuracy}
                />
              ) : (
                <div>「現在地を取得」を押すと地図に表示されます。</div>
              )}
            </div>
          </section>
        </>
      )}
    </>
  );
}
