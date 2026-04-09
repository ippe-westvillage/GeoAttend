from collections.abc import Iterable

import folium

from app.models.attendance_judgement import AttendanceJudgement
from app.models.course_session import CourseSession
from app.models.location_check import LocationCheck


def build_session_map_html(
    course_session: CourseSession,
    checks: Iterable[LocationCheck],
    judgement: AttendanceJudgement | None,
    radius_m: float,
) -> str:
    classroom = course_session.course.classroom

    center_lat = float(classroom.latitude) if classroom else 35.0722
    center_lon = float(classroom.longitude) if classroom else 135.7587

    map_obj = folium.Map(location=[center_lat, center_lon], zoom_start=17, control_scale=True)

    if classroom:
        folium.Marker(
            location=[float(classroom.latitude), float(classroom.longitude)],
            tooltip=f"Classroom: {classroom.building_name} {classroom.room_name}",
            icon=folium.Icon(color="blue", icon="home", prefix="fa"),
        ).add_to(map_obj)
        folium.Circle(
            location=[float(classroom.latitude), float(classroom.longitude)],
            radius=radius_m,
            color="#1d4ed8",
            weight=2,
            fill=True,
            fill_opacity=0.08,
        ).add_to(map_obj)

    route_points: list[tuple[float, float]] = []
    for check in checks:
        if check.latitude is None or check.longitude is None:
            continue
        lat = float(check.latitude)
        lon = float(check.longitude)
        route_points.append((lat, lon))
        popup = (
            f"{check.checked_at.isoformat()}<br>"
            f"status={check.source_status.value}<br>"
            f"accuracy={check.accuracy if check.accuracy is not None else '-'}"
        )
        folium.CircleMarker(
            location=[lat, lon],
            radius=5,
            color="#111827",
            fill=True,
            fill_opacity=0.9,
            popup=popup,
        ).add_to(map_obj)

    if len(route_points) > 1:
        folium.PolyLine(route_points, color="#ef4444", weight=2, opacity=0.8).add_to(map_obj)

    if judgement:
        folium.map.Marker(
            [center_lat, center_lon],
            icon=folium.DivIcon(
                html=(
                    "<div style='font-size:12px; font-family:monospace; background:#fff;"
                    "border:1px solid #111; padding:4px;'>"
                    f"auto={judgement.auto_status.value} / final={judgement.final_status.value if judgement.final_status else 'none'}"
                    "</div>"
                )
            ),
        ).add_to(map_obj)

    return map_obj.get_root().render()
