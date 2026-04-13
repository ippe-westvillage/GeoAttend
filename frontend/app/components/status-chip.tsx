import { AttendanceStatus } from "@/lib/types";
import { isAbsentStatus, isPresentStatus } from "@/lib/attendance";

export function StatusChip({ status }: { status?: AttendanceStatus | null }) {
  if (!status) return <span className="badge">-</span>;

  const className = isPresentStatus(status)
    ? "badge present"
    : isAbsentStatus(status)
      ? "badge absent"
      : "badge warn";

  return <span className={className}>{status}</span>;
}
