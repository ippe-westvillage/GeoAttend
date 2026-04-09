"use client";

import { useEffect, useMemo } from "react";
import { Circle, CircleMarker, MapContainer, TileLayer, useMap } from "react-leaflet";

interface Props {
  latitude: number;
  longitude: number;
  accuracyM?: number | null;
}

function Recenter({ center }: { center: [number, number] }) {
  const map = useMap();

  useEffect(() => {
    map.setView(center, 17);
  }, [center, map]);

  return null;
}

export default function CurrentLocationMapClient({ latitude, longitude, accuracyM }: Props) {
  const center = useMemo(() => [latitude, longitude] as [number, number], [latitude, longitude]);
  const radius = useMemo(() => {
    if (!accuracyM || !Number.isFinite(accuracyM) || accuracyM <= 0) return 0;
    return Math.max(accuracyM, 6);
  }, [accuracyM]);

  return (
    <div style={{ borderTop: "1px solid #1f1b19", borderBottom: "1px solid #b9b0a8", padding: "6px 0" }}>
      <MapContainer center={center} zoom={17} style={{ width: "100%", height: 540 }}>
        <TileLayer
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        />
        <Recenter center={center} />
        <CircleMarker center={center} radius={8} pathOptions={{ color: "#d9480f" }} />
        {radius > 0 ? <Circle center={center} radius={radius} pathOptions={{ color: "#0b7285" }} /> : null}
      </MapContainer>
      <div className="timestamp" style={{ marginTop: 6 }}>
        オレンジ点: 取得位置 / 青円: 推定誤差半径
      </div>
    </div>
  );
}
