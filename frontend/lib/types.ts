export type Semester = "spring" | "fall";

export type AttendanceStatus =
  | "present"
  | "absent"
  | "ondemand"
  | "all_ondemand"
  | "gps_failed"
  | "manual_override_present"
  | "manual_override_absent"
  | "manual_override_ondemand"
  | "not_applicable"
  | "needs_review";

export interface Classroom {
  id: number;
  building_name: string;
  room_name: string;
  latitude: number;
  longitude: number;
  note?: string | null;
}

export interface BuildingCatalogItem {
  building_name: string;
  latitude: number;
  longitude: number;
  map_link_url: string;
  is_overridden: boolean;
}

export interface CampusCatalog {
  source: string;
  fetched_at: string;
  buildings: BuildingCatalogItem[];
  rooms_by_building: Record<string, string[]>;
}

export interface SyllabusOption {
  value: string;
  label: string;
}

export interface SyllabusFilterOptions {
  rishuu_nendo_options: SyllabusOption[];
  kaikou_gakubu_options: SyllabusOption[];
  kaikouki_options: SyllabusOption[];
  haitou_nenji_options: SyllabusOption[];
}

export interface SyllabusCourse {
  opening_term: string;
  weekday_period: string;
  faculty: string;
  course_name: string;
  assigned_year: string;
  instructors: string[];
  syllabus_url?: string | null;
}

export interface ExtensionInfo {
  key: string;
  label: string;
  description: string;
  capabilities: string[];
  enabled: boolean;
}

export interface PeriodDefinition {
  id: number;
  period_number: number;
  start_time: string;
  end_time: string;
}

export interface Course {
  id: number;
  course_name: string;
  semester: Semester;
  weekday: number;
  period: number;
  period_count: number;
  classroom_id?: number | null;
  is_all_ondemand: boolean;
  is_auto_schedule_enabled: boolean;
  total_sessions: number;
  classroom?: Classroom | null;
}

export interface CourseSession {
  id: number;
  course_id: number;
  session_number: number;
  session_date?: string | null;
  period_number?: number | null;
  is_ondemand: boolean;
  is_intensive: boolean;
  intensive_group_code?: string | null;
  status_note?: string | null;
}

export interface CalendarOverride {
  id: number;
  target_date: string;
  actual_weekday: number;
  applied_weekday: number;
  note?: string | null;
}

export interface CalendarLongBreak {
  name: string;
  start_date: string;
  end_date: string;
  note?: string | null;
}

export interface CalendarClassTerm {
  semester: Semester;
  start_date: string;
  end_date: string;
  note?: string | null;
}

export interface CalendarConfig {
  week_start: "sunday" | "monday";
  long_breaks: CalendarLongBreak[];
  class_terms: CalendarClassTerm[];
}

export interface CalendarClosedDay {
  target_date: string;
  reason_type: "national_holiday" | "long_break" | "out_of_term";
  label: string;
}

export interface AttendanceCheckPoint {
  id: number;
  location_check_id: number;
  distance_m?: number | null;
  within_radius: boolean;
  point_status: string;
  reason_text: string;
  created_at: string;
}

export interface AttendanceJudgement {
  id: number;
  course_session_id: number;
  auto_status: AttendanceStatus;
  final_status?: AttendanceStatus | null;
  attend_status: AttendanceStatus;
  nearest_distance_m?: number | null;
  reason_text: string;
  decided_by?: string | null;
  decided_at?: string | null;
  course_session?: CourseSession & { course?: Course };
  check_points: AttendanceCheckPoint[];
}

export interface SystemSetting {
  id: number;
  key: string;
  value: string;
  updated_at: string;
}
