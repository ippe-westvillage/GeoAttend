import { AttendanceStatus } from "@/lib/types";

const PRESENT_SET: AttendanceStatus[] = ["present", "manual_override_present", "ondemand", "all_ondemand"];
const ABSENT_SET: AttendanceStatus[] = ["absent", "manual_override_absent"];

export function StatusChip({ status }: { status?: AttendanceStatus | null }) {
  if (!status) return <span className="badge">-</span>;

  const className = PRESENT_SET.includes(status)
    ? "badge present"
    : ABSENT_SET.includes(status)
      ? "badge absent"
      : "badge warn";

  return <span className={className}>{status}</span>;
}
