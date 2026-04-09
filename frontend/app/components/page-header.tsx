"use client";

import { useEffect, useState } from "react";

export function PageHeader({ title }: { title: string }) {
  const [timestamp, setTimestamp] = useState<string>("-");

  useEffect(() => {
    setTimestamp(new Date().toLocaleString("ja-JP"));
  }, []);

  return (
    <div className="main-header">
      <h1 className="page-title">{title}</h1>
      <span className="timestamp">{timestamp}</span>
    </div>
  );
}
