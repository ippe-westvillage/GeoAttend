from app.services.syllabus_service import SyllabusService


def test_parse_options_from_html():
    html = """
    <select name=\"rishuuNendo\"><option value=\"2026\">2026</option></select>
    <select name=\"kaikouGakubu\"><option value=\"\">－指定なし－</option><option value=\"004\">経済学部</option></select>
    <select name=\"kaikouki\"><option value=\"02\">春学期</option><option value=\"03\">秋学期</option></select>
    <select name=\"haitouNenji\"><option value=\"1\">1年次</option></select>
    """

    parsed = SyllabusService._parse_options_from_html(html)

    assert parsed.rishuu_nendo_options[0].value == "2026"
    assert parsed.kaikou_gakubu_options[1].label == "経済学部"
    assert parsed.kaikouki_options[0].label == "春学期"
    assert parsed.haitou_nenji_options[0].value == "1"


def test_parse_courses_from_html():
    html = """
    <tr>
      <td class=\"td_item td_first\">春学期</td>
      <td class=\"td_item\">月曜日&nbsp;１限</td>
      <td class=\"td_item\">経済学部</td>
      <td class=\"td_item\"><a href=\"https://example.test/1\">経済学入門Ⅰ</a></td>
      <td class=\"td_item\">1年次</td>
      <td class=\"td_item\">教員A<br />教員B<br /></td>
    </tr>
    <tr>
      <td class=\"td_item td_first\">秋学期</td>
      <td class=\"td_item\">火曜日&nbsp;２限</td>
      <td class=\"td_item\">経済学部</td>
      <td class=\"td_item\"><a href=\"https://example.test/2\">マクロ経済学Ｂ</a></td>
      <td class=\"td_item\">2年次</td>
      <td class=\"td_item\">教員C<br /></td>
    </tr>
    """

    courses = SyllabusService._parse_courses_from_html(html, limit=20)

    assert len(courses) == 2
    assert courses[0].course_name == "経済学入門Ⅰ"
    assert courses[0].instructors == ["教員A", "教員B"]
    assert courses[0].syllabus_url == "https://example.test/1"
    assert courses[1].opening_term == "秋学期"
    assert courses[1].assigned_year == "2年次"


def test_default_filter_options():
    options = SyllabusService._default_filter_options()

    assert len(options.rishuu_nendo_options) >= 1
    assert options.rishuu_nendo_options[0].value.isdigit()
    assert options.kaikou_gakubu_options[0].value == ""
    assert options.kaikouki_options[0].value == ""
    assert options.haitou_nenji_options[0].value == ""


def test_hiragana_to_katakana_conversion():
    assert SyllabusService._hiragana_to_katakana("おぺれーてぃんぐ") == "オペレーティング"


def test_build_alternative_queries_includes_kana_and_hint():
    alternatives_ope = SyllabusService._build_alternative_queries("おぺ")
    assert "オペ" in alternatives_ope

    alternatives_shize = SyllabusService._build_alternative_queries("しぜ")
    assert "自然" in alternatives_shize
