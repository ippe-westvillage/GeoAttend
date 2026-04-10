"use client";

import { FormEvent, useEffect, useMemo, useState } from "react";

import { PageHeader } from "@/app/components/page-header";
import { apiFetch, weekdayLabel } from "@/lib/api";
import { CampusCatalog, Course, Semester, SyllabusCourse, SyllabusFilterOptions } from "@/lib/types";

const EMPTY_FORM = {
  course_name: "",
  semester: "spring" as Semester,
  weekday: 0,
  period: 1,
  period_count: 1,
  building_name: "",
  room_name: "",
  latitude: 35.0722,
  longitude: 135.7587,
  is_all_ondemand: false,
  is_auto_schedule_enabled: true,
  total_sessions: 15,
};

const EMPTY_SYLLABUS_FILTER = {
  rishuu_nendo: "",
  kaikou_gakubu: "",
  haitou_nenji: "",
  kaikouki: "",
};
const SYLLABUS_FILTER_STORAGE_KEY = "courses:syllabus-filter";

const CURRENT_YEAR = String(new Date().getFullYear());
const FALLBACK_SYLLABUS_OPTIONS: SyllabusFilterOptions = {
  rishuu_nendo_options: [
    { value: CURRENT_YEAR, label: CURRENT_YEAR },
    { value: String(Number(CURRENT_YEAR) - 1), label: String(Number(CURRENT_YEAR) - 1) },
  ],
  kaikou_gakubu_options: [{ value: "", label: "－指定なし－" }],
  kaikouki_options: [
    { value: "", label: "－指定なし－" },
    { value: "01", label: "通年" },
    { value: "02", label: "春学期" },
    { value: "03", label: "秋学期" },
  ],
  haitou_nenji_options: [
    { value: "", label: "－指定なし－" },
    { value: "1", label: "1年次" },
    { value: "2", label: "2年次" },
    { value: "3", label: "3年次" },
    { value: "4", label: "4年次" },
  ],
};

function semesterFromOpeningTerm(openingTerm: string): Semester | null {
  if (openingTerm.includes("春")) return "spring";
  if (openingTerm.includes("秋")) return "fall";
  return null;
}

function normalizeSyllabusOptions(options: SyllabusFilterOptions | null | undefined): SyllabusFilterOptions {
  if (!options) return FALLBACK_SYLLABUS_OPTIONS;
  return {
    rishuu_nendo_options: options.rishuu_nendo_options.length
      ? options.rishuu_nendo_options
      : FALLBACK_SYLLABUS_OPTIONS.rishuu_nendo_options,
    kaikou_gakubu_options: options.kaikou_gakubu_options.length
      ? options.kaikou_gakubu_options
      : FALLBACK_SYLLABUS_OPTIONS.kaikou_gakubu_options,
    kaikouki_options: options.kaikouki_options.length
      ? options.kaikouki_options
      : FALLBACK_SYLLABUS_OPTIONS.kaikouki_options,
    haitou_nenji_options: options.haitou_nenji_options.length
      ? options.haitou_nenji_options
      : FALLBACK_SYLLABUS_OPTIONS.haitou_nenji_options,
  };
}

function periodRangeLabel(period: number, periodCount: number): string {
  if (periodCount <= 1) return `${period}限`;
  return `${period}-${period + periodCount - 1}限`;
}

export default function CoursesPage() {
  const [courses, setCourses] = useState<Course[]>([]);
  const [catalog, setCatalog] = useState<CampusCatalog | null>(null);
  const [syllabusOptions, setSyllabusOptions] = useState<SyllabusFilterOptions | null>(null);
  const [syllabusFilter, setSyllabusFilter] = useState(EMPTY_SYLLABUS_FILTER);
  const [syllabusMatches, setSyllabusMatches] = useState<SyllabusCourse[]>([]);
  const [loadingSyllabus, setLoadingSyllabus] = useState(false);
  const [form, setForm] = useState(EMPTY_FORM);
  const [editId, setEditId] = useState<number | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [filterSemester, setFilterSemester] = useState<Semester | "">("");
  const [isReloading, setIsReloading] = useState(false);
  const [hasHydratedSyllabusFilter, setHasHydratedSyllabusFilter] = useState(false);

  const buildingOptions = catalog?.buildings || [];
  const roomOptions = form.building_name ? catalog?.rooms_by_building[form.building_name] || [] : [];
  const selectedBuilding = useMemo(
    () => buildingOptions.find((item) => item.building_name === form.building_name),
    [buildingOptions, form.building_name],
  );

  const load = async (showReloading = false) => {
    if (showReloading) setIsReloading(true);
    try {
      setError(null);
      const query = filterSemester ? `?semester=${filterSemester}` : "";
      const [courseData, catalogData] = await Promise.all([
        apiFetch<Course[]>(`courses${query}`),
        apiFetch<CampusCatalog>("classrooms/catalog"),
      ]);
      setCourses(courseData);
      setCatalog(catalogData);

      let optionData = FALLBACK_SYLLABUS_OPTIONS;
      try {
        optionData = normalizeSyllabusOptions(await apiFetch<SyllabusFilterOptions>("syllabus/options"));
      } catch {
        optionData = FALLBACK_SYLLABUS_OPTIONS;
      }
      setSyllabusOptions(optionData);
      setSyllabusFilter((prev) => ({
        ...prev,
        rishuu_nendo: prev.rishuu_nendo || optionData.rishuu_nendo_options[0]?.value || CURRENT_YEAR,
      }));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load courses");
    } finally {
      if (showReloading) setIsReloading(false);
    }
  };

  useEffect(() => {
    void load();
  }, [filterSemester]);

  useEffect(() => {
    if (typeof window === "undefined") return;
    try {
      const raw = window.localStorage.getItem(SYLLABUS_FILTER_STORAGE_KEY);
      if (raw) {
        const parsed = JSON.parse(raw) as Partial<typeof EMPTY_SYLLABUS_FILTER>;
        setSyllabusFilter((prev) => ({
          ...prev,
          rishuu_nendo: typeof parsed.rishuu_nendo === "string" ? parsed.rishuu_nendo : prev.rishuu_nendo,
          kaikou_gakubu: typeof parsed.kaikou_gakubu === "string" ? parsed.kaikou_gakubu : prev.kaikou_gakubu,
          haitou_nenji: typeof parsed.haitou_nenji === "string" ? parsed.haitou_nenji : prev.haitou_nenji,
          kaikouki: typeof parsed.kaikouki === "string" ? parsed.kaikouki : prev.kaikouki,
        }));
      }
    } catch {
      // ignore malformed saved filter
    } finally {
      setHasHydratedSyllabusFilter(true);
    }
  }, []);

  useEffect(() => {
    if (typeof window === "undefined" || !hasHydratedSyllabusFilter) return;
    window.localStorage.setItem(SYLLABUS_FILTER_STORAGE_KEY, JSON.stringify(syllabusFilter));
  }, [syllabusFilter, hasHydratedSyllabusFilter]);

  useEffect(() => {
    const query = form.course_name.trim();
    if (!syllabusFilter.rishuu_nendo) {
      setSyllabusMatches([]);
      return;
    }

    const timer = setTimeout(async () => {
      try {
        setLoadingSyllabus(true);
        const params = new URLSearchParams({
          query,
          rishuu_nendo: syllabusFilter.rishuu_nendo,
          limit: "15",
        });
        if (syllabusFilter.kaikou_gakubu) params.set("kaikou_gakubu", syllabusFilter.kaikou_gakubu);
        if (syllabusFilter.haitou_nenji) params.set("haitou_nenji", syllabusFilter.haitou_nenji);
        if (syllabusFilter.kaikouki) params.set("kaikouki", syllabusFilter.kaikouki);

        const matches = await apiFetch<SyllabusCourse[]>(`syllabus/courses?${params.toString()}`);
        setSyllabusMatches(matches);
      } catch {
        setSyllabusMatches([]);
      } finally {
        setLoadingSyllabus(false);
      }
    }, 350);

    return () => clearTimeout(timer);
  }, [form.course_name, syllabusFilter]);

  const resetForm = () => {
    setForm(EMPTY_FORM);
    setEditId(null);
    setSyllabusMatches([]);
  };

  const onBuildingChange = (buildingName: string) => {
    const selected = buildingOptions.find((item) => item.building_name === buildingName);
    setForm((prev) => ({
      ...prev,
      building_name: buildingName,
      room_name: "",
      latitude: selected ? Number(selected.latitude) : prev.latitude,
      longitude: selected ? Number(selected.longitude) : prev.longitude,
    }));
  };

  const applySyllabusCourse = (course: SyllabusCourse) => {
    const detectedSemester = semesterFromOpeningTerm(course.opening_term);
    setForm((prev) => ({
      ...prev,
      course_name: course.course_name,
      semester: detectedSemester ?? prev.semester,
    }));
    setSyllabusMatches([]);
  };

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    if (Number(form.period) + Number(form.period_count) - 1 > 5) {
      setError("開始時限と連続時限数の組み合わせが不正です（最大5限まで）");
      return;
    }
    if (form.building_name && !form.room_name) {
      setError("建物を選択した場合は教室も選択してください");
      return;
    }

    try {
      setError(null);
      const payload = {
        course_name: form.course_name,
        semester: form.semester,
        weekday: Number(form.weekday),
        period: Number(form.period),
        period_count: Number(form.period_count),
        classroom_id: null,
        building_name: form.building_name || null,
        room_name: form.room_name || null,
        latitude: form.building_name ? Number(form.latitude) : null,
        longitude: form.building_name ? Number(form.longitude) : null,
        is_all_ondemand: form.is_all_ondemand,
        is_auto_schedule_enabled: form.is_auto_schedule_enabled,
        total_sessions: Number(form.total_sessions),
      };

      if (editId) {
        await apiFetch(`courses/${editId}`, {
          method: "PUT",
          body: JSON.stringify(payload),
        });
      } else {
        await apiFetch("courses", {
          method: "POST",
          body: JSON.stringify(payload),
        });
      }

      resetForm();
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to save course");
    }
  };

  const onEdit = (course: Course) => {
    setEditId(course.id);
    setForm({
      course_name: course.course_name,
      semester: course.semester,
      weekday: course.weekday,
      period: course.period,
      period_count: course.period_count,
      building_name: course.classroom?.building_name || "",
      room_name: course.classroom?.room_name || "",
      latitude: Number(course.classroom?.latitude || 35.0722),
      longitude: Number(course.classroom?.longitude || 135.7587),
      is_all_ondemand: course.is_all_ondemand,
      is_auto_schedule_enabled: course.is_auto_schedule_enabled,
      total_sessions: course.total_sessions,
    });
    setSyllabusMatches([]);
  };

  const onDelete = async (id: number) => {
    if (!confirm("この授業を削除しますか？")) return;
    try {
      setError(null);
      await apiFetch(`courses/${id}`, { method: "DELETE" });
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to delete course");
    }
  };

  return (
    <>
      <PageHeader title="Course Management" />
      <div className="toolbar">
        <select value={filterSemester} onChange={(e) => setFilterSemester(e.target.value as Semester | "")}>
          <option value="">All Semesters</option>
          <option value="spring">Spring</option>
          <option value="fall">Fall</option>
        </select>
        <button onClick={() => void load(true)} disabled={isReloading}>
          {isReloading ? "再読込中..." : "再読込"}
        </button>
      </div>

      {error ? <div className="error">{error}</div> : null}

      <section className="split">
        <div className="panel">
          <h2 className="panel-title">Courses</h2>
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>ID</th>
                  <th>Name</th>
                  <th>Semester</th>
                  <th>Weekday</th>
                  <th>Period</th>
                  <th>Classroom</th>
                  <th>All OD</th>
                  <th>Auto</th>
                  <th>Ops</th>
                </tr>
              </thead>
              <tbody>
                {courses.map((course) => (
                  <tr key={course.id}>
                    <td className="mono">{course.id}</td>
                    <td>{course.course_name}</td>
                    <td>{course.semester}</td>
                    <td>{weekdayLabel(course.weekday)}</td>
                    <td className="mono">{periodRangeLabel(course.period, course.period_count)}</td>
                    <td>
                      {course.classroom
                        ? `${course.classroom.building_name} ${course.classroom.room_name}`
                        : "-"}
                    </td>
                    <td>{course.is_all_ondemand ? "yes" : "no"}</td>
                    <td>{course.is_auto_schedule_enabled ? "on" : "off"}</td>
                    <td>
                      <details className="row-actions">
                        <summary className="row-actions-dots" aria-label="操作メニュー">
                          ...
                        </summary>
                        <div className="row-actions-menu">
                          <button type="button" onClick={() => onEdit(course)}>
                            編集
                          </button>
                          <button className="warn" type="button" onClick={() => void onDelete(course.id)}>
                            削除
                          </button>
                        </div>
                      </details>
                    </td>
                  </tr>
                ))}
                {!courses.length ? (
                  <tr>
                    <td colSpan={9}>授業が未登録です</td>
                  </tr>
                ) : null}
              </tbody>
            </table>
          </div>
        </div>

        <div className="panel">
          <h2 className="panel-title">{editId ? `Edit #${editId}` : "Create Course"}</h2>
          <form onSubmit={submit} className="toolbar" style={{ flexDirection: "column", alignItems: "stretch" }}>
            <div className="toolbar" style={{ marginBottom: 0 }}>
              <select
                value={syllabusFilter.kaikou_gakubu}
                onChange={(e) => setSyllabusFilter((prev) => ({ ...prev, kaikou_gakubu: e.target.value }))}
              >
                {(syllabusOptions?.kaikou_gakubu_options || []).map((option, idx) => (
                  <option key={`g-${option.value || "none"}-${idx}`} value={option.value}>
                    学部: {option.label}
                  </option>
                ))}
              </select>
              <select
                value={syllabusFilter.haitou_nenji}
                onChange={(e) => setSyllabusFilter((prev) => ({ ...prev, haitou_nenji: e.target.value }))}
              >
                <option value="">学年: －指定なし－</option>
                {(syllabusOptions?.haitou_nenji_options || []).map((option, idx) => (
                  <option key={`y-${option.value}-${idx}`} value={option.value}>
                    学年: {option.label}
                  </option>
                ))}
              </select>
              <select
                value={syllabusFilter.kaikouki}
                onChange={(e) => setSyllabusFilter((prev) => ({ ...prev, kaikouki: e.target.value }))}
              >
                <option value="">セメスタ: －指定なし－</option>
                {(syllabusOptions?.kaikouki_options || []).map((option, idx) => (
                  <option key={`k-${option.value || "none"}-${idx}`} value={option.value}>
                    セメスタ: {option.label}
                  </option>
                ))}
              </select>
              <select
                value={syllabusFilter.rishuu_nendo}
                onChange={(e) => setSyllabusFilter((prev) => ({ ...prev, rishuu_nendo: e.target.value }))}
              >
                {(syllabusOptions?.rishuu_nendo_options || []).map((option, idx) => (
                  <option key={`n-${option.value}-${idx}`} value={option.value}>
                    年度: {option.label}
                  </option>
                ))}
              </select>
            </div>

            <input
              placeholder="Course Name"
              value={form.course_name}
              onChange={(e) => setForm((prev) => ({ ...prev, course_name: e.target.value }))}
              required
            />

            {loadingSyllabus || syllabusMatches.length > 0 ? (
              <div className="table-wrap" style={{ maxHeight: 220 }}>
                <table>
                  <thead>
                    <tr>
                      <th>候補科目</th>
                      <th>学部</th>
                      <th>開講期</th>
                      <th>年次</th>
                      <th>教員</th>
                      <th>Ops</th>
                    </tr>
                  </thead>
                  <tbody>
                    {loadingSyllabus ? (
                      <tr>
                        <td colSpan={6}>候補を検索中...</td>
                      </tr>
                    ) : null}
                    {!loadingSyllabus &&
                      syllabusMatches.map((course, index) => (
                        <tr
                          key={`${course.syllabus_url || course.course_name}-${course.weekday_period}-${course.assigned_year}-${index}`}
                        >
                          <td>
                            <div>{course.course_name}</div>
                            {course.syllabus_url ? (
                              <a href={course.syllabus_url} target="_blank" rel="noreferrer">
                                syllabus
                              </a>
                            ) : null}
                          </td>
                          <td>{course.faculty}</td>
                          <td>{course.opening_term}</td>
                          <td>{course.assigned_year}</td>
                          <td>{course.instructors.join(" / ")}</td>
                          <td>
                            <button type="button" onClick={() => applySyllabusCourse(course)}>
                              選択
                            </button>
                          </td>
                        </tr>
                      ))}
                    {!loadingSyllabus && !syllabusMatches.length ? (
                      <tr>
                        <td colSpan={6}>該当するコース候補がありません</td>
                      </tr>
                    ) : null}
                  </tbody>
                </table>
              </div>
            ) : null}

            <div className="toolbar">
              <select
                value={form.semester}
                onChange={(e) => setForm((prev) => ({ ...prev, semester: e.target.value as Semester }))}
              >
                <option value="spring">Spring</option>
                <option value="fall">Fall</option>
              </select>
              <select
                value={form.weekday}
                onChange={(e) => setForm((prev) => ({ ...prev, weekday: Number(e.target.value) }))}
              >
                {[0, 1, 2, 3, 4, 5].map((weekday) => (
                  <option key={weekday} value={weekday}>
                    {weekdayLabel(weekday)}
                  </option>
                ))}
              </select>
              <select
                value={form.period}
                onChange={(e) => setForm((prev) => ({ ...prev, period: Number(e.target.value) }))}
              >
                {[1, 2, 3, 4, 5].map((period) => (
                  <option key={period} value={period}>
                    {period}限
                  </option>
                ))}
              </select>
              <select
                value={form.period_count}
                onChange={(e) => setForm((prev) => ({ ...prev, period_count: Number(e.target.value) }))}
              >
                {[1, 2, 3, 4, 5].map((count) => (
                  <option key={count} value={count} disabled={form.period + count - 1 > 5}>
                    {count}コマ連続
                  </option>
                ))}
              </select>
            </div>

            <select value={form.building_name} onChange={(e) => onBuildingChange(e.target.value)}>
              <option value="">建物なし（on-demand等）</option>
              {buildingOptions.map((building) => (
                <option key={building.building_name} value={building.building_name}>
                  {building.building_name}
                </option>
              ))}
            </select>

            <select
              value={form.room_name}
              onChange={(e) => setForm((prev) => ({ ...prev, room_name: e.target.value }))}
              disabled={!form.building_name}
            >
              <option value="">{form.building_name ? "教室を選択" : "先に建物を選択"}</option>
              {roomOptions.map((roomName) => (
                <option key={roomName} value={roomName}>
                  {roomName}
                </option>
              ))}
            </select>

            <div className="toolbar">
              <input
                type="number"
                step="0.0000001"
                value={form.latitude}
                readOnly
              />
              <input
                type="number"
                step="0.0000001"
                value={form.longitude}
                readOnly
              />
            </div>
            {selectedBuilding?.map_link_url ? (
              <a href={selectedBuilding.map_link_url} target="_blank" rel="noreferrer">
                建物座標の参照元リンク（Google Maps）
              </a>
            ) : null}

            <div className="toolbar">
              <label>
                <input
                  type="checkbox"
                  checked={form.is_all_ondemand}
                  onChange={(e) => setForm((prev) => ({ ...prev, is_all_ondemand: e.target.checked }))}
                />
                all ondemand
              </label>
              <label>
                <input
                  type="checkbox"
                  checked={form.is_auto_schedule_enabled}
                  onChange={(e) =>
                    setForm((prev) => ({ ...prev, is_auto_schedule_enabled: e.target.checked }))
                  }
                />
                weekly auto schedule
              </label>
              <input
                type="number"
                min={1}
                max={60}
                value={form.total_sessions}
                onChange={(e) => setForm((prev) => ({ ...prev, total_sessions: Number(e.target.value) }))}
              />
            </div>

            <div className="toolbar">
              <button className="primary" type="submit">
                保存
              </button>
              <button type="button" onClick={resetForm}>
                クリア
              </button>
            </div>
          </form>
        </div>
      </section>
    </>
  );
}
