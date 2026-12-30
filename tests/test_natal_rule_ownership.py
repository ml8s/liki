"""Natal rules must have one owner: engine, side methodology, or synthesis."""

from _helpers import SKILL_ROOT


def test_topic_card_is_orchestration_only():
    topic = (SKILL_ROOT / "references" / "natal-app-topic.md").read_text(encoding="utf-8")
    assert "本卡只做主题识别、报告包范围选择、证据检索和输出组织" in topic
    assert "不新增命理断语" in topic
    assert "领域修正规则由 `natal-synthesis.md` 与八字侧内部方法论卡消费" in topic
    assert "## 主题修正规则" not in topic
    assert "财多身弱" not in topic
    assert "隐性妻星" not in topic


def test_side_rules_are_not_duplicated_in_topic():
    owners = {
        "隐性配偶星": "natal-bazi-family.md",
        "隐性财源": "natal-bazi-wealth.md",
        "成年深造": "natal-bazi-study.md",
        "五行均衡": "natal-bazi-wuxing-health.md",
        "方向与阶段分开": "natal-bazi-career.md",
        "外貌只作气质取向": "natal-bazi-personality.md",
    }
    topic = (SKILL_ROOT / "references" / "natal-app-topic.md").read_text(encoding="utf-8")
    for marker, filename in owners.items():
        owner = (SKILL_ROOT / "references" / filename).read_text(encoding="utf-8")
        assert marker in owner, (filename, marker)
        assert marker not in topic, (filename, marker)


def test_synthesis_is_presentation_not_new_assertions():
    text = (SKILL_ROOT / "references" / "natal-synthesis.md").read_text(encoding="utf-8")
    assert "所有权边界" in text
    assert "不新增断语、不改档位、不推算应期" in text
    assert "若规则需要的因子或断语缺失，相关解释写「不可用」" in text
