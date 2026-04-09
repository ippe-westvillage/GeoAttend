"use client";

import { useEffect, useMemo, useState } from "react";

import { PageHeader } from "@/app/components/page-header";
import { StatusChip } from "@/app/components/status-chip";
import { apiFetch, formatDateTime } from "@/lib/api";
import { AttendanceJudgement, AttendanceStatus } from "@/lib/types";

const FINAL_CANDIDATES: AttendanceStatus[] = [
  "present",
  "absent",
  "manual_override_present",
  "manual_override_absent",
  "gps_failed",
  "not_applicable",
  "ondemand",
  "all_ondemand",
];

export default function AttendancePage() {
  const [dateFilter, setDateFilter] = useState(new Date().toISOString().slice(0, 10));
  const [judgements, setJudgements] = useState<AttendanceJudgement[]>([]);
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [finalStatus, setFinalStatus] = useState<AttendanceStatus>("manual_override_present");
  const [reason, setReason] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [isReloading, setIsReloading] = useState(false);

  const load = async (showReloading = false) => {
    if (showReloading) setIsReloading(true);
    try {
      setError(null);
      const data = await apiFetch<AttendanceJudgement[]>(`attendance/judgements?target_date=${dateFilter}`);
      setJudgements(data);
      if (data.length && selectedId === null) {
        setSelectedId(data[0].id);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load judgements");
    } finally {
      if (showReloading) setIsReloading(false);
    }
  };

  useEffect(() => {
    void load();
  }, [dateFilter]);

  const selected = useMemo(
    () => judgements.find((judgement) => judgement.id === selectedId) || null,
    [judgements, selectedId],
  );

  const runCheck = async () => {
    try {
      setError(null);
      await apiFetch("attendance/run-check", { method: "POST" });
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to run check");
    }
  };

  const finalize = async () => {
    if (!selected) return;
    try {
      setError(null);
      await apiFetch(`attendance/judgements/${selected.id}/finalize`, {
        method: "POST",
        body: JSON.stringify({
          final_status: finalStatus,
          reason,
        }),
      });
      setReason("");
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to finalize judgement");
    }
  };

  return (
    <>
      <PageHeader title="Attendance Confirmation" />
      <div className="toolbar">
        <input type="date" value={dateFilter} onChange={(e) => setDateFilter(e.target.value)} />
        <button onClick={() => void load(true)} disabled={isReloading}>
          {isReloading ? "再読込中..." : "再読込"}
        </button>
        <button className="primary" onClick={() => void runCheck()}>
          いますぐチェック
        </button>
      </div>
      {error ? <div className="error">{error}</div> : null}

      <section className="split">
        <div className="panel">
          <h2 className="panel-title">Judgements</h2>
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>ID</th>
                  <th>Session</th>
                  <th>Auto</th>
                  <th>Final</th>
                  <th>Nearest(m)</th>
                  <th>Reason</th>
                </tr>
              </thead>
              <tbody>
                {judgements.map((judgement) => (
                  <tr
                    key={judgement.id}
                    onClick={() => setSelectedId(judgement.id)}
                    style={{ background: selectedId === judgement.id ? "#f9efe7" : undefined, cursor: "pointer" }}
                  >
                    <td className="mono">{judgement.id}</td>
                    <td className="mono">{judgement.course_session_id}</td>
                    <td>
                      <StatusChip status={judgement.auto_status} />
                    </td>
                    <td>
                      <StatusChip status={judgement.final_status} />
                    </td>
                    <td className="mono">
                      {judgement.nearest_distance_m !== null && judgement.nearest_distance_m !== undefined
                        ? judgement.nearest_distance_m.toFixed(2)
                        : "-"}
                    </td>
                    <td>{judgement.reason_text}</td>
                  </tr>
                ))}
                {!judgements.length ? (
                  <tr>
                    <td colSpan={6}>対象日の判定データなし</td>
                  </tr>
                ) : null}
              </tbody>
            </table>
          </div>
        </div>

        <div className="panel">
          <h2 className="panel-title">Detail</h2>
          {!selected ? (
            <div>判定行を選択してください</div>
          ) : (
            <>
              <div className="table-wrap">
                <table>
                  <tbody>
                    <tr>
                      <th>Judgement ID</th>
                      <td className="mono">{selected.id}</td>
                    </tr>
                    <tr>
                      <th>Auto</th>
                      <td>
                        <StatusChip status={selected.auto_status} />
                      </td>
                    </tr>
                    <tr>
                      <th>Final</th>
                      <td>
                        <StatusChip status={selected.final_status} />
                      </td>
                    </tr>
                    <tr>
                      <th>Decided</th>
                      <td className="mono">{formatDateTime(selected.decided_at)}</td>
                    </tr>
                    <tr>
                      <th>By</th>
                      <td>{selected.decided_by || "-"}</td>
                    </tr>
                  </tbody>
                </table>
              </div>

              <div className="toolbar" style={{ marginTop: 10 }}>
                <select value={finalStatus} onChange={(e) => setFinalStatus(e.target.value as AttendanceStatus)}>
                  {FINAL_CANDIDATES.map((status) => (
                    <option key={status} value={status}>
                      {status}
                    </option>
                  ))}
                </select>
                <input
                  placeholder="override reason"
                  value={reason}
                  onChange={(e) => setReason(e.target.value)}
                  style={{ flex: 1 }}
                />
                <button className="primary" onClick={() => void finalize()}>
                  手動確定
                </button>
              </div>

              <h3 className="panel-title" style={{ marginTop: 12 }}>
                Check Points (10min)
              </h3>
              <div className="table-wrap" style={{ maxHeight: 250 }}>
                <table>
                  <thead>
                    <tr>
                      <th>Point ID</th>
                      <th>Status</th>
                      <th>Distance</th>
                      <th>Reason</th>
                      <th>At</th>
                    </tr>
                  </thead>
                  <tbody>
                    {(selected.check_points || []).map((point) => (
                      <tr key={point.id}>
                        <td className="mono">{point.id}</td>
                        <td>{point.point_status}</td>
                        <td className="mono">
                          {point.distance_m !== null && point.distance_m !== undefined
                            ? `${point.distance_m.toFixed(2)}m`
                            : "-"}
                        </td>
                        <td>{point.reason_text}</td>
                        <td className="mono">{formatDateTime(point.created_at)}</td>
                      </tr>
                    ))}
                    {!selected.check_points?.length ? (
                      <tr>
                        <td colSpan={5}>チェックポイントなし</td>
                      </tr>
                    ) : null}
                  </tbody>
                </table>
              </div>
            </>
          )}
        </div>
      </section>
    </>
  );
}
