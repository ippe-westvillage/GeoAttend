"use client";

import { FormEvent, useEffect, useState } from "react";

import { PageHeader } from "@/app/components/page-header";
import { apiFetch, formatDateTime } from "@/lib/api";
import { SystemSetting } from "@/lib/types";

interface PyiCloudStatus {
  provider: string;
  authenticated: boolean;
  requires_2fa: boolean;
  selected_device_id?: string | null;
  message: string;
}

export default function SettingsPage() {
  const [settings, setSettings] = useState<SystemSetting[]>([]);
  const [status, setStatus] = useState<PyiCloudStatus | null>(null);
  const [settingKey, setSettingKey] = useState("attendance_radius_m");
  const [settingValue, setSettingValue] = useState("50");
  const [appleId, setAppleId] = useState("");
  const [password, setPassword] = useState("");
  const [code, setCode] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [isReloading, setIsReloading] = useState(false);

  const load = async (showReloading = false) => {
    if (showReloading) setIsReloading(true);
    try {
      setError(null);
      const [settingData, statusData] = await Promise.all([
        apiFetch<SystemSetting[]>("system-settings"),
        apiFetch<PyiCloudStatus>("pyicloud/status"),
      ]);
      setSettings(settingData);
      setStatus(statusData);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load settings");
    } finally {
      if (showReloading) setIsReloading(false);
    }
  };

  useEffect(() => {
    void load();
  }, []);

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

  return (
    <>
      <PageHeader title="System Settings" />
      <div className="toolbar">
        <button onClick={() => void load(true)} disabled={isReloading}>
          {isReloading ? "再読込中..." : "再読込"}
        </button>
      </div>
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
