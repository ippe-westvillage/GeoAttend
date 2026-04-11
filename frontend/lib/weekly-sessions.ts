import { CalendarClosedDay, CalendarOverride, Course, CourseSession, Semester } from "@/lib/types";

export interface WeekRange {
  startKey: string;
  endKey: string;
  dateKeys: string[];
}

export interface WeeklySessionRow {
  key: string;
  source: "session" | "projected";
  dateKey: string;
  courseId: number;
  courseName: string;
  sessionId: number | null;
  sessionNumber: number | null;
  periodNumber: number | null;
  periodLabel: string;
  isOndemand: boolean;
  isIntensive: boolean;
}

function dateKeyFromDate(date: Date): string {
  const year = date.getFullYear();
  const month = String(date.getMonth() + 1).padStart(2, "0");
  const day = String(date.getDate()).padStart(2, "0");
  return `${year}-${month}-${day}`;
}

function dateFromKey(dateKey: string): Date {
  const [year, month, day] = dateKey.split("-").map((value) => Number(value));
  if (!Number.isFinite(year) || !Number.isFinite(month) || !Number.isFinite(day)) {
    return new Date();
  }
  return new Date(year, month - 1, day);
}

function weekdayIndexMondayFirst(date: Date): number {
  return (date.getDay() + 6) % 7;
}

function semesterForDate(date: Date): Semester {
  const month = date.getMonth() + 1;
  return month >= 4 && month <= 9 ? "spring" : "fall";
}

function formatPeriodLabel(period: number, periodCount: number): string {
  if (periodCount <= 1) return `${period}`;
  return `${period}-${period + periodCount - 1}`;
}

function isClosedDate(closedDays: CalendarClosedDay[], hasOverride: boolean): boolean {
  const hasOutOfTerm = closedDays.some((item) => item.reason_type === "out_of_term");
  return hasOutOfTerm || (closedDays.length > 0 && !hasOverride);
}

export function buildWeekRange(anchorDateKey: string): WeekRange {
  const anchor = /^\d{4}-\d{2}-\d{2}$/.test(anchorDateKey) ? dateFromKey(anchorDateKey) : new Date();
  const weekStart = new Date(anchor);
  weekStart.setDate(anchor.getDate() - weekdayIndexMondayFirst(anchor));
  const weekEnd = new Date(weekStart);
  weekEnd.setDate(weekStart.getDate() + 6);

  const dateKeys: string[] = [];
  const cursor = new Date(weekStart);
  while (cursor <= weekEnd) {
    dateKeys.push(dateKeyFromDate(cursor));
    cursor.setDate(cursor.getDate() + 1);
  }

  return {
    startKey: dateKeyFromDate(weekStart),
    endKey: dateKeyFromDate(weekEnd),
    dateKeys,
  };
}

export function buildWeeklySessionRows(
  weekRange: WeekRange,
  courses: Course[],
  sessions: CourseSession[],
  overrides: CalendarOverride[],
  closedDays: CalendarClosedDay[],
): WeeklySessionRow[] {
  const weekDateSet = new Set(weekRange.dateKeys);
  const coursesById = new Map<number, Course>();
  for (const course of courses) {
    coursesById.set(course.id, course);
  }

  const rows: WeeklySessionRow[] = [];
  const explicitByCourseDate = new Set<string>();
  const explicitSessions = sessions.filter(
    (session) => session.session_date && weekDateSet.has(session.session_date),
  );

  for (const session of explicitSessions) {
    if (!session.session_date) continue;
    explicitByCourseDate.add(`${session.session_date}::${session.course_id}`);
    const course = coursesById.get(session.course_id);
    const fallbackPeriod = course?.period ?? null;
    const periodNumber = session.period_number ?? fallbackPeriod;
    const periodLabel =
      session.period_number !== null && session.period_number !== undefined
        ? `${session.period_number}`
        : course
          ? formatPeriodLabel(course.period, course.period_count)
          : "-";
    rows.push({
      key: `session-${session.id}`,
      source: "session",
      dateKey: session.session_date,
      courseId: session.course_id,
      courseName: course?.course_name || `#${session.course_id}`,
      sessionId: session.id,
      sessionNumber: session.session_number,
      periodNumber,
      periodLabel,
      isOndemand: session.is_ondemand,
      isIntensive: session.is_intensive,
    });
  }

  const overridesByDate = new Map<string, CalendarOverride>();
  for (const override of overrides) {
    overridesByDate.set(override.target_date, override);
  }

  const closedByDate = new Map<string, CalendarClosedDay[]>();
  for (const closedDay of closedDays) {
    const list = closedByDate.get(closedDay.target_date) || [];
    list.push(closedDay);
    closedByDate.set(closedDay.target_date, list);
  }

  const sessionsByCourse = new Map<number, CourseSession[]>();
  for (const session of sessions) {
    const list = sessionsByCourse.get(session.course_id) || [];
    list.push(session);
    sessionsByCourse.set(session.course_id, list);
  }

  for (const course of courses) {
    if (!course.is_auto_schedule_enabled) continue;

    const courseSessions = sessionsByCourse.get(course.id) || [];
    const unassignedNumbers = courseSessions
      .filter((session) => !session.session_date)
      .map((session) => session.session_number)
      .sort((a, b) => a - b);
    let maxExistingNumber = courseSessions.reduce(
      (maxNumber, session) => Math.max(maxNumber, session.session_number),
      0,
    );

    for (const dateKey of weekRange.dateKeys) {
      if (explicitByCourseDate.has(`${dateKey}::${course.id}`)) continue;
      const date = dateFromKey(dateKey);
      if (semesterForDate(date) !== course.semester) continue;

      const override = overridesByDate.get(dateKey);
      const closedList = closedByDate.get(dateKey) || [];
      if (isClosedDate(closedList, Boolean(override))) continue;

      const appliedWeekday = override?.applied_weekday ?? weekdayIndexMondayFirst(date);
      if (appliedWeekday !== course.weekday) continue;

      let sessionNumber: number | null = null;
      if (unassignedNumbers.length > 0) {
        sessionNumber = unassignedNumbers.shift() ?? null;
      } else {
        const candidate = maxExistingNumber + 1;
        if (candidate <= course.total_sessions) {
          sessionNumber = candidate;
          maxExistingNumber = candidate;
        }
      }

      if (sessionNumber === null) continue;
      rows.push({
        key: `projected-${course.id}-${dateKey}`,
        source: "projected",
        dateKey,
        courseId: course.id,
        courseName: course.course_name,
        sessionId: null,
        sessionNumber,
        periodNumber: course.period,
        periodLabel: formatPeriodLabel(course.period, course.period_count),
        isOndemand: course.is_all_ondemand,
        isIntensive: false,
      });
    }
  }

  rows.sort((a, b) => {
    if (a.dateKey !== b.dateKey) return a.dateKey.localeCompare(b.dateKey);
    const periodA = a.periodNumber ?? 99;
    const periodB = b.periodNumber ?? 99;
    if (periodA !== periodB) return periodA - periodB;
    if (a.courseName !== b.courseName) return a.courseName.localeCompare(b.courseName);
    return a.key.localeCompare(b.key);
  });

  return rows;
}
