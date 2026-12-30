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
    assert "默认只处理**已经出过完整命书**后的单一主题追问" in text
    assert "先进入 `natal-app-mingshu.md` 出完整命书" in text
    assert "不用本卡做前置分流" in text
    assert "唯一例外：用户明确拒绝完整命书" in text
    assert "快速条件性回答，非完整命书" in text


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


def test_root_and_natal_flow_do_not_stop_after_nonblocking_tools():
    root = (SKILL_ROOT / "SKILL.md").read_text(encoding="utf-8")
    entry = (SKILL_ROOT / "references" / "natal-ENTRY.md").read_text(encoding="utf-8")
    mingshu = (SKILL_ROOT / "references" / "natal-app-mingshu.md").read_text(encoding="utf-8")
    assert "⛔ 阻塞确认步骤必须停止等待用户" in root
    assert "不要输出中间摘要、编号选项或“是否继续”" in root
    assert "非阻塞工具成功后进入当前 ENTRY 的最终输出契约" in root
    assert "非阻塞工具成功后进入当前 ENTRY 的最终输出契约" in entry
    assert "直接输出完整命书" in mingshu
    assert "不得静默截断后伪装成完整命书" in mingshu


def test_runtime_yongshen_enum_and_strength_are_aligned():
    yongshen = (SKILL_ROOT / "references" / "natal-bazi-yongshen.md").read_text(encoding="utf-8")
    synthesis = (SKILL_ROOT / "references" / "natal-synthesis.md").read_text(encoding="utf-8")
    assert "`resolved`" in yongshen
    assert "`partial`" in yongshen
    assert "`needs_review`" in yongshen
    assert "`unresolved`" in yongshen
    assert "需复核=" not in yongshen
    assert "`需复核 / unresolved`" not in yongshen
    assert "`partial` 可继续解释，但不得写成确定喜忌" in yongshen
    assert "`needs_review` 只给观察项并说明待复核" in yongshen
    assert "`unresolved` 的相关结论输出「不可用」" in yongshen
    assert "以下各节是表达修正规则，不是授权 LLM 从符号组合推导新命理结论" in synthesis


def test_mingshu_maps_chapters_to_side_methodology_cards():
    text = (SKILL_ROOT / "references" / "natal-app-mingshu.md").read_text(encoding="utf-8")
    assert "### 章节主题 → 规则卡" in text
    assert "| 命局结构与人生主线 | `natal-bazi-yongshen.md`、`natal-bazi-wangshuai.md`、`natal-synthesis.md` |" in text
    assert "| 事业定位与十年战略 | `natal-bazi-career.md`、`natal-synthesis.md` |" in text
    assert "| 感情婚姻与亲密关系 | `natal-bazi-family.md`、`natal-synthesis.md` |" in text
    assert "| 健康压力与能量管理 | `natal-bazi-wuxing-health.md`、`natal-synthesis.md` |" in text
    assert "规则卡只解释工具证据，不新增断语" in text


def test_mingshu_has_output_length_fallback_and_quick_answer_exception():
    text = (SKILL_ROOT / "references" / "natal-app-mingshu.md").read_text(encoding="utf-8")
    topic = (SKILL_ROOT / "references" / "natal-app-topic.md").read_text(encoding="utf-8")
    assert "### 输出长度降级" in text
    assert "host 应配置足够的 max output tokens" in text
    assert "不得静默截断后伪装成完整命书" in text
    assert "用户明确拒绝完整命书" in text
    assert "快速条件性回答路径" in text
    assert topic.index("唯一例外：用户明确拒绝完整命书") < topic.index("## 主题与证据")
