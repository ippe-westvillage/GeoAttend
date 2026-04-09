"use client";

import { useEffect, useMemo, useState } from "react";

import { CoordinatePicker } from "@/app/components/coordinate-picker";
import { PageHeader } from "@/app/components/page-header";
import { apiFetch } from "@/lib/api";
import { CampusCatalog } from "@/lib/types";

export default function ClassroomsPage() {
  const [catalog, setCatalog] = useState<CampusCatalog | null>(null);
  const [selectedBuildingName, setSelectedBuildingName] = useState<string>("");
  const [editLatitude, setEditLatitude] = useState<number>(35.0722);
  const [editLongitude, setEditLongitude] = useState<number>(135.7587);
  const [error, setError] = useState<string | null>(null);
  const [isReloading, setIsReloading] = useState(false);

  const load = async (forceRefreshCatalog = false, showReloading = false) => {
    if (showReloading) setIsReloading(true);
    try {
      setError(null);
      const catalogData = await apiFetch<CampusCatalog>(
        forceRefreshCatalog ? "classrooms/catalog?force_refresh=true" : "classrooms/catalog",
      );
      setCatalog(catalogData);
      if (!selectedBuildingName && catalogData.buildings.length) {
        setSelectedBuildingName(catalogData.buildings[0].building_name);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load building catalog");
    } finally {
      if (showReloading) setIsReloading(false);
    }
  };

  useEffect(() => {
    void load();
  }, []);

  const selectedBuilding = useMemo(() => {
    if (!catalog || !selectedBuildingName) return null;
    return catalog.buildings.find((building) => building.building_name === selectedBuildingName) || null;
  }, [catalog, selectedBuildingName]);

  useEffect(() => {
    if (!selectedBuilding) return;
    setEditLatitude(Number(selectedBuilding.latitude));
    setEditLongitude(Number(selectedBuilding.longitude));
  }, [selectedBuilding]);

  const selectedRooms = selectedBuildingName ? catalog?.rooms_by_building[selectedBuildingName] || [] : [];
  const coordinatesMatchSelected = useMemo(() => {
    if (!selectedBuilding) return false;
    const epsilon = 0.0000001;
    return (
      Math.abs(Number(editLatitude) - Number(selectedBuilding.latitude)) < epsilon &&
      Math.abs(Number(editLongitude) - Number(selectedBuilding.longitude)) < epsilon
    );
  }, [editLatitude, editLongitude, selectedBuilding]);
  const isAlreadyInitial = Boolean(selectedBuilding && !selectedBuilding.is_overridden && coordinatesMatchSelected);

  const selectBuilding = (buildingName: string) => {
    setSelectedBuildingName(buildingName);
  };

  const saveCoordinates = async () => {
    if (!selectedBuildingName) return;
    try {
      setError(null);
      await apiFetch(`classrooms/buildings/${encodeURIComponent(selectedBuildingName)}/coordinates`, {
        method: "PUT",
        body: JSON.stringify({
          latitude: Number(editLatitude),
          longitude: Number(editLongitude),
        }),
      });
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to save building coordinates");
    }
  };

  const resetCoordinates = async () => {
    if (!selectedBuildingName) return;
    try {
      setError(null);
      await apiFetch(`classrooms/buildings/${encodeURIComponent(selectedBuildingName)}/coordinates`, {
        method: "DELETE",
      });
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to reset building coordinates");
    }
  };

  return (
    <>
      <PageHeader title="Classroom Management" />
      <div className="toolbar">
        <button onClick={() => void load(true, true)} disabled={isReloading}>
          {isReloading ? "再読込中..." : "再読込"}
        </button>
      </div>

      {error ? <div className="error">{error}</div> : null}

      <section className="split">
        <div className="panel">
          <h2 className="panel-title">Saved Buildings</h2>
          <div className="table-wrap" style={{ maxHeight: 360 }}>
            <table>
              <thead>
                <tr>
                  <th>Building</th>
                  <th>Latitude</th>
                  <th>Longitude</th>
                  <th>Ops</th>
                </tr>
              </thead>
              <tbody>
                {(catalog?.buildings || []).map((building) => (
                  <tr
                    key={building.building_name}
                    style={{
                      background: selectedBuildingName === building.building_name ? "#f9efe7" : undefined,
                    }}
                  >
                    <td>{building.building_name}</td>
                    <td className="mono">{Number(building.latitude).toFixed(6)}</td>
                    <td className="mono">{Number(building.longitude).toFixed(6)}</td>
                    <td>
                      <button type="button" onClick={() => selectBuilding(building.building_name)}>
                        表示
                      </button>
                    </td>
                  </tr>
                ))}
                {!catalog?.buildings?.length ? (
                  <tr>
                    <td colSpan={4}>建物データがありません</td>
                  </tr>
                ) : null}
              </tbody>
            </table>
          </div>

          <h3 className="panel-title" style={{ marginTop: 12 }}>
            Rooms in {selectedBuildingName || "-"}
          </h3>
          <div className="table-wrap" style={{ maxHeight: 260 }}>
            <table>
              <thead>
                <tr>
                  <th>Room Name</th>
                </tr>
              </thead>
              <tbody>
                {selectedRooms.map((roomName) => (
                  <tr key={roomName}>
                    <td>{roomName}</td>
                  </tr>
                ))}
                {!selectedRooms.length ? (
                  <tr>
                    <td>教室がありません</td>
                  </tr>
                ) : null}
              </tbody>
            </table>
          </div>

          <div className="mono" style={{ fontSize: "0.82rem", marginTop: 10 }}>
            catalog source: {catalog?.source || "-"} / updated: {catalog?.fetched_at || "-"}
          </div>
        </div>

        <div className="panel">
          <h2 className="panel-title">Building Map & Coordinates</h2>
          {selectedBuildingName ? (
            <>
              <div style={{ marginBottom: 8 }}>{selectedBuildingName}</div>
              <CoordinatePicker
                latitude={Number(editLatitude)}
                longitude={Number(editLongitude)}
                radiusM={20}
                onSelect={(lat, lon) => {
                  setEditLatitude(lat);
                  setEditLongitude(lon);
                }}
              />

              <div className="toolbar" style={{ marginTop: 10 }}>
                <input
                  type="number"
                  step="0.0000001"
                  value={editLatitude}
                  onChange={(e) => setEditLatitude(Number(e.target.value))}
                />
                <input
                  type="number"
                  step="0.0000001"
                  value={editLongitude}
                  onChange={(e) => setEditLongitude(Number(e.target.value))}
                />
              </div>

              <div className="toolbar">
                <button className="primary" onClick={() => void saveCoordinates()}>
                  座標を保存
                </button>
                <button
                  onClick={() => void resetCoordinates()}
                  disabled={isAlreadyInitial}
                  title={isAlreadyInitial ? "すでに初期値です" : undefined}
                >
                  座標を初期値に戻す
                </button>
              </div>
            </>
          ) : (
            <div>建物を選択してください</div>
          )}
        </div>
      </section>
    </>
  );
}
