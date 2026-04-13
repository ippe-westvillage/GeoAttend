import { AttendanceStatus } from "@/lib/types";

const PRESENT_SET = new Set<AttendanceStatus>([
  "present",
  "manual_override_present",
  "ondemand",
  "all_ondemand",
]);
const ABSENT_SET = new Set<AttendanceStatus>(["absent", "manual_override_absent"]);

export function isPresentStatus(status?: AttendanceStatus | null): boolean {
  return Boolean(status && PRESENT_SET.has(status));
}

export function isAbsentStatus(status?: AttendanceStatus | null): boolean {
  return Boolean(status && ABSENT_SET.has(status));
}

export function isPresentLikeStatus(status?: AttendanceStatus | null): boolean {
  return isPresentStatus(status);
}
