"use client";

import { useEffect, useState } from "react";

type PageHeaderProps = {
  title: string;
  onReload?: () => void;
  isReloading?: boolean;
};

export function PageHeader({ title, onReload, isReloading = false }: PageHeaderProps) {
  const [timestamp, setTimestamp] = useState<string>("-");

  useEffect(() => {
    setTimestamp(new Date().toLocaleString("ja-JP"));
  }, []);

  return (
    <div className="main-header">
      <div className="main-header-left">
        {onReload ? (
          <button type="button" className="page-title-btn" onClick={onReload} disabled={isReloading}>
            {title}
          </button>
        ) : (
          <h1 className="page-title">{title}</h1>
        )}
        {onReload && isReloading ? <span className="timestamp">再読込中...</span> : null}
      </div>
      <span className="timestamp">{timestamp}</span>
    </div>
  );
}
