"use client";

import { FormEvent, useEffect, useMemo, useState } from "react";

import { PageHeader } from "@/app/components/page-header";
import {
  attendanceStatusLabel,
  isAbsentStatus,
  isOndemandStatus,
  isPresentLikeStatus,
  isPresentStatus,
} from "@/lib/attendance";
import { apiFetch, weekdayLabel } from "@/lib/api";
import {
  AttendanceJudgement,
  AttendanceStatus,
  CalendarClassTerm,
  CalendarClosedDay,
  CalendarConfig,
  CalendarLongBreak,
  CalendarOverride,
  Course,
  CourseSession,
  PeriodDefinition,
  Semester,
} from "@/lib/types";

type TabKey = "visual" | "manage";
type WeekStart = "sunday" | "monday";

type SessionFormState = {
  course_id: string;
  session_number: number;
  session_date: string;
  period_number: string;
  is_ondemand: boolean;
  is_intensive: boolean;
  intensive_group_code: string;
  status_note: string;
};

type LongBreakFormState = {
  name: string;
  start_date: string;
  end_date: string;
  note: string;
};

type ClassTermFormState = {
  semester: Semester;
  start_date: string;
  end_date: string;
  note: string;
};

type CalendarDisplaySession = {
  key: string;
  source: "session" | "course";
  session_id: number | null;
  course_id: number;
  period_numbers: number[];
  period_label: string;
  session_number: number | null;
  is_ondemand: boolean;
  is_intensive: boolean;
  intensive_group_code: string | null;
  status_note: string | null;
  attend_status: AttendanceStatus | null;
};

type SemesterProjectionRange = {
  key: string;
  semester: Semester;
  start_key: string;
  end_key: string;
};

const WEEK_LABELS: Record<WeekStart, string[]> = {
  sunday: ["日", "月", "火", "水", "木", "金", "土"],
  monday: ["月", "火", "水", "木", "金", "土", "日"],
};
const EXPECTED_ATTENDANCE_SESSIONS = 14;
const CALENDAR_ATTENDANCE_CANDIDATES: Array<{ value: AttendanceStatus; label: string }> = [
  { value: "manual_override_present", label: "出席" },
  { value: "manual_override_absent", label: "欠席" },
  { value: "manual_override_ondemand", label: "オンデマンド受講" },
];

const DEFAULT_CALENDAR_CONFIG: CalendarConfig = {
  week_start: "sunday",
  long_breaks: [],
  class_terms: [],
};

function dateKeyFromDate(date: Date): string {
  const year = date.getFullYear();
  const month = String(date.getMonth() + 1).padStart(2, "0");
  const day = String(date.getDate()).padStart(2, "0");
  return `${year}-${month}-${day}`;
}

function dateFromKey(dateKey: string): Date {
  const [year, month, day] = dateKey.split("-").map((value) => Number(value));
  return new Date(year, month - 1, day);
}

function enumerateDateKeys(startKey: string, endKey: string): string[] {
  const result: string[] = [];
  const cursor = dateFromKey(startKey);
  const end = dateFromKey(endKey);
  while (cursor <= end) {
    result.push(dateKeyFromDate(cursor));
    cursor.setDate(cursor.getDate() + 1);
  }
  return result;
}

function startOfMonth(date: Date): Date {
  return new Date(date.getFullYear(), date.getMonth(), 1);
}

function shiftMonth(date: Date, amount: number): Date {
  return new Date(date.getFullYear(), date.getMonth() + amount, 1);
}

function weekdayIndexMondayFirst(date: Date): number {
  return (date.getDay() + 6) % 7;
}

function calendarColumnIndex(date: Date, weekStart: WeekStart): number {
  return weekStart === "sunday" ? date.getDay() : weekdayIndexMondayFirst(date);
}

function semesterForDate(date: Date): Semester {
  const month = date.getMonth() + 1;
  return month >= 4 && month <= 9 ? "spring" : "fall";
}

function semesterProjectionWindowForDate(date: Date): SemesterProjectionRange {
  const year = date.getFullYear();
  const month = date.getMonth() + 1;
  if (month >= 4 && month <= 9) {
    return {
      key: `spring-${year}`,
      semester: "spring",
      start_key: `${year}-04-01`,
      end_key: `${year}-09-30`,
    };
  }
  if (month >= 10) {
    return {
      key: `fall-${year}`,
      semester: "fall",
      start_key: `${year}-10-01`,
      end_key: `${year + 1}-03-31`,
    };
  }
  return {
    key: `fall-${year - 1}`,
    semester: "fall",
    start_key: `${year - 1}-10-01`,
    end_key: `${year}-03-31`,
  };
}

function coursePeriodEnd(course: Course): number {
  return course.period + course.period_count - 1;
}

function coursePeriodNumbers(course: Course): number[] {
  const end = coursePeriodEnd(course);
  const numbers: number[] = [];
  for (let period = course.period; period <= end; period += 1) {
    numbers.push(period);
  }
  return numbers;
}

function coursePeriodLabel(course: Course): string {
  const end = coursePeriodEnd(course);
  if (end <= course.period) return `${course.period}`;
  return `${course.period}-${end}`;
}

function maxDateKey(a: string, b: string): string {
  return a > b ? a : b;
}

function createSessionEmpty(sessionDate: string): SessionFormState {
  return {
    course_id: "",
    session_number: 1,
    session_date: sessionDate,
    period_number: "",
    is_ondemand: false,
    is_intensive: false,
    intensive_group_code: "",
    status_note: "",
  };
}

function createLongBreakEmpty(dateKey: string): LongBreakFormState {
  return {
    name: "",
    start_date: dateKey,
    end_date: dateKey,
    note: "",
  };
}

function createClassTermEmpty(dateKey: string): ClassTermFormState {
  return {
    semester: semesterForDate(dateFromKey(dateKey)),
    start_date: dateKey,
    end_date: dateKey,
    note: "",
  };
}

function normalizeLongBreaks(longBreaks: CalendarLongBreak[]): CalendarLongBreak[] {
  return [...longBreaks].sort((a, b) => {
    if (a.start_date !== b.start_date) return a.start_date.localeCompare(b.start_date);
    if (a.end_date !== b.end_date) return a.end_date.localeCompare(b.end_date);
    return a.name.localeCompare(b.name);
  });
}

function normalizeClassTerms(classTerms: CalendarClassTerm[]): CalendarClassTerm[] {
  return [...classTerms].sort((a, b) => {
    if (a.semester !== b.semester) return a.semester.localeCompare(b.semester);
    if (a.start_date !== b.start_date) return a.start_date.localeCompare(b.start_date);
    if (a.end_date !== b.end_date) return a.end_date.localeCompare(b.end_date);
    return (a.note || "").localeCompare(b.note || "");
  });
}

function closedDayPriority(item: CalendarClosedDay): number {
  if (item.reason_type === "out_of_term") return 0;
  if (item.reason_type === "long_break") return 1;
  return 2;
}

function buildClosedDaysByDate(closedDays: CalendarClosedDay[]): Map<string, CalendarClosedDay[]> {
  const map = new Map<string, CalendarClosedDay[]>();
  for (const item of closedDays) {
    const list = map.get(item.target_date) || [];
    list.push(item);
    map.set(item.target_date, list);
  }

  for (const [dateKey, list] of map.entries()) {
    list.sort((a, b) => {
      const priorityA = closedDayPriority(a);
      const priorityB = closedDayPriority(b);
      if (priorityA !== priorityB) return priorityA - priorityB;
      return a.label.localeCompare(b.label);
    });
    map.set(dateKey, list);
  }

  return map;
}

function buildMonthData(viewMonth: Date, weekStart: WeekStart) {
  const first = startOfMonth(viewMonth);
  const last = new Date(first.getFullYear(), first.getMonth() + 1, 0);

  const firstIndex = calendarColumnIndex(first, weekStart);
  const lastIndex = calendarColumnIndex(last, weekStart);

  const start = new Date(first);
  start.setDate(first.getDate() - firstIndex);

  const end = new Date(last);
  end.setDate(last.getDate() + (6 - lastIndex));

  const weeks: Date[][] = [];
  const cursor = new Date(start);

  while (cursor <= end) {
    const week: Date[] = [];
    for (let i = 0; i < 7; i += 1) {
      week.push(new Date(cursor));
      cursor.setDate(cursor.getDate() + 1);
    }
    weeks.push(week);
  }

  return {
    weeks,
    month: first.getMonth(),
    year: first.getFullYear(),
    startDate: start,
    endDate: end,
    startKey: dateKeyFromDate(start),
    endKey: dateKeyFromDate(end),
  };
}

function attendanceLabel(status?: AttendanceStatus | null): string {
  if (!status) return "未判定";
  return attendanceStatusLabel(status);
}

function attendanceClassName(status?: AttendanceStatus | null): string {
  if (isPresentStatus(status)) return "calendar-attend-present";
  if (isOndemandStatus(status)) return "calendar-attend-ondemand";
  if (isAbsentStatus(status)) return "calendar-attend-absent";
  return "";
}

function normalizeManualAttendanceStatus(status?: AttendanceStatus | null): AttendanceStatus {
  if (isAbsentStatus(status)) return "manual_override_absent";
  if (isOndemandStatus(status)) return "manual_override_ondemand";
  return "manual_override_present";
}

const OVERRIDE_EMPTY = {
  target_date: dateKeyFromDate(new Date()),
  actual_weekday: new Date().getDay() === 0 ? 6 : new Date().getDay() - 1,
  applied_weekday: 0,
  note: "",
};

export default function CalendarPage() {
  const todayKey = dateKeyFromDate(new Date());

  const [activeTab, setActiveTab] = useState<TabKey>("visual");
  const [viewMonth, setViewMonth] = useState(startOfMonth(new Date()));
  const [selectedDate, setSelectedDate] = useState(todayKey);

  const [overrides, setOverrides] = useState<CalendarOverride[]>([]);
  const [sessions, setSessions] = useState<CourseSession[]>([]);
  const [courses, setCourses] = useState<Course[]>([]);
  const [judgements, setJudgements] = useState<AttendanceJudgement[]>([]);
  const [periods, setPeriods] = useState<PeriodDefinition[]>([]);
  const [calendarConfig, setCalendarConfig] = useState<CalendarConfig>(DEFAULT_CALENDAR_CONFIG);
  const [closedDays, setClosedDays] = useState<CalendarClosedDay[]>([]);
  const [termClosedDays, setTermClosedDays] = useState<CalendarClosedDay[]>([]);
  const [projectionClosedDays, setProjectionClosedDays] = useState<CalendarClosedDay[]>([]);

  const [overrideForm, setOverrideForm] = useState(OVERRIDE_EMPTY);
  const [sessionForm, setSessionForm] = useState<SessionFormState>(createSessionEmpty(todayKey));
  const [calendarSessionForm, setCalendarSessionForm] = useState<SessionFormState>(createSessionEmpty(todayKey));
  const [longBreakForm, setLongBreakForm] = useState<LongBreakFormState>(createLongBreakEmpty(todayKey));
  const [classTermForm, setClassTermForm] = useState<ClassTermFormState>(createClassTermEmpty(todayKey));

  const [error, setError] = useState<string | null>(null);
  const [isReloading, setIsReloading] = useState(false);
  const [calendarAttendDrafts, setCalendarAttendDrafts] = useState<Record<string, AttendanceStatus>>({});
  const [savingAttendanceKey, setSavingAttendanceKey] = useState<string | null>(null);

  const load = async (showReloading = false) => {
    if (showReloading) setIsReloading(true);
    try {
      setError(null);
      const [overrideData, sessionData, courseData, judgementData, configData, periodData] = await Promise.all([
        apiFetch<CalendarOverride[]>("calendar/overrides"),
        apiFetch<CourseSession[]>("calendar/sessions"),
        apiFetch<Course[]>("courses"),
        apiFetch<AttendanceJudgement[]>("attendance/judgements"),
        apiFetch<CalendarConfig>("calendar/config"),
        apiFetch<PeriodDefinition[]>("periods"),
      ]);
      setOverrides(overrideData);
      setSessions(sessionData);
      setCourses(courseData);
      setJudgements(judgementData);
      setCalendarConfig(configData);
      setPeriods(periodData);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load calendar data");
    } finally {
      if (showReloading) setIsReloading(false);
    }
  };

  useEffect(() => {
    void load();
  }, []);

  useEffect(() => {
    setCalendarSessionForm((prev) => ({
      ...prev,
      session_date: selectedDate,
    }));
  }, [selectedDate]);

  const monthData = useMemo(
    () => buildMonthData(viewMonth, calendarConfig.week_start),
    [viewMonth, calendarConfig.week_start],
  );

  const periodNumbers = useMemo(() => {
    const numbers = periods.map((item) => item.period_number).sort((a, b) => a - b);
    if (numbers.length > 0) {
      return numbers;
    }
    return [1, 2, 3, 4, 5];
  }, [periods]);

  const loadClosedDays = async (startDate: string, endDate: string) => {
    try {
      setError(null);
      const query = new URLSearchParams({ start_date: startDate, end_date: endDate }).toString();
      const data = await apiFetch<CalendarClosedDay[]>(`calendar/closed-days?${query}`);
      setClosedDays(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load closed days");
      setClosedDays([]);
    }
  };

  useEffect(() => {
    void loadClosedDays(monthData.startKey, monthData.endKey);
  }, [monthData.startKey, monthData.endKey]);

  const projectionRanges = useMemo(() => {
    const map = new Map<string, SemesterProjectionRange>();
    for (const week of monthData.weeks) {
      for (const date of week) {
        const dateKey = dateKeyFromDate(date);
        const window = semesterProjectionWindowForDate(date);
        const current = map.get(window.key);
        if (!current) {
          map.set(window.key, {
            ...window,
            end_key: dateKey,
          });
          continue;
        }
        map.set(window.key, {
          ...current,
          end_key: maxDateKey(current.end_key, dateKey),
        });
      }
    }
    return Array.from(map.values());
  }, [monthData.weeks]);

  useEffect(() => {
    if (!projectionRanges.length) {
      setProjectionClosedDays([]);
      return;
    }

    let canceled = false;
    const run = async () => {
      try {
        const responses = await Promise.all(
          projectionRanges.map((range) => {
            const query = new URLSearchParams({
              start_date: range.start_key,
              end_date: range.end_key,
            }).toString();
            return apiFetch<CalendarClosedDay[]>(`calendar/closed-days?${query}`);
          }),
        );
        if (canceled) return;

        const merged = new Map<string, CalendarClosedDay>();
        for (const items of responses) {
          for (const item of items) {
            merged.set(`${item.target_date}-${item.reason_type}-${item.label}`, item);
          }
        }
        setProjectionClosedDays(Array.from(merged.values()));
      } catch {
        if (canceled) return;
        setProjectionClosedDays([]);
      }
    };

    void run();
    return () => {
      canceled = true;
    };
  }, [projectionRanges]);

  const loadTermClosedDays = async (config: CalendarConfig) => {
    const classTerms = normalizeClassTerms(config.class_terms);
    if (!classTerms.length) {
      setTermClosedDays([]);
      return;
    }

    try {
      setError(null);
      const responses = await Promise.all(
        classTerms.map((term) => {
          const query = new URLSearchParams({
            start_date: term.start_date,
            end_date: term.end_date,
          }).toString();
          return apiFetch<CalendarClosedDay[]>(`calendar/closed-days?${query}`);
        }),
      );

      const merged = new Map<string, CalendarClosedDay>();
      for (const items of responses) {
        for (const item of items) {
          merged.set(`${item.target_date}-${item.reason_type}-${item.label}`, item);
        }
      }
      setTermClosedDays(Array.from(merged.values()));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load term closed days");
      setTermClosedDays([]);
    }
  };

  useEffect(() => {
    void loadTermClosedDays(calendarConfig);
  }, [calendarConfig.class_terms]);

  const saveCalendarConfig = async (nextConfig: CalendarConfig, errorMessage: string) => {
    try {
      setError(null);
      const payload: CalendarConfig = {
        week_start: nextConfig.week_start,
        long_breaks: normalizeLongBreaks(nextConfig.long_breaks),
        class_terms: normalizeClassTerms(nextConfig.class_terms),
      };
      const saved = await apiFetch<CalendarConfig>("calendar/config", {
        method: "PUT",
        body: JSON.stringify(payload),
      });
      setCalendarConfig(saved);
      await loadClosedDays(monthData.startKey, monthData.endKey);
    } catch (err) {
      setError(err instanceof Error ? err.message : errorMessage);
    }
  };

  const createSession = async (
    form: SessionFormState,
    reset: (currentSessionDate: string) => void,
    errorMessage: string,
  ) => {
    try {
      setError(null);
      await apiFetch("calendar/sessions", {
        method: "POST",
        body: JSON.stringify({
          ...form,
          course_id: Number(form.course_id),
          session_number: Number(form.session_number),
          period_number: form.period_number ? Number(form.period_number) : null,
          intensive_group_code: form.intensive_group_code || null,
          status_note: form.status_note || null,
        }),
      });
      reset(form.session_date);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : errorMessage);
    }
  };

  const submitOverride = async (event: FormEvent) => {
    event.preventDefault();
    try {
      setError(null);
      await apiFetch("calendar/overrides", {
        method: "POST",
        body: JSON.stringify({
          ...overrideForm,
          actual_weekday: Number(overrideForm.actual_weekday),
          applied_weekday: Number(overrideForm.applied_weekday),
        }),
      });
      setOverrideForm(OVERRIDE_EMPTY);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create override");
    }
  };

  const deleteOverride = async (id: number) => {
    if (!confirm("この振替設定を削除しますか？")) return;
    try {
      setError(null);
      await apiFetch(`calendar/overrides/${id}`, { method: "DELETE" });
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to delete override");
    }
  };

  const submitSession = async (event: FormEvent) => {
    event.preventDefault();
    await createSession(
      sessionForm,
      (currentSessionDate) => setSessionForm(createSessionEmpty(currentSessionDate)),
      "Failed to create session",
    );
  };

  const submitSessionFromCalendar = async (event: FormEvent) => {
    event.preventDefault();
    await createSession(
      calendarSessionForm,
      (currentSessionDate) =>
        setCalendarSessionForm((prev) => ({
          ...prev,
          session_date: currentSessionDate,
        })),
      "Failed to create session from calendar",
    );
  };

  const deleteSession = async (id: number) => {
    if (!confirm("この授業回を削除しますか？")) return;
    try {
      setError(null);
      await apiFetch(`calendar/sessions/${id}`, { method: "DELETE" });
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to delete session");
    }
  };

  const submitWeekStart = async (event: FormEvent) => {
    event.preventDefault();
    await saveCalendarConfig(calendarConfig, "Failed to update calendar week start");
  };

  const submitLongBreak = async (event: FormEvent) => {
    event.preventDefault();
    if (longBreakForm.start_date > longBreakForm.end_date) {
      setError("長期休みの開始日は終了日以前にしてください");
      return;
    }

    const nextBreak: CalendarLongBreak = {
      name: longBreakForm.name.trim(),
      start_date: longBreakForm.start_date,
      end_date: longBreakForm.end_date,
      note: longBreakForm.note.trim() || null,
    };

    if (!nextBreak.name) {
      setError("長期休み名を入力してください");
      return;
    }

    await saveCalendarConfig(
      {
        ...calendarConfig,
        long_breaks: [...calendarConfig.long_breaks, nextBreak],
      },
      "Failed to add long break",
    );

    setLongBreakForm(createLongBreakEmpty(longBreakForm.end_date));
  };

  const submitClassTerm = async (event: FormEvent) => {
    event.preventDefault();
    if (classTermForm.start_date > classTermForm.end_date) {
      setError("授業期間の開始日は終了日以前にしてください");
      return;
    }

    const nextTerm: CalendarClassTerm = {
      semester: classTermForm.semester,
      start_date: classTermForm.start_date,
      end_date: classTermForm.end_date,
      note: classTermForm.note.trim() || null,
    };

    await saveCalendarConfig(
      {
        ...calendarConfig,
        class_terms: [...calendarConfig.class_terms, nextTerm],
      },
      "Failed to add class term",
    );

    setClassTermForm(createClassTermEmpty(classTermForm.end_date));
  };

  const deleteLongBreak = async (index: number) => {
    if (!confirm("この長期休み設定を削除しますか？")) return;

    const nextBreaks = calendarConfig.long_breaks.filter((_, idx) => idx !== index);
    await saveCalendarConfig(
      {
        ...calendarConfig,
        long_breaks: nextBreaks,
      },
      "Failed to delete long break",
    );
  };

  const deleteClassTerm = async (index: number) => {
    if (!confirm("この授業期間設定を削除しますか？")) return;
    const nextTerms = normalizeClassTerms(calendarConfig.class_terms).filter((_, idx) => idx !== index);
    await saveCalendarConfig(
      {
        ...calendarConfig,
        class_terms: nextTerms,
      },
      "Failed to delete class term",
    );
  };

  const coursesById = useMemo(() => {
    const map = new Map<number, Course>();
    for (const course of courses) {
      map.set(course.id, course);
    }
    return map;
  }, [courses]);

  const courseName = (courseId: number) => coursesById.get(courseId)?.course_name || `#${courseId}`;

  const judgementBySessionId = useMemo(() => {
    const map = new Map<number, AttendanceJudgement>();
    for (const judgement of judgements) {
      map.set(judgement.course_session_id, judgement);
    }
    return map;
  }, [judgements]);

  const explicitSessionsByDate = useMemo(() => {
    const map = new Map<string, CourseSession[]>();
    for (const session of sessions) {
      if (!session.session_date) continue;
      const list = map.get(session.session_date) || [];
      list.push(session);
      map.set(session.session_date, list);
    }

    for (const [key, list] of map.entries()) {
      list.sort((a, b) => {
        const courseA = coursesById.get(a.course_id);
        const courseB = coursesById.get(b.course_id);
        const periodA = a.period_number ?? courseA?.period ?? 99;
        const periodB = b.period_number ?? courseB?.period ?? 99;
        if (periodA !== periodB) return periodA - periodB;
        if (a.course_id !== b.course_id) return a.course_id - b.course_id;
        return a.session_number - b.session_number;
      });
      map.set(key, list);
    }

    return map;
  }, [sessions, coursesById]);

  const unscheduledSessions = useMemo(
    () => sessions.filter((session) => !session.session_date),
    [sessions],
  );

  const overridesByDate = useMemo(() => {
    const map = new Map<string, CalendarOverride>();
    for (const override of overrides) {
      map.set(override.target_date, override);
    }
    return map;
  }, [overrides]);

  const closedDaysByDate = useMemo(() => buildClosedDaysByDate(closedDays), [closedDays]);
  const termClosedDaysByDate = useMemo(() => buildClosedDaysByDate(termClosedDays), [termClosedDays]);
  const projectionClosedDaysByDate = useMemo(
    () => buildClosedDaysByDate(projectionClosedDays),
    [projectionClosedDays],
  );

  const projectionDateKeysBySemester = useMemo(() => {
    const map = new Map<Semester, string[]>([
      ["spring", []],
      ["fall", []],
    ]);
    for (const range of projectionRanges) {
      const next = map.get(range.semester) || [];
      next.push(...enumerateDateKeys(range.start_key, range.end_key));
      map.set(range.semester, next);
    }
    for (const [semester, keys] of map.entries()) {
      const uniq = Array.from(new Set(keys)).sort((a, b) => a.localeCompare(b));
      map.set(semester, uniq);
    }
    return map;
  }, [projectionRanges]);

  const primaryClosedDayByDate = useMemo(() => {
    const map = new Map<string, CalendarClosedDay>();
    for (const [dateKey, list] of closedDaysByDate.entries()) {
      if (list.length > 0) {
        map.set(dateKey, list[0]);
      }
    }
    return map;
  }, [closedDaysByDate]);

  const classTermsBySemester = useMemo(() => {
    const map = new Map<Semester, CalendarClassTerm[]>([
      ["spring", []],
      ["fall", []],
    ]);
    for (const term of normalizeClassTerms(calendarConfig.class_terms)) {
      map.get(term.semester)?.push(term);
    }
    return map;
  }, [calendarConfig.class_terms]);

  const projectedSessionNumbersByDateCourse = useMemo(() => {
    const map = new Map<string, Map<number, number>>();
    const sessionsByCourse = new Map<number, CourseSession[]>();
    for (const session of sessions) {
      const list = sessionsByCourse.get(session.course_id) || [];
      list.push(session);
      sessionsByCourse.set(session.course_id, list);
    }

    for (const course of courses) {
      const courseSessions = sessionsByCourse.get(course.id) || [];
      const datedNumberByDate = new Map<string, number>();
      const unassignedNumbers: number[] = [];
      let maxExistingNumber = 0;

      for (const session of courseSessions) {
        maxExistingNumber = Math.max(maxExistingNumber, session.session_number);
        if (session.session_date) {
          if (!datedNumberByDate.has(session.session_date)) {
            datedNumberByDate.set(session.session_date, session.session_number);
          }
          continue;
        }
        unassignedNumbers.push(session.session_number);
      }

      unassignedNumbers.sort((a, b) => a - b);

      const dateKeys = projectionDateKeysBySemester.get(course.semester) || [];
      for (const dateKey of dateKeys) {
        if (!course.is_auto_schedule_enabled) continue;
        const day = dateFromKey(dateKey);
        const perDate = map.get(dateKey) || new Map<number, number>();
        if (datedNumberByDate.has(dateKey)) {
          perDate.set(course.id, datedNumberByDate.get(dateKey)!);
          map.set(dateKey, perDate);
          continue;
        }

        const hasOverride = overridesByDate.has(dateKey);
        const closedReasons = projectionClosedDaysByDate.get(dateKey) || [];
        const hasOutOfTerm = closedReasons.some((item) => item.reason_type === "out_of_term");
        const isSchoolClosed = hasOutOfTerm || (closedReasons.length > 0 && !hasOverride);
        if (isSchoolClosed) continue;

        const appliedWeekday = overridesByDate.get(dateKey)?.applied_weekday ?? weekdayIndexMondayFirst(day);
        const semester = semesterForDate(day);
        if (course.semester !== semester) continue;
        if (course.weekday !== appliedWeekday) continue;

        let nextSessionNumber: number | null = null;
        if (unassignedNumbers.length > 0) {
          nextSessionNumber = unassignedNumbers.shift() ?? null;
        } else {
          const candidate = maxExistingNumber + 1;
          if (candidate <= course.total_sessions) {
            nextSessionNumber = candidate;
            maxExistingNumber = candidate;
          }
        }

        if (nextSessionNumber === null) continue;
        perDate.set(course.id, nextSessionNumber);
        map.set(dateKey, perDate);
      }
    }

    return map;
  }, [
    sessions,
    courses,
    overridesByDate,
    projectionClosedDaysByDate,
    projectionDateKeysBySemester,
  ]);

  const calendarSessionsByDate = useMemo(() => {
    const map = new Map<string, CalendarDisplaySession[]>();

    for (const week of monthData.weeks) {
      for (const date of week) {
        const dateKey = dateKeyFromDate(date);
        const explicitSessions = explicitSessionsByDate.get(dateKey) || [];

        const items: CalendarDisplaySession[] = [];
        const explicitCourseIds = new Set<number>();
        const explicitSessionsByCourse = new Map<number, CourseSession[]>();
        for (const session of explicitSessions) {
          const list = explicitSessionsByCourse.get(session.course_id) || [];
          list.push(session);
          explicitSessionsByCourse.set(session.course_id, list);
        }

        for (const [courseId, grouped] of explicitSessionsByCourse.entries()) {
          explicitCourseIds.add(courseId);
          grouped.sort((a, b) => a.session_number - b.session_number);
          const course = coursesById.get(courseId);
          const fallbackPeriods = course ? coursePeriodNumbers(course) : [];

          grouped.forEach((session, index) => {
            const judgement = judgementBySessionId.get(session.id);
            const periodNumbers = session.period_number
              ? [session.period_number]
              : grouped.length <= 1
                ? fallbackPeriods
                : [fallbackPeriods[index] || fallbackPeriods[0] || 0].filter((value) => value > 0);

            items.push({
              key: `session-${session.id}`,
              source: "session",
              session_id: session.id,
              course_id: session.course_id,
              period_numbers: periodNumbers,
              period_label:
                periodNumbers.length > 1
                  ? `${periodNumbers[0]}-${periodNumbers[periodNumbers.length - 1]}`
                  : periodNumbers[0]
                    ? `${periodNumbers[0]}`
                    : "-",
              session_number: session.session_number,
              is_ondemand: session.is_ondemand,
              is_intensive: session.is_intensive,
              intensive_group_code: session.intensive_group_code || null,
              status_note: session.status_note || null,
              attend_status: judgement?.attend_status || null,
            });
          });
        }

        const hasOverride = overridesByDate.has(dateKey);
        const closedReasons = closedDaysByDate.get(dateKey) || [];
        const hasOutOfTerm = closedReasons.some((item) => item.reason_type === "out_of_term");
        const isSchoolClosed = hasOutOfTerm || (closedReasons.length > 0 && !hasOverride);
        if (!isSchoolClosed) {
          const appliedWeekday = overridesByDate.get(dateKey)?.applied_weekday ?? weekdayIndexMondayFirst(date);
          const semester = semesterForDate(date);

          for (const course of courses) {
            if (course.semester !== semester) continue;
            if (course.weekday !== appliedWeekday) continue;
            if (explicitCourseIds.has(course.id)) continue;
            if (!course.is_auto_schedule_enabled) continue;
            const sessionNumber = projectedSessionNumbersByDateCourse.get(dateKey)?.get(course.id) ?? null;
            if (sessionNumber === null) continue;

            items.push({
              key: `course-${course.id}-${dateKey}`,
              source: "course",
              session_id: null,
              course_id: course.id,
              period_numbers: coursePeriodNumbers(course),
              period_label: coursePeriodLabel(course),
              session_number: sessionNumber,
              is_ondemand: course.is_all_ondemand,
              is_intensive: false,
              intensive_group_code: null,
              status_note: course.is_all_ondemand ? "ALL_ONDEMAND" : null,
              attend_status: null,
            });
          }
        }

        items.sort((a, b) => {
          const periodA = a.period_numbers[0] ?? 99;
          const periodB = b.period_numbers[0] ?? 99;
          if (periodA !== periodB) return periodA - periodB;
          if (a.course_id !== b.course_id) return a.course_id - b.course_id;
          if (a.source !== b.source) return a.source === "session" ? -1 : 1;
          return a.key.localeCompare(b.key);
        });

        map.set(dateKey, items);
      }
    }

    return map;
  }, [
    monthData,
    explicitSessionsByDate,
    closedDaysByDate,
    overridesByDate,
    courses,
    coursesById,
    projectedSessionNumbersByDateCourse,
    judgementBySessionId,
  ]);

  const selectedSessions = calendarSessionsByDate.get(selectedDate) || [];
  const selectedOverride = overridesByDate.get(selectedDate);
  const selectedClosedDayList = closedDaysByDate.get(selectedDate) || [];

  const draftAttendanceStatus = (session: CalendarDisplaySession): AttendanceStatus =>
    calendarAttendDrafts[session.key] || normalizeManualAttendanceStatus(session.attend_status);

  const updateSessionAttendance = async (session: CalendarDisplaySession) => {
    if (session.source !== "session" || session.session_id === null) return;

    const judgement = judgementBySessionId.get(session.session_id);
    if (!judgement) {
      setError("出席判定が作成されていない授業回にはまだ設定できません");
      return;
    }

    try {
      setError(null);
      setSavingAttendanceKey(session.key);
      await apiFetch(`attendance/judgements/${judgement.id}/finalize`, {
        method: "POST",
        body: JSON.stringify({
          attend_status: draftAttendanceStatus(session),
        }),
      });
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update attendance");
    } finally {
      setSavingAttendanceKey(null);
    }
  };

  const attendanceStatsByCourse = useMemo(() => {
    const map = new Map<number, { held_count: number; attended_count: number }>();
    for (const session of sessions) {
      if (!session.session_date || session.session_date > selectedDate) continue;
      const current = map.get(session.course_id) || { held_count: 0, attended_count: 0 };
      current.held_count += 1;
      const judgement = judgementBySessionId.get(session.id);
      if (isPresentLikeStatus(judgement?.attend_status)) {
        current.attended_count += 1;
      }
      map.set(session.course_id, current);
    }
    return map;
  }, [sessions, selectedDate, judgementBySessionId]);

  const attendanceValidationByCourse = useMemo(() => {
    return courses.map((course) => {
      const termRanges = classTermsBySemester.get(course.semester) || [];
      if (!termRanges.length) {
        return {
          course_id: course.id,
          course_name: course.course_name,
          has_term_range: false,
          attendance_count: 0,
          ondemand_count: 0,
          all_ondemand: course.is_all_ondemand,
        };
      }

      const termDateKeys = new Set<string>();
      for (const term of termRanges) {
        for (const dateKey of enumerateDateKeys(term.start_date, term.end_date)) {
          termDateKeys.add(dateKey);
        }
      }

      const explicitByDate = new Map<string, CourseSession[]>();
      for (const session of sessions) {
        if (session.course_id !== course.id || !session.session_date) continue;
        if (!termDateKeys.has(session.session_date)) continue;
        const list = explicitByDate.get(session.session_date) || [];
        list.push(session);
        explicitByDate.set(session.session_date, list);
      }

      const sortedDateKeys = Array.from(termDateKeys).sort((a, b) => a.localeCompare(b));
      let attendanceCount = 0;
      let ondemandCount = 0;

      for (const dateKey of sortedDateKeys) {
        const explicit = explicitByDate.get(dateKey);
        if (explicit && explicit.length > 0) {
          for (const session of explicit) {
            if (session.is_ondemand) {
              ondemandCount += 1;
            } else {
              attendanceCount += 1;
            }
          }
          continue;
        }

        const closedReasons = termClosedDaysByDate.get(dateKey) || [];
        const hasOutOfTerm = closedReasons.some((item) => item.reason_type === "out_of_term");
        const hasOverride = overridesByDate.has(dateKey);
        const isClosed = hasOutOfTerm || (closedReasons.length > 0 && !hasOverride);
        if (isClosed) continue;

        const date = dateFromKey(dateKey);
        const appliedWeekday = overridesByDate.get(dateKey)?.applied_weekday ?? weekdayIndexMondayFirst(date);
        if (appliedWeekday !== course.weekday) continue;
        if (!course.is_auto_schedule_enabled) continue;

        if (course.is_all_ondemand) {
          ondemandCount += 1;
        } else {
          attendanceCount += 1;
        }
      }

      return {
        course_id: course.id,
        course_name: course.course_name,
        has_term_range: true,
        attendance_count: attendanceCount,
        ondemand_count: ondemandCount,
        all_ondemand: course.is_all_ondemand,
      };
    });
  }, [courses, sessions, classTermsBySemester, termClosedDaysByDate, overridesByDate]);

  const attendanceCountErrors = useMemo(
    () =>
      attendanceValidationByCourse.filter(
        (item) => item.has_term_range && !item.all_ondemand && item.attendance_count !== EXPECTED_ATTENDANCE_SESSIONS,
      ),
    [attendanceValidationByCourse],
  );

  const noTermConfiguredCourses = useMemo(
    () => attendanceValidationByCourse.filter((item) => !item.has_term_range),
    [attendanceValidationByCourse],
  );

  const hasAttendanceValidationError = attendanceCountErrors.length > 0;

  const weekLabels = WEEK_LABELS[calendarConfig.week_start];

  return (
    <>
      <PageHeader title="Calendar / Session Management" onReload={() => void load(true)} isReloading={isReloading} />
      <div className="tab-row" role="tablist" aria-label="calendar tabs">
        <button
          className={`tab-btn ${activeTab === "visual" ? "active" : ""}`.trim()}
          onClick={() => setActiveTab("visual")}
          role="tab"
          aria-selected={activeTab === "visual"}
          type="button"
        >
          ビジュアルカレンダー
        </button>
        <button
          className={`tab-btn ${activeTab === "manage" ? "active" : ""}`.trim()}
          onClick={() => setActiveTab("manage")}
          role="tab"
          aria-selected={activeTab === "manage"}
          type="button"
        >
          管理
        </button>
      </div>

      {error ? <div className="error">{error}</div> : null}

      {activeTab === "visual" ? (
        <section className="split" style={{ marginTop: 12 }}>
          <div className="panel">
            <div className="calendar-header">
              <div className="calendar-month-title">
                {new Intl.DateTimeFormat("ja-JP", { year: "numeric", month: "long" }).format(viewMonth)}
              </div>
              <div className="toolbar" style={{ marginBottom: 0 }}>
                <button type="button" onClick={() => setViewMonth((prev) => shiftMonth(prev, -1))}>
                  前月
                </button>
                <button type="button" onClick={() => setViewMonth(startOfMonth(new Date()))}>
                  今月
                </button>
                <button type="button" onClick={() => setViewMonth((prev) => shiftMonth(prev, 1))}>
                  次月
                </button>
              </div>
            </div>

            {noTermConfiguredCourses.length > 0 ? (
              <div className="error">
                授業期間が未設定の科目があります。14回チェック対象外:{" "}
                {noTermConfiguredCourses.map((item) => item.course_name).join(" / ")}
              </div>
            ) : null}
            {hasAttendanceValidationError ? (
              <div className="error">
                授業期間内の出席授業が14回ではありません:{" "}
                {attendanceCountErrors.map((item) => `${item.course_name}(${item.attendance_count}回)`).join(" / ")}
              </div>
            ) : null}

            <div className="calendar-grid">
              {weekLabels.map((label) => (
                <div key={`w-${label}`} className="calendar-weekday">
                  {label}
                </div>
              ))}

              {monthData.weeks.flatMap((week) =>
                week.map((date) => {
                  const dateKey = dateKeyFromDate(date);
                  const daySessions = calendarSessionsByDate.get(dateKey) || [];
                  const dayOverride = overridesByDate.get(dateKey);
                  const dayClosedList = closedDaysByDate.get(dateKey) || [];
                  const hasOutOfTerm = dayClosedList.some((item) => item.reason_type === "out_of_term");
                  const dayClosed = hasOutOfTerm
                    ? dayClosedList.find((item) => item.reason_type === "out_of_term") || dayClosedList[0]
                    : dayOverride
                      ? null
                      : primaryClosedDayByDate.get(dateKey);
                  const inMonth = date.getMonth() === monthData.month;
                  const isToday = dateKey === todayKey;
                  const isSelected = dateKey === selectedDate;
                  const periodRows = periodNumbers.map((period) => {
                    const entries = daySessions.filter((session) => session.period_numbers.includes(period));
                    return entries.map((session) => ({
                      key: session.key,
                      label: `${session.session_number ?? "-"}-${courseName(session.course_id)}`,
                      attendStatus: session.attend_status,
                    }));
                  });

                  return (
                    <button
                      key={dateKey}
                      type="button"
                      className={[
                        "calendar-day",
                        inMonth ? "" : "outside",
                        daySessions.length ? "has-class" : "no-class",
                        dayClosed ? "closed-day" : "",
                        isToday ? "today" : "",
                        isSelected ? "selected" : "",
                      ]
                        .filter(Boolean)
                        .join(" ")}
                      onClick={() => {
                        setSelectedDate(dateKey);
                        if (!inMonth) {
                          setViewMonth(startOfMonth(date));
                        }
                      }}
                    >
                      <div className="calendar-day-head">
                        <span className="mono">{date.getDate()}</span>
                        {dayOverride ? <span className="calendar-override-chip">振替</span> : null}
                      </div>

                      {dayClosed ? <div className="calendar-closed-chip">休校: {dayClosed.label}</div> : null}

                      <div className="calendar-period-list">
                        {periodRows.map((entries, idx) => (
                          <div key={`${dateKey}-period-${periodNumbers[idx]}`} className="calendar-period-row">
                            <span className="mono calendar-period-label">{periodNumbers[idx]}.</span>
                            <span
                              className="calendar-period-value"
                              title={entries.map((item) => item.label).join(" / ") || ""}
                            >
                              {entries.map((item, itemIndex) => (
                                <span key={item.key} className={attendanceClassName(item.attendStatus)}>
                                  {itemIndex > 0 ? " / " : ""}
                                  {item.label}
                                </span>
                              ))}
                            </span>
                          </div>
                        ))}
                      </div>
                    </button>
                  );
                }),
              )}
            </div>
          </div>

          <div className="panel">
            <h2 className="panel-title">{selectedDate} の授業</h2>

            {selectedClosedDayList.length ? (
              <div className="table-wrap" style={{ marginBottom: 10 }}>
                <table>
                  <tbody>
                    {selectedClosedDayList.map((item, idx) => (
                      <tr key={`${item.reason_type}-${item.label}-${idx}`}>
                        <th>
                          {item.reason_type === "long_break"
                            ? "長期休み"
                            : item.reason_type === "out_of_term"
                              ? "授業期間"
                              : "祝日"}
                        </th>
                        <td>{item.label}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : null}
            {selectedClosedDayList.length &&
            selectedOverride &&
            !selectedClosedDayList.some((item) => item.reason_type === "out_of_term") ? (
              <div className="timestamp" style={{ marginBottom: 10 }}>
                祝日/休業日ですが、この日は振替設定により授業を実施します。
              </div>
            ) : null}

            {selectedOverride ? (
              <div className="table-wrap" style={{ marginBottom: 10 }}>
                <table>
                  <tbody>
                    <tr>
                      <th>振替</th>
                      <td>
                        {weekdayLabel(selectedOverride.actual_weekday)} → {weekdayLabel(selectedOverride.applied_weekday)}
                      </td>
                    </tr>
                    <tr>
                      <th>Note</th>
                      <td>{selectedOverride.note || "-"}</td>
                    </tr>
                  </tbody>
                </table>
              </div>
            ) : null}

            <div className="table-wrap" style={{ maxHeight: 260 }}>
              <table>
                <thead>
                  <tr>
                    <th>Course</th>
                    <th>No</th>
                    <th>Period</th>
                    <th>Attend</th>
                    <th>実施/出席</th>
                    <th>Flags</th>
                    <th>Ops</th>
                  </tr>
                </thead>
                <tbody>
                  {selectedSessions.map((session) => {
                    const stats = attendanceStatsByCourse.get(session.course_id);
                    const judgement =
                      session.source === "session" && session.session_id !== null
                        ? judgementBySessionId.get(session.session_id)
                        : null;
                    return (
                      <tr key={session.key}>
                        <td>{courseName(session.course_id)}</td>
                        <td className="mono">{session.session_number ?? "-"}</td>
                        <td className="mono">{session.period_label}</td>
                        <td>
                          <span className={attendanceClassName(session.attend_status)}>
                            {attendanceLabel(session.attend_status)}
                          </span>
                        </td>
                        <td className="mono">
                          {stats ? `${stats.held_count} / ${stats.attended_count}` : "0 / 0"}
                        </td>
                        <td>
                          {session.is_ondemand ? (session.source === "course" ? "ALL_OD " : "OD ") : ""}
                          {session.is_intensive ? `INT(${session.intensive_group_code || "-"})` : ""}
                        </td>
                        <td>
                          {session.source === "session" && session.session_id !== null ? (
                            <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
                              {judgement ? (
                                <>
                                  <select
                                    value={draftAttendanceStatus(session)}
                                    onChange={(e) =>
                                      setCalendarAttendDrafts((prev) => ({
                                        ...prev,
                                        [session.key]: e.target.value as AttendanceStatus,
                                      }))
                                    }
                                  >
                                    {CALENDAR_ATTENDANCE_CANDIDATES.map((item) => (
                                      <option key={item.value} value={item.value}>
                                        {item.label}
                                      </option>
                                    ))}
                                  </select>
                                  <button
                                    className="primary"
                                    onClick={() => void updateSessionAttendance(session)}
                                    disabled={savingAttendanceKey === session.key}
                                  >
                                    保存
                                  </button>
                                </>
                              ) : (
                                <span className="timestamp">判定作成後に設定可</span>
                              )}
                              <button className="warn" onClick={() => void deleteSession(session.session_id!)}>
                                削除
                              </button>
                            </div>
                          ) : (
                            <span className="timestamp">自動表示</span>
                          )}
                        </td>
                      </tr>
                    );
                  })}
                  {!selectedSessions.length ? (
                    <tr>
                      <td colSpan={7}>この日は授業がありません</td>
                    </tr>
                  ) : null}
                </tbody>
              </table>
            </div>

            <h3 className="panel-title" style={{ marginTop: 12 }}>
              この日付に授業を追加
            </h3>
            <form onSubmit={submitSessionFromCalendar} className="toolbar">
              <input type="date" value={calendarSessionForm.session_date} readOnly />
              <select
                required
                value={calendarSessionForm.course_id}
                onChange={(e) => setCalendarSessionForm((prev) => ({ ...prev, course_id: e.target.value }))}
              >
                <option value="">course</option>
                {courses.map((course) => (
                  <option key={course.id} value={course.id}>
                    #{course.id} {course.course_name}
                  </option>
                ))}
              </select>
              <input
                type="number"
                min={1}
                max={60}
                value={calendarSessionForm.session_number}
                onChange={(e) =>
                  setCalendarSessionForm((prev) => ({
                    ...prev,
                    session_number: Number(e.target.value),
                  }))
                }
              />
              <select
                value={calendarSessionForm.period_number}
                onChange={(e) =>
                  setCalendarSessionForm((prev) => ({
                    ...prev,
                    period_number: e.target.value,
                  }))
                }
              >
                <option value="">時限未指定</option>
                {periodNumbers.map((period) => (
                  <option key={`calendar-period-${period}`} value={period}>
                    {period}限
                  </option>
                ))}
              </select>
              <label>
                <input
                  type="checkbox"
                  checked={calendarSessionForm.is_ondemand}
                  onChange={(e) =>
                    setCalendarSessionForm((prev) => ({
                      ...prev,
                      is_ondemand: e.target.checked,
                    }))
                  }
                />
                ondemand
              </label>
              <label>
                <input
                  type="checkbox"
                  checked={calendarSessionForm.is_intensive}
                  onChange={(e) =>
                    setCalendarSessionForm((prev) => ({
                      ...prev,
                      is_intensive: e.target.checked,
                    }))
                  }
                />
                intensive
              </label>
              <button className="primary" type="submit">
                追加
              </button>
            </form>

            {!!unscheduledSessions.length ? (
              <>
                <h3 className="panel-title" style={{ marginTop: 12 }}>
                  日付未設定の授業回
                </h3>
                <div className="table-wrap" style={{ maxHeight: 220 }}>
                  <table>
                    <thead>
                      <tr>
                        <th>ID</th>
                        <th>Course</th>
                        <th>No</th>
                        <th>Ops</th>
                      </tr>
                    </thead>
                    <tbody>
                      {unscheduledSessions.map((session) => (
                        <tr key={session.id}>
                          <td className="mono">{session.id}</td>
                          <td>{courseName(session.course_id)}</td>
                          <td className="mono">{session.session_number}</td>
                          <td>
                            <button className="warn" onClick={() => void deleteSession(session.id)}>
                              削除
                            </button>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </>
            ) : null}
          </div>
        </section>
      ) : (
        <section className="grid-two" style={{ marginTop: 12 }}>
          <div className="panel">
            <h2 className="panel-title">Calendar Config (週開始/授業期間/長期休み)</h2>
            <div className="manage-link-note">入力欄で追加・変更した内容は、直下の一覧に反映されます。</div>

            <section className="manage-unit">
              <h3 className="manage-unit-title">授業期間</h3>
              <div className="manage-flow-label">入力フォーム</div>
              <form onSubmit={submitClassTerm} className="toolbar">
                <select
                  value={classTermForm.semester}
                  onChange={(e) =>
                    setClassTermForm((prev) => ({
                      ...prev,
                      semester: e.target.value as Semester,
                    }))
                  }
                >
                  <option value="spring">spring</option>
                  <option value="fall">fall</option>
                </select>
                <input
                  type="date"
                  required
                  value={classTermForm.start_date}
                  onChange={(e) => setClassTermForm((prev) => ({ ...prev, start_date: e.target.value }))}
                />
                <input
                  type="date"
                  required
                  value={classTermForm.end_date}
                  onChange={(e) => setClassTermForm((prev) => ({ ...prev, end_date: e.target.value }))}
                />
                <input
                  placeholder="授業期間メモ(任意)"
                  value={classTermForm.note}
                  onChange={(e) => setClassTermForm((prev) => ({ ...prev, note: e.target.value }))}
                />
                <button className="primary" type="submit">
                  授業期間を追加
                </button>
              </form>
              <div className="manage-flow-arrow">↓ 一覧で確認 / 削除</div>
              <div className="manage-flow-label">授業期間一覧</div>
              <div className="table-wrap">
                <table>
                  <thead>
                    <tr>
                      <th>Semester</th>
                      <th>Start</th>
                      <th>End</th>
                      <th>Note</th>
                      <th>Ops</th>
                    </tr>
                  </thead>
                  <tbody>
                    {normalizeClassTerms(calendarConfig.class_terms).map((item, idx) => (
                      <tr key={`${item.semester}-${item.start_date}-${item.end_date}-${idx}`}>
                        <td>{item.semester}</td>
                        <td className="mono">{item.start_date}</td>
                        <td className="mono">{item.end_date}</td>
                        <td>{item.note || "-"}</td>
                        <td>
                          <button className="warn" type="button" onClick={() => void deleteClassTerm(idx)}>
                            削除
                          </button>
                        </td>
                      </tr>
                    ))}
                    {!calendarConfig.class_terms.length ? (
                      <tr>
                        <td colSpan={5}>授業期間設定なし</td>
                      </tr>
                    ) : null}
                  </tbody>
                </table>
              </div>
            </section>

            <section className="manage-unit">
              <h3 className="manage-unit-title">長期休み</h3>
              <div className="manage-flow-label">入力フォーム</div>
              <form onSubmit={submitLongBreak} className="toolbar">
                <input
                  required
                  placeholder="長期休み名"
                  value={longBreakForm.name}
                  onChange={(e) => setLongBreakForm((prev) => ({ ...prev, name: e.target.value }))}
                />
                <input
                  type="date"
                  required
                  value={longBreakForm.start_date}
                  onChange={(e) => setLongBreakForm((prev) => ({ ...prev, start_date: e.target.value }))}
                />
                <input
                  type="date"
                  required
                  value={longBreakForm.end_date}
                  onChange={(e) => setLongBreakForm((prev) => ({ ...prev, end_date: e.target.value }))}
                />
                <input
                  placeholder="メモ(任意)"
                  value={longBreakForm.note}
                  onChange={(e) => setLongBreakForm((prev) => ({ ...prev, note: e.target.value }))}
                />
                <button className="primary" type="submit">
                  長期休みを追加
                </button>
              </form>
              <div className="manage-flow-arrow">↓ 一覧で確認 / 削除</div>
              <div className="manage-flow-label">長期休み一覧</div>
              <div className="table-wrap">
                <table>
                  <thead>
                    <tr>
                      <th>Name</th>
                      <th>Start</th>
                      <th>End</th>
                      <th>Note</th>
                      <th>Ops</th>
                    </tr>
                  </thead>
                  <tbody>
                    {normalizeLongBreaks(calendarConfig.long_breaks).map((item, idx) => (
                      <tr key={`${item.name}-${item.start_date}-${item.end_date}-${idx}`}>
                        <td>{item.name}</td>
                        <td className="mono">{item.start_date}</td>
                        <td className="mono">{item.end_date}</td>
                        <td>{item.note || "-"}</td>
                        <td>
                          <button className="warn" type="button" onClick={() => void deleteLongBreak(idx)}>
                            削除
                          </button>
                        </td>
                      </tr>
                    ))}
                    {!calendarConfig.long_breaks.length ? (
                      <tr>
                        <td colSpan={5}>長期休み設定なし</td>
                      </tr>
                    ) : null}
                  </tbody>
                </table>
              </div>
            </section>

            <section className="manage-unit">
              <h3 className="manage-unit-title">Calendar Overrides (振替)</h3>
              <div className="timestamp" style={{ marginBottom: 6 }}>
                祝日でも授業を行う場合は、actual と apply を同じ曜日で登録してください。
              </div>
              <div className="manage-flow-label">入力フォーム</div>
              <form onSubmit={submitOverride} className="toolbar">
                <input
                  type="date"
                  value={overrideForm.target_date}
                  onChange={(e) => setOverrideForm((prev) => ({ ...prev, target_date: e.target.value }))}
                />
                <select
                  value={overrideForm.actual_weekday}
                  onChange={(e) => setOverrideForm((prev) => ({ ...prev, actual_weekday: Number(e.target.value) }))}
                >
                  {[0, 1, 2, 3, 4, 5].map((weekday) => (
                    <option key={weekday} value={weekday}>
                      actual {weekdayLabel(weekday)}
                    </option>
                  ))}
                </select>
                <select
                  value={overrideForm.applied_weekday}
                  onChange={(e) => setOverrideForm((prev) => ({ ...prev, applied_weekday: Number(e.target.value) }))}
                >
                  {[0, 1, 2, 3, 4, 5].map((weekday) => (
                    <option key={weekday} value={weekday}>
                      apply {weekdayLabel(weekday)}
                    </option>
                  ))}
                </select>
                <input
                  placeholder="Note"
                  value={overrideForm.note}
                  onChange={(e) => setOverrideForm((prev) => ({ ...prev, note: e.target.value }))}
                />
                <button className="primary" type="submit">
                  追加
                </button>
              </form>
              <div className="manage-flow-arrow">↓ 一覧で確認 / 削除</div>
              <div className="manage-flow-label">振替一覧</div>
              <div className="table-wrap">
                <table>
                  <thead>
                    <tr>
                      <th>Date</th>
                      <th>Actual</th>
                      <th>Apply</th>
                      <th>Note</th>
                      <th>Ops</th>
                    </tr>
                  </thead>
                  <tbody>
                    {overrides.map((override) => (
                      <tr key={override.id}>
                        <td className="mono">{override.target_date}</td>
                        <td>{weekdayLabel(override.actual_weekday)}</td>
                        <td>{weekdayLabel(override.applied_weekday)}</td>
                        <td>{override.note || "-"}</td>
                        <td>
                          <button className="warn" onClick={() => void deleteOverride(override.id)}>
                            削除
                          </button>
                        </td>
                      </tr>
                    ))}
                    {!overrides.length ? (
                      <tr>
                        <td colSpan={5}>振替設定なし</td>
                      </tr>
                    ) : null}
                  </tbody>
                </table>
              </div>
            </section>

            <section className="manage-unit">
              <h3 className="manage-unit-title">週開始設定</h3>
              <form onSubmit={submitWeekStart} className="toolbar">
                <select
                  value={calendarConfig.week_start}
                  onChange={(e) =>
                    setCalendarConfig((prev) => ({
                      ...prev,
                      week_start: e.target.value as WeekStart,
                    }))
                  }
                >
                  <option value="sunday">日曜始まり</option>
                  <option value="monday">月曜始まり</option>
                </select>
                <button className="primary" type="submit">
                  週開始を保存
                </button>
              </form>
            </section>
          </div>

          <div className="panel">
            <h2 className="panel-title">Course Sessions (回管理)</h2>
            <div className="manage-link-note">対象コースを入力して追加し、下の一覧で内容確認と削除を行います。</div>
            <section className="manage-unit">
              <div className="manage-flow-label">入力フォーム</div>
              <form onSubmit={submitSession} className="toolbar">
                <select
                  required
                  value={sessionForm.course_id}
                  onChange={(e) => setSessionForm((prev) => ({ ...prev, course_id: e.target.value }))}
                >
                  <option value="">course</option>
                  {courses.map((course) => (
                    <option key={course.id} value={course.id}>
                      #{course.id} {course.course_name}
                    </option>
                  ))}
                </select>
                <input
                  type="number"
                  min={1}
                  max={60}
                  value={sessionForm.session_number}
                  onChange={(e) => setSessionForm((prev) => ({ ...prev, session_number: Number(e.target.value) }))}
                />
                <select
                  value={sessionForm.period_number}
                  onChange={(e) => setSessionForm((prev) => ({ ...prev, period_number: e.target.value }))}
                >
                  <option value="">時限未指定</option>
                  {periodNumbers.map((period) => (
                    <option key={`session-period-${period}`} value={period}>
                      {period}限
                    </option>
                  ))}
                </select>
                <input
                  type="date"
                  value={sessionForm.session_date}
                  onChange={(e) => setSessionForm((prev) => ({ ...prev, session_date: e.target.value }))}
                />
                <label>
                  <input
                    type="checkbox"
                    checked={sessionForm.is_ondemand}
                    onChange={(e) => setSessionForm((prev) => ({ ...prev, is_ondemand: e.target.checked }))}
                  />
                  ondemand
                </label>
                <label>
                  <input
                    type="checkbox"
                    checked={sessionForm.is_intensive}
                    onChange={(e) => setSessionForm((prev) => ({ ...prev, is_intensive: e.target.checked }))}
                  />
                  intensive
                </label>
                <input
                  placeholder="group code"
                  value={sessionForm.intensive_group_code}
                  onChange={(e) => setSessionForm((prev) => ({ ...prev, intensive_group_code: e.target.value }))}
                />
                <input
                  placeholder="note"
                  value={sessionForm.status_note}
                  onChange={(e) => setSessionForm((prev) => ({ ...prev, status_note: e.target.value }))}
                />
                <button className="primary" type="submit">
                  追加
                </button>
              </form>
              <div className="manage-flow-arrow">↓ 一覧で確認 / 削除</div>
              <div className="manage-flow-label">授業回一覧</div>
              <div className="table-wrap" style={{ maxHeight: 400 }}>
                <table>
                  <thead>
                    <tr>
                      <th>ID</th>
                      <th>Course</th>
                      <th>No</th>
                      <th>Period</th>
                      <th>Date</th>
                      <th>Flags</th>
                      <th>Note</th>
                      <th>Ops</th>
                    </tr>
                  </thead>
                  <tbody>
                    {sessions.map((session) => (
                      <tr key={session.id}>
                        <td className="mono">{session.id}</td>
                        <td>{courseName(session.course_id)}</td>
                        <td className="mono">{session.session_number}</td>
                        <td className="mono">{session.period_number ? `${session.period_number}` : "-"}</td>
                        <td className="mono">{session.session_date || "-"}</td>
                        <td>
                          {session.is_ondemand ? "OD " : ""}
                          {session.is_intensive ? `INT(${session.intensive_group_code || "-"})` : ""}
                        </td>
                        <td>{session.status_note || "-"}</td>
                        <td>
                          <button className="warn" onClick={() => void deleteSession(session.id)}>
                            削除
                          </button>
                        </td>
                      </tr>
                    ))}
                    {!sessions.length ? (
                      <tr>
                        <td colSpan={8}>授業回が未登録です</td>
                      </tr>
                    ) : null}
                  </tbody>
                </table>
              </div>
            </section>
          </div>
        </section>
      )}
    </>
  );
}
