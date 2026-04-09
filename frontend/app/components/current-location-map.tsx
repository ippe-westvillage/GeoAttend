"use client";

import dynamic from "next/dynamic";

const DynamicCurrentLocationMap = dynamic(() => import("./current-location-map-client"), {
  ssr: false,
});

interface Props {
  latitude: number;
  longitude: number;
  accuracyM?: number | null;
}

export function CurrentLocationMap(props: Props) {
  return <DynamicCurrentLocationMap {...props} />;
}
