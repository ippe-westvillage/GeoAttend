import { AttendanceStatus } from "@/lib/types";
import { attendanceStatusLabel, isAbsentStatus, isOndemandStatus, isPresentStatus } from "@/lib/attendance";

export function StatusChip({ status }: { status?: AttendanceStatus | null }) {
  if (!status) return <span className="badge">-</span>;

  const className = isPresentStatus(status)
    ? "badge present"
    : isOndemandStatus(status)
      ? "badge ondemand"
    : isAbsentStatus(status)
      ? "badge absent"
      : "badge warn";

  return <span className={className}>{attendanceStatusLabel(status)}</span>;
}
