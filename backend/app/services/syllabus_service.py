import html
import re
import ssl
from datetime import datetime, timedelta, timezone
from threading import Lock
from urllib.parse import urlencode, urljoin
from urllib.request import HTTPSHandler, HTTPCookieProcessor, Request, build_opener

from fastapi import HTTPException, status

from app.schemas.syllabus import (
    SyllabusCourseRead,
    SyllabusFilterOptionsRead,
    SyllabusOption,
)

SEARCH_PAGE_URL = "https://syllabus.kyoto-su.ac.jp/syllabus_search/"

_SELECT_BLOCK_RE = re.compile(
    r'<select[^>]*name="(?P<name>[^"]+)"[^>]*>(?P<body>.*?)</select>',
    re.DOTALL,
)
_OPTION_RE = re.compile(r'<option value="(?P<value>[^"]*)">(?P<label>.*?)</option>', re.DOTALL)
_ROW_RE = re.compile(
    r'<tr>\s*'
    r'<td class="td_item td_first">(?P<opening_term>.*?)</td>\s*'
    r'<td class="td_item">(?P<weekday_period>.*?)</td>\s*'
    r'<td class="td_item">(?P<faculty>.*?)</td>\s*'
    r'<td class="td_item">\s*(?P<course_cell>.*?)\s*</td>\s*'
    r'<td class="td_item">\s*(?P<assigned_year>.*?)\s*</td>\s*'
    r'<td class="td_item">\s*(?P<instructors>.*?)\s*</td>\s*'
    r'</tr>',
    re.DOTALL,
)
_COURSE_LINK_RE = re.compile(r'<a\s+href="(?P<href>[^"]+)"[^>]*>(?P<label>.*?)</a>', re.DOTALL)
_BR_SPLIT_RE = re.compile(r'<br\s*/?>', re.IGNORECASE)
_TAG_RE = re.compile(r'<[^>]+>')
_HIRAGANA_RE = re.compile(r"[\u3041-\u3096]")

_EMPTY_QUERY_SEEDS = (
    "学",
    "入門",
    "基礎",
    "情報",
    "経済",
    "語",
    "演習",
)

# ひらがな入力で漢字科目にも到達しやすくするための最小限ヒント
_READING_HINTS = {
    "しぜ": ("自然",),
    "しぜん": ("自然",),
    "じょうほ": ("情報",),
    "じょうほう": ("情報",),
    "けいざい": ("経済",),
    "ほうりつ": ("法律",),
}


class SyllabusService:
    _cache_lock = Lock()
    _options_cache: tuple[SyllabusFilterOptionsRead, datetime] | None = None
    _search_cache: dict[tuple[str, str, str, str, str, int], tuple[list[SyllabusCourseRead], datetime]] = {}

    def __init__(self, cache_ttl_minutes: int = 120) -> None:
        self.cache_ttl_minutes = cache_ttl_minutes

    def get_filter_options(self, force_refresh: bool = False) -> SyllabusFilterOptionsRead:
        now = datetime.now(timezone.utc)

        with self._cache_lock:
            if (
                not force_refresh
                and self._options_cache is not None
                and now < self._options_cache[1]
            ):
                return self._options_cache[0]

        try:
            page_html = self._fetch_search_page_html()
            parsed = self._parse_options_from_html(page_html)
            if not parsed.rishuu_nendo_options:
                parsed = self._default_filter_options()
        except Exception:
            parsed = self._default_filter_options()

        with self._cache_lock:
            self._options_cache = (parsed, now + timedelta(minutes=self.cache_ttl_minutes))
        return parsed

    def search_courses(
        self,
        query: str,
        rishuu_nendo: str,
        kaikou_gakubu: str = "",
        kaikouki: str = "",
        haitou_nenji: str = "",
        limit: int = 20,
    ) -> list[SyllabusCourseRead]:
        q = query.strip()
        cache_key = (q, rishuu_nendo, kaikou_gakubu, kaikouki, haitou_nenji, limit)
        now = datetime.now(timezone.utc)
        with self._cache_lock:
            cached = self._search_cache.get(cache_key)
            if cached and now < cached[1]:
                return cached[0]

        if not q:
            courses = self._search_for_empty_query(
                rishuu_nendo=rishuu_nendo,
                kaikou_gakubu=kaikou_gakubu,
                kaikouki=kaikouki,
                haitou_nenji=haitou_nenji,
                limit=limit,
            )
        else:
            courses = self._search_for_query(
                query=q,
                rishuu_nendo=rishuu_nendo,
                kaikou_gakubu=kaikou_gakubu,
                kaikouki=kaikouki,
                haitou_nenji=haitou_nenji,
                limit=limit,
            )

        with self._cache_lock:
            self._search_cache[cache_key] = (courses, now + timedelta(minutes=self.cache_ttl_minutes))
        return courses

    def _build_opener(self):
        ssl_context = ssl._create_unverified_context()
        return build_opener(
            HTTPCookieProcessor(),
            HTTPSHandler(context=ssl_context),
        )

    def _fetch_search_page_html(self) -> str:
        opener = self._build_opener()
        return self._open_text(opener, SEARCH_PAGE_URL)

    @staticmethod
    def _browser_like_headers(*, referer: str | None = None, origin: str | None = None) -> dict[str, str]:
        headers = {
            "User-Agent": (
                "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
                "(KHTML, like Gecko) HeadlessChrome/147.0.7727.0 Safari/537.36"
            ),
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "ja,en-US;q=0.9,en;q=0.8",
            "sec-ch-ua": '"HeadlessChrome";v="147", "Not.A/Brand";v="8", "Chromium";v="147"',
            "sec-ch-ua-mobile": "?0",
            "sec-ch-ua-platform": '"Linux"',
            "Upgrade-Insecure-Requests": "1",
        }
        if referer:
            headers["Referer"] = referer
        if origin:
            headers["Origin"] = origin
        return headers

    def _open_text(self, opener, url: str) -> str:
        req = Request(url=url, headers=self._browser_like_headers())
        with opener.open(req, timeout=30) as resp:
            charset = resp.headers.get_content_charset() or "utf-8"
            return resp.read().decode(charset, errors="ignore")

    @staticmethod
    def _extract_form_action(page_html: str) -> str:
        match = re.search(
            r'<form[^>]*name="search_searchActionForm"[^>]*action="(?P<action>[^"]+)"',
            page_html,
            re.DOTALL,
        )
        if match is None:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Failed to resolve syllabus search endpoint",
            )
        return html.unescape(match.group("action"))

    def _post_search(
        self,
        *,
        opener,
        action_path: str,
        query: str,
        rishuu_nendo: str,
        kaikou_gakubu: str,
        kaikouki: str,
        haitou_nenji: str,
    ) -> str:
        body = urlencode(
            {
                "rishuuNendo": rishuu_nendo,
                "kaikouGakubu": kaikou_gakubu,
                "kamokuMei": query,
                "kyouinMeiRadio": "SHIMEI",
                "kyouinMei": "",
                "kaikouki": kaikouki,
                "haitouNenji": haitou_nenji,
                "youbi": "",
                "jigen": "",
                "tanisu": "",
                "keyword": "",
                "search": "検索",
            }
        ).encode("utf-8")
        target_url = urljoin("https://syllabus.kyoto-su.ac.jp", action_path)

        req = Request(
            url=target_url,
            data=body,
            method="POST",
            headers={
                **self._browser_like_headers(
                    referer=SEARCH_PAGE_URL,
                    origin="https://syllabus.kyoto-su.ac.jp",
                ),
                "Content-Type": "application/x-www-form-urlencoded",
            },
        )

        try:
            with opener.open(req, timeout=30) as resp:
                charset = resp.headers.get_content_charset() or "utf-8"
                return resp.read().decode(charset, errors="ignore")
        except Exception as exc:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Failed to fetch syllabus search results",
            ) from exc

    def _search_remote(
        self,
        *,
        query: str,
        rishuu_nendo: str,
        kaikou_gakubu: str,
        kaikouki: str,
        haitou_nenji: str,
        limit: int,
    ) -> list[SyllabusCourseRead]:
        opener = self._build_opener()
        search_page_html = self._open_text(opener, SEARCH_PAGE_URL)
        action_path = self._extract_form_action(search_page_html)
        result_html = self._post_search(
            opener=opener,
            action_path=action_path,
            query=query,
            rishuu_nendo=rishuu_nendo,
            kaikou_gakubu=kaikou_gakubu,
            kaikouki=kaikouki,
            haitou_nenji=haitou_nenji,
        )
        return self._parse_courses_from_html(result_html, limit=limit)

    def _search_for_empty_query(
        self,
        *,
        rishuu_nendo: str,
        kaikou_gakubu: str,
        kaikouki: str,
        haitou_nenji: str,
        limit: int,
    ) -> list[SyllabusCourseRead]:
        deduped: dict[str, SyllabusCourseRead] = {}
        remote_limit = max(20, limit)
        for seed in _EMPTY_QUERY_SEEDS:
            seed_courses = self._search_remote(
                query=seed,
                rishuu_nendo=rishuu_nendo,
                kaikou_gakubu=kaikou_gakubu,
                kaikouki=kaikouki,
                haitou_nenji=haitou_nenji,
                limit=remote_limit,
            )
            for course in seed_courses:
                key = self._course_key(course)
                if key not in deduped:
                    deduped[key] = course
            if len(deduped) >= limit:
                break
        return list(deduped.values())[:limit]

    def _search_for_query(
        self,
        *,
        query: str,
        rishuu_nendo: str,
        kaikou_gakubu: str,
        kaikouki: str,
        haitou_nenji: str,
        limit: int,
    ) -> list[SyllabusCourseRead]:
        primary = self._search_remote(
            query=query,
            rishuu_nendo=rishuu_nendo,
            kaikou_gakubu=kaikou_gakubu,
            kaikouki=kaikouki,
            haitou_nenji=haitou_nenji,
            limit=max(limit, 20),
        )
        deduped: dict[str, SyllabusCourseRead] = {self._course_key(item): item for item in primary}

        alternatives = self._build_alternative_queries(query=query)
        if alternatives and len(deduped) < limit:
            remote_limit = max(limit * 3, 45)
            for alt_query in alternatives:
                alt_courses = self._search_remote(
                    query=alt_query,
                    rishuu_nendo=rishuu_nendo,
                    kaikou_gakubu=kaikou_gakubu,
                    kaikouki=kaikouki,
                    haitou_nenji=haitou_nenji,
                    limit=remote_limit,
                )
                for course in alt_courses:
                    key = self._course_key(course)
                    if key not in deduped:
                        deduped[key] = course
                if len(deduped) >= limit * 4:
                    break

        ranked = sorted(
            deduped.values(),
            key=lambda item: self._score_course(query=query, course=item),
            reverse=True,
        )
        return ranked[:limit]

    @staticmethod
    def _course_key(course: SyllabusCourseRead) -> str:
        # オートコンプリート用途では科目名の重複を抑える
        return course.course_name.strip()

    @staticmethod
    def _hiragana_to_katakana(text: str) -> str:
        converted: list[str] = []
        for ch in text:
            code = ord(ch)
            if 0x3041 <= code <= 0x3096:
                converted.append(chr(code + 0x60))
            else:
                converted.append(ch)
        return "".join(converted)

    @staticmethod
    def _to_hiragana(text: str) -> str:
        converted: list[str] = []
        for ch in text:
            code = ord(ch)
            if 0x30A1 <= code <= 0x30F6:
                converted.append(chr(code - 0x60))
            else:
                converted.append(ch)
        return "".join(converted)

    @classmethod
    def _build_alternative_queries(cls, query: str) -> list[str]:
        alternatives: list[str] = []
        q = query.strip()
        if not q:
            return alternatives

        kata = cls._hiragana_to_katakana(q)
        if kata != q:
            alternatives.append(kata)

        hira = cls._to_hiragana(q)
        if len(hira) >= 2:
            for kana_prefix, hints in _READING_HINTS.items():
                if kana_prefix.startswith(hira) or hira.startswith(kana_prefix):
                    for hint in hints:
                        if hint not in alternatives and hint != q:
                            alternatives.append(hint)

        return alternatives

    @classmethod
    def _score_course(cls, query: str, course: SyllabusCourseRead) -> tuple[int, int, str]:
        course_name = course.course_name
        score = 0
        query_kata = cls._hiragana_to_katakana(query)
        query_hira = cls._to_hiragana(query)

        if query and query in course_name:
            score += 100
        if query_kata and query_kata in course_name:
            score += 90
        for alt in cls._build_alternative_queries(query):
            if alt and alt in course_name:
                score += 80

        # 完全一致寄りを優先するため、短い候補名をわずかに加点
        score += max(0, 20 - len(course_name))
        if query_hira and _HIRAGANA_RE.search(query_hira):
            # ひらがな入力時は読み替えクエリで当たった候補を優先
            if any(hint in course_name for hint in cls._build_alternative_queries(query)):
                score += 20

        return (score, -len(course_name), course_name)

    @classmethod
    def _parse_options_from_html(cls, page_html: str) -> SyllabusFilterOptionsRead:
        select_map: dict[str, list[SyllabusOption]] = {}

        for select_match in _SELECT_BLOCK_RE.finditer(page_html):
            name = select_match.group("name")
            body = select_match.group("body")
            options: list[SyllabusOption] = []
            for option_match in _OPTION_RE.finditer(body):
                value = html.unescape(option_match.group("value")).strip()
                label = cls._clean_text(option_match.group("label"))
                options.append(SyllabusOption(value=value, label=label))
            select_map[name] = options

        return SyllabusFilterOptionsRead(
            rishuu_nendo_options=select_map.get("rishuuNendo", []),
            kaikou_gakubu_options=select_map.get("kaikouGakubu", []),
            kaikouki_options=select_map.get("kaikouki", []),
            haitou_nenji_options=select_map.get("haitouNenji", []),
        )

    @classmethod
    def _parse_courses_from_html(cls, result_html: str, limit: int) -> list[SyllabusCourseRead]:
        courses: list[SyllabusCourseRead] = []

        for row_match in _ROW_RE.finditer(result_html):
            course_cell_html = row_match.group("course_cell")
            link_match = _COURSE_LINK_RE.search(course_cell_html)
            if link_match:
                course_name = cls._clean_text(link_match.group("label"))
                syllabus_url = html.unescape(link_match.group("href")).strip()
            else:
                course_name = cls._clean_text(course_cell_html)
                syllabus_url = None

            instructors = [
                cls._clean_text(chunk)
                for chunk in _BR_SPLIT_RE.split(row_match.group("instructors"))
                if cls._clean_text(chunk)
            ]

            courses.append(
                SyllabusCourseRead(
                    opening_term=cls._clean_text(row_match.group("opening_term")),
                    weekday_period=cls._clean_text(row_match.group("weekday_period")),
                    faculty=cls._clean_text(row_match.group("faculty")),
                    course_name=course_name,
                    assigned_year=cls._clean_text(row_match.group("assigned_year")),
                    instructors=instructors,
                    syllabus_url=syllabus_url,
                )
            )
            if len(courses) >= limit:
                break

        return courses

    @staticmethod
    def _clean_text(value: str) -> str:
        cleaned = _TAG_RE.sub("", value)
        cleaned = html.unescape(cleaned)
        cleaned = cleaned.replace("\xa0", " ")
        cleaned = re.sub(r"\s+", " ", cleaned)
        return cleaned.strip()

    @staticmethod
    def _default_filter_options() -> SyllabusFilterOptionsRead:
        current_year = datetime.now(timezone.utc).year
        return SyllabusFilterOptionsRead(
            rishuu_nendo_options=[
                SyllabusOption(value=str(current_year), label=str(current_year)),
                SyllabusOption(value=str(current_year - 1), label=str(current_year - 1)),
            ],
            kaikou_gakubu_options=[
                SyllabusOption(value="", label="－指定なし－"),
            ],
            kaikouki_options=[
                SyllabusOption(value="", label="－指定なし－"),
                SyllabusOption(value="01", label="通年"),
                SyllabusOption(value="02", label="春学期"),
                SyllabusOption(value="03", label="秋学期"),
            ],
            haitou_nenji_options=[
                SyllabusOption(value="", label="－指定なし－"),
                SyllabusOption(value="1", label="1年次"),
                SyllabusOption(value="2", label="2年次"),
                SyllabusOption(value="3", label="3年次"),
                SyllabusOption(value="4", label="4年次"),
            ],
        )
