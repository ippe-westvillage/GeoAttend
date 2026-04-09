"use client";

import { useMemo } from "react";
import { Circle, CircleMarker, MapContainer, TileLayer, useMapEvents } from "react-leaflet";

interface Props {
  latitude: number;
  longitude: number;
  radiusM: number;
  onSelect: (lat: number, lon: number) => void;
}

function ClickSelector({ onSelect }: { onSelect: (lat: number, lon: number) => void }) {
  useMapEvents({
    click(event) {
      const { lat, lng } = event.latlng;
      onSelect(Number(lat.toFixed(7)), Number(lng.toFixed(7)));
    },
  });

  return null;
}

export default function CoordinatePickerClient({
  latitude,
  longitude,
  radiusM,
  onSelect,
}: Props) {
  const center = useMemo(() => [latitude, longitude] as [number, number], [latitude, longitude]);

  return (
    <div style={{ borderTop: "1px solid #1f1b19", borderBottom: "1px solid #b9b0a8", padding: "6px 0" }}>
      <MapContainer center={center} zoom={17} style={{ width: "100%", height: 280 }}>
        <TileLayer
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        />
        <ClickSelector onSelect={onSelect} />
        <CircleMarker center={center} radius={6} pathOptions={{ color: "#1f1b19" }} />
        <Circle center={center} radius={radiusM} pathOptions={{ color: "#0b7285" }} />
      </MapContainer>
      <div className="timestamp" style={{ marginTop: 6 }}>
        地図クリックで座標を選択
      </div>
    </div>
  );
}
