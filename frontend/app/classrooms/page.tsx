"use client";

import { FormEvent, useEffect, useMemo, useState } from "react";

import { CoordinatePicker } from "@/app/components/coordinate-picker";
import { PageHeader } from "@/app/components/page-header";
import { apiFetch } from "@/lib/api";
import { CampusCatalog, Classroom, ExtensionInfo } from "@/lib/types";

const DEFAULT_LAT = 35.0722;
const DEFAULT_LON = 135.7587;

type ClassroomFormState = {
  building_name: string;
  room_name: string;
  latitude: string;
  longitude: string;
  note: string;
};

const EMPTY_FORM: ClassroomFormState = {
  building_name: "",
  room_name: "",
  latitude: String(DEFAULT_LAT),
  longitude: String(DEFAULT_LON),
  note: "",
};

export default function ClassroomsPage() {
  const [classrooms, setClassrooms] = useState<Classroom[]>([]);
  const [extensions, setExtensions] = useState<ExtensionInfo[]>([]);
  const [catalog, setCatalog] = useState<CampusCatalog | null>(null);
  const [catalogBuildingName, setCatalogBuildingName] = useState("");
  const [catalogRoomName, setCatalogRoomName] = useState("");
  const [form, setForm] = useState<ClassroomFormState>(EMPTY_FORM);
  const [editId, setEditId] = useState<number | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [isReloading, setIsReloading] = useState(false);

  const kyotoExtensionEnabled = extensions.some((item) => item.key === "kyoto_su" && item.enabled);

  const load = async (showReloading = false) => {
    if (showReloading) setIsReloading(true);
    try {
      setError(null);
      const [classroomData, extensionData] = await Promise.all([
        apiFetch<Classroom[]>("classrooms"),
        apiFetch<ExtensionInfo[]>("extensions"),
      ]);
      setClassrooms(classroomData);
      setExtensions(extensionData);

      const isKyotoEnabled = extensionData.some((item) => item.key === "kyoto_su" && item.enabled);
      if (isKyotoEnabled) {
        const catalogData = await apiFetch<CampusCatalog>("classrooms/catalog");
        setCatalog(catalogData);
        if (!catalogBuildingName && catalogData.buildings.length > 0) {
          setCatalogBuildingName(catalogData.buildings[0].building_name);
        }
      } else {
        setCatalog(null);
        setCatalogBuildingName("");
        setCatalogRoomName("");
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load classrooms");
    } finally {
      if (showReloading) setIsReloading(false);
    }
  };

  useEffect(() => {
    void load();
  }, []);

  const selectedCatalogBuilding = useMemo(() => {
    if (!catalog || !catalogBuildingName) return null;
    return catalog.buildings.find((item) => item.building_name === catalogBuildingName) || null;
  }, [catalog, catalogBuildingName]);

  const catalogRoomOptions = useMemo(() => {
    if (!catalog || !catalogBuildingName) return [];
    return catalog.rooms_by_building[catalogBuildingName] || [];
  }, [catalog, catalogBuildingName]);

  useEffect(() => {
    if (!selectedCatalogBuilding) return;
    setForm((prev) => ({
      ...prev,
      building_name: prev.building_name || selectedCatalogBuilding.building_name,
      latitude: prev.latitude || String(selectedCatalogBuilding.latitude),
      longitude: prev.longitude || String(selectedCatalogBuilding.longitude),
    }));
  }, [selectedCatalogBuilding]);

  const currentLat = Number(form.latitude);
  const currentLon = Number(form.longitude);
  const validCoordinateInput = Number.isFinite(currentLat) && Number.isFinite(currentLon);

  const resetForm = () => {
    setForm(EMPTY_FORM);
    setEditId(null);
  };

  const applyCatalogSelection = () => {
    if (!selectedCatalogBuilding) return;
    setForm((prev) => ({
      ...prev,
      building_name: selectedCatalogBuilding.building_name,
      room_name: catalogRoomName,
      latitude: String(selectedCatalogBuilding.latitude),
      longitude: String(selectedCatalogBuilding.longitude),
    }));
  };

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    const latitude = Number(form.latitude);
    const longitude = Number(form.longitude);
    if (!Number.isFinite(latitude) || !Number.isFinite(longitude)) {
      setError("緯度・経度を正しく入力してください");
      return;
    }

    try {
      setError(null);
      const payload = {
        building_name: form.building_name.trim(),
        room_name: form.room_name.trim(),
        latitude,
        longitude,
        note: form.note.trim() || null,
      };

      if (editId !== null) {
        await apiFetch(`classrooms/${editId}`, {
          method: "PUT",
          body: JSON.stringify(payload),
        });
      } else {
        await apiFetch("classrooms", {
          method: "POST",
          body: JSON.stringify(payload),
        });
      }

      resetForm();
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to save classroom");
    }
  };

  const onEdit = (classroom: Classroom) => {
    setEditId(classroom.id);
    setForm({
      building_name: classroom.building_name,
      room_name: classroom.room_name,
      latitude: String(classroom.latitude),
      longitude: String(classroom.longitude),
      note: classroom.note || "",
    });
  };

  const onDelete = async (id: number) => {
    if (!confirm("この教室を削除しますか？")) return;
    try {
      setError(null);
      await apiFetch(`classrooms/${id}`, { method: "DELETE" });
      if (editId === id) {
        resetForm();
      }
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to delete classroom");
    }
  };

  return (
    <>
      <PageHeader title="Classroom Management" onReload={() => void load(true)} isReloading={isReloading} />

      {error ? <div className="error">{error}</div> : null}

      <section className="split">
        <div className="panel">
          <h2 className="panel-title">Classrooms</h2>
          <div className="table-wrap" style={{ maxHeight: 520 }}>
            <table>
              <thead>
                <tr>
                  <th>ID</th>
                  <th>Building</th>
                  <th>Room</th>
                  <th>Latitude</th>
                  <th>Longitude</th>
                  <th />
                </tr>
              </thead>
              <tbody>
                {classrooms.map((classroom) => (
                  <tr
                    key={classroom.id}
                    className="clickable-row"
                    onClick={() => onEdit(classroom)}
                    style={{ background: editId === classroom.id ? "#f9efe7" : undefined }}
                  >
                    <td className="mono">{classroom.id}</td>
                    <td>{classroom.building_name}</td>
                    <td>{classroom.room_name}</td>
                    <td className="mono">{Number(classroom.latitude).toFixed(6)}</td>
                    <td className="mono">{Number(classroom.longitude).toFixed(6)}</td>
                    <td>
                      <button
                        className="warn"
                        onClick={(event) => {
                          event.stopPropagation();
                          void onDelete(classroom.id);
                        }}
                      >
                        削除
                      </button>
                    </td>
                  </tr>
                ))}
                {!classrooms.length ? (
                  <tr>
                    <td colSpan={6}>教室が未登録です</td>
                  </tr>
                ) : null}
              </tbody>
            </table>
          </div>
        </div>

        <div className="panel">
          <h2 className="panel-title">{editId !== null ? `Edit #${editId}` : "Create Classroom"}</h2>
          <form onSubmit={submit} className="toolbar" style={{ flexDirection: "column", alignItems: "stretch" }}>
            <input
              required
              placeholder="Building Name"
              value={form.building_name}
              onChange={(e) => setForm((prev) => ({ ...prev, building_name: e.target.value }))}
            />
            <input
              required
              placeholder="Room Name"
              value={form.room_name}
              onChange={(e) => setForm((prev) => ({ ...prev, room_name: e.target.value }))}
            />
            <div className="toolbar">
              <input
                required
                type="number"
                step="0.0000001"
                value={form.latitude}
                onChange={(e) => setForm((prev) => ({ ...prev, latitude: e.target.value }))}
                placeholder="Latitude"
              />
              <input
                required
                type="number"
                step="0.0000001"
                value={form.longitude}
                onChange={(e) => setForm((prev) => ({ ...prev, longitude: e.target.value }))}
                placeholder="Longitude"
              />
            </div>
            <input
              placeholder="Note"
              value={form.note}
              onChange={(e) => setForm((prev) => ({ ...prev, note: e.target.value }))}
            />

            {validCoordinateInput ? (
              <CoordinatePicker
                latitude={currentLat}
                longitude={currentLon}
                radiusM={20}
                onSelect={(lat, lon) => {
                  setForm((prev) => ({ ...prev, latitude: String(lat), longitude: String(lon) }));
                }}
              />
            ) : (
              <div className="timestamp">座標を入力すると地図選択を使えます</div>
            )}

            <div className="toolbar">
              <button className="primary" type="submit">
                保存
              </button>
              {editId !== null ? (
                <button className="warn" type="button" onClick={() => void onDelete(editId)}>
                  削除
                </button>
              ) : null}
              <button type="button" onClick={resetForm}>
                クリア
              </button>
            </div>
          </form>
        </div>
      </section>

      {kyotoExtensionEnabled ? (
        <section className="panel" style={{ marginTop: 14 }}>
          <h2 className="panel-title">Kyoto-SU Extension: Building Catalog</h2>
          <div className="toolbar">
            <select value={catalogBuildingName} onChange={(e) => setCatalogBuildingName(e.target.value)}>
              <option value="">建物を選択</option>
              {(catalog?.buildings || []).map((item) => (
                <option key={item.building_name} value={item.building_name}>
                  {item.building_name}
                </option>
              ))}
            </select>
            <select value={catalogRoomName} onChange={(e) => setCatalogRoomName(e.target.value)}>
              <option value="">教室を選択</option>
              {catalogRoomOptions.map((room) => (
                <option key={room} value={room}>
                  {room}
                </option>
              ))}
            </select>
            <button type="button" onClick={applyCatalogSelection} disabled={!selectedCatalogBuilding}>
              入力フォームへ反映
            </button>
          </div>
          <div className="mono" style={{ fontSize: "0.82rem", marginTop: 8 }}>
            catalog source: {catalog?.source || "-"} / updated: {catalog?.fetched_at || "-"}
          </div>
        </section>
      ) : null}
    </>
  );
}
