"use client";

import { useEffect, useMemo, useState } from "react";

import { CurrentLocationMap } from "@/app/components/current-location-map";
import { PageHeader } from "@/app/components/page-header";
import { StatusChip } from "@/app/components/status-chip";
import { apiFetch, formatDateTime } from "@/lib/api";
import { AttendanceJudgement } from "@/lib/types";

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

export default function MapsPage() {
  const [activeTab, setActiveTab] = useState<MapsTab>("session-map");
  const [dateFilter, setDateFilter] = useState(new Date().toISOString().slice(0, 10));
  const [judgements, setJudgements] = useState<AttendanceJudgement[]>([]);
  const [selectedSessionId, setSelectedSessionId] = useState<number | null>(null);
  const [mapData, setMapData] = useState<MapData | null>(null);
  const [sessionMapError, setSessionMapError] = useState<string | null>(null);
  const [currentLocation, setCurrentLocation] = useState<CurrentLocationSnapshot | null>(null);
  const [locationError, setLocationError] = useState<string | null>(null);
  const [isLocating, setIsLocating] = useState(false);
  const [isReloading, setIsReloading] = useState(false);

  const loadJudgements = async (showReloading = false) => {
    if (showReloading) setIsReloading(true);
    try {
      setSessionMapError(null);
      const data = await apiFetch<AttendanceJudgement[]>(`attendance/judgements?target_date=${dateFilter}`);
      setJudgements(data);
      if (!selectedSessionId && data.length) {
        setSelectedSessionId(data[0].course_session_id);
      }
    } catch (err) {
      setSessionMapError(err instanceof Error ? err.message : "Failed to load map judgements");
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
    void loadJudgements();
  }, [dateFilter]);

  useEffect(() => {
    if (selectedSessionId) {
      void loadMapData(selectedSessionId);
    }
  }, [selectedSessionId]);

  const iframeSrc = useMemo(() => {
    if (!selectedSessionId) return "";
    return `/api/maps/course-sessions/${selectedSessionId}/folium`;
  }, [selectedSessionId]);

  return (
    <>
      <PageHeader title="Map Visualization" />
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
            <button onClick={() => void loadJudgements(true)} disabled={isReloading}>
              {isReloading ? "再読込中..." : "再読込"}
            </button>
          </div>
          {sessionMapError ? <div className="error">{sessionMapError}</div> : null}

          <section className="split">
            <div className="panel">
              <h2 className="panel-title">Sessions</h2>
              <div className="table-wrap" style={{ maxHeight: 260 }}>
                <table>
                  <thead>
                    <tr>
                      <th>Session</th>
                      <th>Auto</th>
                      <th>Final</th>
                      <th>Reason</th>
                    </tr>
                  </thead>
                  <tbody>
                    {judgements.map((judgement) => (
                      <tr
                        key={judgement.id}
                        onClick={() => setSelectedSessionId(judgement.course_session_id)}
                        style={{
                          cursor: "pointer",
                          background:
                            selectedSessionId === judgement.course_session_id ? "#f9efe7" : undefined,
                        }}
                      >
                        <td className="mono">{judgement.course_session_id}</td>
                        <td>
                          <StatusChip status={judgement.auto_status} />
                        </td>
                        <td>
                          <StatusChip status={judgement.final_status} />
                        </td>
                        <td>{judgement.reason_text}</td>
                      </tr>
                    ))}
                    {!judgements.length ? (
                      <tr>
                        <td colSpan={4}>地図表示可能な授業回がありません</td>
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
              {selectedSessionId ? (
                <iframe
                  title="session-map"
                  src={iframeSrc}
                  style={{ width: "100%", height: 540, border: "1px solid #1f1b19" }}
                />
              ) : (
                <div>授業回を選択してください</div>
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
