"""Natal product focus must be one primary report, not topic routing."""

import re

from _helpers import SKILL_ROOT


def test_natal_entry_sends_all_first_questions_to_mingshu():
    entry = (SKILL_ROOT / "references" / "natal-ENTRY.md").read_text(encoding="utf-8")
    mingshu_ref = "references/natal-app-mingshu.md"
    assert entry.count(mingshu_ref) >= 1
    for intent in (
        "给我出命书",
        "没说目的",
        "首次问婚姻、事业、财运",
    ):
        assert intent in entry
    assert "首次问婚姻、事业、财运、健康、学业、性格、六亲 | 先出完整命书" in entry
    assert "不要把本命域拆成" in entry
    assert "直接输出完整命书" in entry


def test_mingshu_is_the_default_report_not_an_opening_flow():
    text = (SKILL_ROOT / "references" / "natal-app-mingshu.md").read_text(encoding="utf-8")
    assert "命书是本命域唯一默认产品" in text
    assert "不要先问“要看全书还是单主题”" in text
    assert "不输出中间摘要、编号选项或“是否继续”" in text
    assert "一次性输出完整命书" in text
    assert "5000–7000" in text
    assert "未来十年逐年节奏" in text
    assert "近期行动清单" in text
    assert "完成检查" in text
    # No blocking pre-report choice or copyable example dates.
    assert "选项 1.正确" not in text
    assert not re.search(r"\b(?:19|20)\d{2}\b", text)


def test_topic_card_is_post_report_only():
    text = (SKILL_ROOT / "references" / "natal-app-topic.md").read_text(encoding="utf-8")
    assert "只处理**已经出过完整命书**后的单一主题追问" in text
    assert "先进入 `natal-app-mingshu.md` 出完整命书" in text
    assert "不用本卡做前置分流" in text


def test_internal_layers_do_not_reintroduce_topic_routing():
    for name in ("natal-bazi-ENTRY.md", "natal-ziwei-ENTRY.md"):
        text = (SKILL_ROOT / "references" / name).read_text(encoding="utf-8")
        assert "对应 app 卡" not in text
        assert "任务路由" not in text


def test_calibration_supports_report_flow_and_has_no_copyable_example_dates():
    text = (SKILL_ROOT / "references" / "natal-app-calibration.md").read_text(encoding="utf-8")
    assert "命书内考时" in text
    assert "一次紧凑追问" in text
    assert "条件性命书" in text
    assert "不要让用户在考时后再选择一次" in text
    assert not re.search(r"\b(?:19|20)\d{2}\b", text)
