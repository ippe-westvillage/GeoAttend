"use client";

import { useEffect, useMemo, useState } from "react";

import { PageHeader } from "@/app/components/page-header";
import { StatusChip } from "@/app/components/status-chip";
import { apiFetch, formatDateTime } from "@/lib/api";
import {
  AttendanceJudgement,
  AttendanceStatus,
  CalendarClosedDay,
  CalendarOverride,
  Course,
  CourseSession,
} from "@/lib/types";
import { WeekRange, buildWeekRange, buildWeeklySessionRows } from "@/lib/weekly-sessions";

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

type AttendanceDisplayRow = {
  key: string;
  dateKey: string;
  courseName: string;
  sessionId: number | null;
  sessionNumber: number | null;
  periodLabel: string;
  judgement: AttendanceJudgement | null;
  reasonText: string;
};

function formatDateKey(dateKey: string): string {
  const [year, month, day] = dateKey.split("-").map((value) => Number(value));
  const date = new Date(year, month - 1, day);
  return new Intl.DateTimeFormat("ja-JP", {
    month: "2-digit",
    day: "2-digit",
    weekday: "short",
  }).format(date);
}

export default function AttendancePage() {
  const [dateFilter, setDateFilter] = useState(new Date().toISOString().slice(0, 10));
  const [rows, setRows] = useState<AttendanceDisplayRow[]>([]);
  const [selectedRowKey, setSelectedRowKey] = useState<string | null>(null);
  const [finalStatus, setFinalStatus] = useState<AttendanceStatus>("manual_override_present");
  const [reason, setReason] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [isReloading, setIsReloading] = useState(false);

  const weekRange: WeekRange = useMemo(() => buildWeekRange(dateFilter), [dateFilter]);

  const load = async (showReloading = false) => {
    if (showReloading) setIsReloading(true);
    const targetWeek = buildWeekRange(dateFilter);

    try {
      setError(null);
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
        (row) => {
          const judgement = row.sessionId !== null ? judgementBySessionId.get(row.sessionId) || null : null;
          return {
            key: row.key,
            dateKey: row.dateKey,
            courseName: row.courseName,
            sessionId: row.sessionId,
            sessionNumber: row.sessionNumber,
            periodLabel: row.periodLabel,
            judgement,
            reasonText: judgement?.reason_text || "判定未定",
          };
        },
      );

      setRows(weekRows);
      setSelectedRowKey((prev) => {
        if (prev && weekRows.some((item) => item.key === prev)) {
          return prev;
        }
        return weekRows[0]?.key || null;
      });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load judgements");
    } finally {
      if (showReloading) setIsReloading(false);
    }
  };

  useEffect(() => {
    void load();
  }, [dateFilter]);

  const selectedRow = useMemo(
    () => rows.find((row) => row.key === selectedRowKey) || null,
    [rows, selectedRowKey],
  );
  const selectedJudgement = selectedRow?.judgement || null;

  useEffect(() => {
    if (selectedJudgement?.final_status) {
      setFinalStatus(selectedJudgement.final_status);
      return;
    }
    setFinalStatus("manual_override_present");
  }, [selectedJudgement?.id, selectedJudgement?.final_status]);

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
    if (!selectedJudgement) return;
    try {
      setError(null);
      await apiFetch(`attendance/judgements/${selectedJudgement.id}/finalize`, {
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
      <PageHeader title="Attendance Confirmation" onReload={() => void load(true)} isReloading={isReloading} />
      <div className="toolbar">
        <input type="date" value={dateFilter} onChange={(e) => setDateFilter(e.target.value)} />
        <span className="timestamp">
          表示週: {weekRange.startKey} - {weekRange.endKey}
        </span>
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
                  <th>Date</th>
                  <th>Course</th>
                  <th>Session</th>
                  <th>No</th>
                  <th>Period</th>
                  <th>Auto</th>
                  <th>Final</th>
                  <th>Nearest(m)</th>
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
                    <td className="mono">
                      {row.judgement?.nearest_distance_m !== null && row.judgement?.nearest_distance_m !== undefined
                        ? row.judgement.nearest_distance_m.toFixed(2)
                        : "-"}
                    </td>
                    <td>{row.reasonText}</td>
                  </tr>
                ))}
                {!rows.length ? (
                  <tr>
                    <td colSpan={9}>対象週の判定データなし</td>
                  </tr>
                ) : null}
              </tbody>
            </table>
          </div>
        </div>

        <div className="panel">
          <h2 className="panel-title">Detail</h2>
          {!selectedRow ? (
            <div>判定行を選択してください</div>
          ) : !selectedJudgement ? (
            <>
              <div className="table-wrap">
                <table>
                  <tbody>
                    <tr>
                      <th>Date</th>
                      <td className="mono">{selectedRow.dateKey}</td>
                    </tr>
                    <tr>
                      <th>Course</th>
                      <td>{selectedRow.courseName}</td>
                    </tr>
                    <tr>
                      <th>Session</th>
                      <td className="mono">{selectedRow.sessionId ?? "-"}</td>
                    </tr>
                    <tr>
                      <th>Status</th>
                      <td>判定未定</td>
                    </tr>
                  </tbody>
                </table>
              </div>
              <div className="timestamp" style={{ marginTop: 10 }}>
                この授業回の出席判定はまだ作成されていません。
              </div>
            </>
          ) : (
            <>
              <div className="table-wrap">
                <table>
                  <tbody>
                    <tr>
                      <th>Judgement ID</th>
                      <td className="mono">{selectedJudgement.id}</td>
                    </tr>
                    <tr>
                      <th>Course</th>
                      <td>{selectedRow.courseName}</td>
                    </tr>
                    <tr>
                      <th>Auto</th>
                      <td>
                        <StatusChip status={selectedJudgement.auto_status} />
                      </td>
                    </tr>
                    <tr>
                      <th>Final</th>
                      <td>
                        {selectedJudgement.final_status ? (
                          <StatusChip status={selectedJudgement.final_status} />
                        ) : (
                          <span className="timestamp">判定未定</span>
                        )}
                      </td>
                    </tr>
                    <tr>
                      <th>Decided</th>
                      <td className="mono">{formatDateTime(selectedJudgement.decided_at)}</td>
                    </tr>
                    <tr>
                      <th>By</th>
                      <td>{selectedJudgement.decided_by || "-"}</td>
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
                    {(selectedJudgement.check_points || []).map((point) => (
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
                    {!selectedJudgement.check_points?.length ? (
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
