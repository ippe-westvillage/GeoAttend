import { AttendanceStatus } from "@/lib/types";

const PRESENT_SET = new Set<AttendanceStatus>(["present", "manual_override_present"]);
const ONDEMAND_SET = new Set<AttendanceStatus>(["ondemand", "all_ondemand", "manual_override_ondemand"]);
const ABSENT_SET = new Set<AttendanceStatus>(["absent", "manual_override_absent"]);

export function isPresentStatus(status?: AttendanceStatus | null): boolean {
  return Boolean(status && PRESENT_SET.has(status));
}

export function isOndemandStatus(status?: AttendanceStatus | null): boolean {
  return Boolean(status && ONDEMAND_SET.has(status));
}

export function isAbsentStatus(status?: AttendanceStatus | null): boolean {
  return Boolean(status && ABSENT_SET.has(status));
}

export function isPresentLikeStatus(status?: AttendanceStatus | null): boolean {
  return isPresentStatus(status) || isOndemandStatus(status);
}

export function attendanceStatusLabel(status?: AttendanceStatus | null): string {
  switch (status) {
    case "present":
    case "manual_override_present":
      return "出席";
    case "absent":
    case "manual_override_absent":
      return "欠席";
    case "ondemand":
    case "all_ondemand":
      return "オンデマンド";
    case "manual_override_ondemand":
      return "オンデマンド受講";
    case "gps_failed":
      return "GPS失敗";
    case "not_applicable":
      return "対象外";
    case "needs_review":
      return "要確認";
    default:
      return status || "-";
  }
}
