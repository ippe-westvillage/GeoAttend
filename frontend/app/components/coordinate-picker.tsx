"use client";

import dynamic from "next/dynamic";

const DynamicPicker = dynamic(() => import("./coordinate-picker-client"), { ssr: false });

interface Props {
  latitude: number;
  longitude: number;
  radiusM: number;
  onSelect: (lat: number, lon: number) => void;
}

export function CoordinatePicker(props: Props) {
  return <DynamicPicker {...props} />;
}
