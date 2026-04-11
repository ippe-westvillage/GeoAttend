"use client";

import { FormEvent, useEffect, useState } from "react";

import { PageHeader } from "@/app/components/page-header";
import { apiFetch, formatDateTime } from "@/lib/api";
import { PeriodDefinition, SystemSetting } from "@/lib/types";

interface PyiCloudStatus {
  provider: string;
  authenticated: boolean;
  requires_2fa: boolean;
  selected_device_id?: string | null;
  message: string;
}

export default function SettingsPage() {
  const [settings, setSettings] = useState<SystemSetting[]>([]);
  const [periods, setPeriods] = useState<PeriodDefinition[]>([]);
  const [status, setStatus] = useState<PyiCloudStatus | null>(null);
  const [settingKey, setSettingKey] = useState("attendance_radius_m");
  const [settingValue, setSettingValue] = useState("50");
  const [periodNumber, setPeriodNumber] = useState("6");
  const [periodStartTime, setPeriodStartTime] = useState("09:00");
  const [periodEndTime, setPeriodEndTime] = useState("10:30");
  const [appleId, setAppleId] = useState("");
  const [password, setPassword] = useState("");
  const [code, setCode] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [isReloading, setIsReloading] = useState(false);

  const load = async (showReloading = false) => {
    if (showReloading) setIsReloading(true);
    try {
      setError(null);
      const [settingData, statusData, periodData] = await Promise.all([
        apiFetch<SystemSetting[]>("system-settings"),
        apiFetch<PyiCloudStatus>("pyicloud/status"),
        apiFetch<PeriodDefinition[]>("periods"),
      ]);
      setSettings(settingData);
      setStatus(statusData);
      setPeriods(periodData);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load settings");
    } finally {
      if (showReloading) setIsReloading(false);
    }
  };

  useEffect(() => {
    void load();
  }, []);

  useEffect(() => {
    if (!periods.length) {
      setPeriodNumber("1");
      return;
    }
    const nextNumber = Math.max(...periods.map((item) => item.period_number)) + 1;
    setPeriodNumber(String(nextNumber));
  }, [periods]);

  const upsertSetting = async (event: FormEvent) => {
    event.preventDefault();
    try {
      setError(null);
      await apiFetch("system-settings", {
        method: "PUT",
        body: JSON.stringify({ key: settingKey, value: settingValue }),
      });
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update setting");
    }
  };

  const loginPyiCloud = async (event: FormEvent) => {
    event.preventDefault();
    try {
      setError(null);
      const res = await apiFetch<PyiCloudStatus>("pyicloud/login", {
        method: "POST",
        body: JSON.stringify({ apple_id: appleId, password }),
      });
      setStatus(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to login pyicloud");
    }
  };

  const submit2FA = async (event: FormEvent) => {
    event.preventDefault();
    try {
      setError(null);
      const res = await apiFetch<PyiCloudStatus>("pyicloud/2fa", {
        method: "POST",
        body: JSON.stringify({ code }),
      });
      setStatus(res);
      setCode("");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to submit 2FA");
    }
  };

  const createPeriod = async (event: FormEvent) => {
    event.preventDefault();
    try {
      setError(null);
      await apiFetch("periods", {
        method: "POST",
        body: JSON.stringify({
          period_number: Number(periodNumber),
          start_time: periodStartTime,
          end_time: periodEndTime,
        }),
      });
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create period");
    }
  };

  const deletePeriod = async (number: number) => {
    if (!confirm(`時限 ${number} を削除しますか？`)) return;
    try {
      setError(null);
      await apiFetch(`periods/${number}`, { method: "DELETE" });
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to delete period");
    }
  };

  return (
    <>
      <PageHeader title="System Settings" onReload={() => void load(true)} isReloading={isReloading} />
      {error ? <div className="error">{error}</div> : null}

      <section className="split">
        <div className="panel">
          <h2 className="panel-title">System Settings</h2>
          <form onSubmit={upsertSetting} className="toolbar">
            <input value={settingKey} onChange={(e) => setSettingKey(e.target.value)} placeholder="key" />
            <input value={settingValue} onChange={(e) => setSettingValue(e.target.value)} placeholder="value" />
            <button className="primary" type="submit">
              更新
            </button>
          </form>
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Key</th>
                  <th>Value</th>
                  <th>Updated</th>
                </tr>
              </thead>
              <tbody>
                {settings.map((setting) => (
                  <tr key={setting.id}>
                    <td className="mono">{setting.key}</td>
                    <td className="mono">{setting.value}</td>
                    <td className="mono">{formatDateTime(setting.updated_at)}</td>
                  </tr>
                ))}
                {!settings.length ? (
                  <tr>
                    <td colSpan={3}>設定が未登録です</td>
                  </tr>
                ) : null}
              </tbody>
            </table>
          </div>

          <h2 className="panel-title" style={{ marginTop: 14 }}>
            Period Definitions
          </h2>
          <form onSubmit={createPeriod} className="toolbar">
            <input
              type="number"
              min={1}
              value={periodNumber}
              onChange={(e) => setPeriodNumber(e.target.value)}
              placeholder="period"
            />
            <input
              type="time"
              value={periodStartTime}
              onChange={(e) => setPeriodStartTime(e.target.value)}
              required
            />
            <input
              type="time"
              value={periodEndTime}
              onChange={(e) => setPeriodEndTime(e.target.value)}
              required
            />
            <button className="primary" type="submit">
              追加
            </button>
          </form>
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Period</th>
                  <th>Start</th>
                  <th>End</th>
                  <th />
                </tr>
              </thead>
              <tbody>
                {periods.map((period) => (
                  <tr key={period.id}>
                    <td className="mono">{period.period_number}</td>
                    <td className="mono">{period.start_time}</td>
                    <td className="mono">{period.end_time}</td>
                    <td>
                      <button className="warn" type="button" onClick={() => void deletePeriod(period.period_number)}>
                        削除
                      </button>
                    </td>
                  </tr>
                ))}
                {!periods.length ? (
                  <tr>
                    <td colSpan={4}>時限が未設定です</td>
                  </tr>
                ) : null}
              </tbody>
            </table>
          </div>
        </div>

        <div className="panel">
          <h2 className="panel-title">PyiCloud Session</h2>
          <div className="table-wrap">
            <table>
              <tbody>
                <tr>
                  <th>Provider</th>
                  <td>{status?.provider || "-"}</td>
                </tr>
                <tr>
                  <th>Authenticated</th>
                  <td>{status?.authenticated ? "yes" : "no"}</td>
                </tr>
                <tr>
                  <th>Requires 2FA</th>
                  <td>{status?.requires_2fa ? "yes" : "no"}</td>
                </tr>
                <tr>
                  <th>Device</th>
                  <td className="mono">{status?.selected_device_id || "-"}</td>
                </tr>
                <tr>
                  <th>Message</th>
                  <td>{status?.message || "-"}</td>
                </tr>
              </tbody>
            </table>
          </div>

          <h3 className="panel-title" style={{ marginTop: 12 }}>
            Apple Login
          </h3>
          <form onSubmit={loginPyiCloud} className="toolbar" style={{ flexDirection: "column", alignItems: "stretch" }}>
            <input
              type="email"
              value={appleId}
              onChange={(e) => setAppleId(e.target.value)}
              placeholder="Apple ID"
            />
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="Password"
            />
            <button className="primary" type="submit">
              Login
            </button>
          </form>

          <h3 className="panel-title" style={{ marginTop: 12 }}>
            2FA
          </h3>
          <form onSubmit={submit2FA} className="toolbar">
            <input value={code} onChange={(e) => setCode(e.target.value)} placeholder="6-digit code" />
            <button className="primary" type="submit">
              Verify
            </button>
          </form>
        </div>
      </section>
    </>
  );
}
