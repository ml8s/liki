"""Core structure and safety contracts for the unified Liki skill."""

import json
import re
import sys
from pathlib import Path

import yaml

from _helpers import ROOT, SKILL_ROOT

sys.path.insert(0, str(ROOT / "scripts"))
import build_channel_package as gen  # noqa: E402

DOMAINS = ("natal", "divination", "fengshui", "naming")
CARD_TOKEN = re.compile(r"`((?:references/)?[A-Za-z0-9_/-]+\.md|SKILL\.md)`")


def _resolve_card(skill_root: Path, token: str) -> Path | None:
    if "/" not in token and token != "SKILL.md":
        candidate = skill_root / "references" / token
        return candidate if candidate.is_file() else None
    if token.startswith("references/"):
        candidate = skill_root / token
        return candidate if candidate.is_file() else None
    if token == "SKILL.md":
        return skill_root / "SKILL.md"
    return None


def test_liki_root_has_one_entry_and_domain_routing_entries():
    assert (SKILL_ROOT / "SKILL.md").is_file()
    for domain in DOMAINS:
        assert (SKILL_ROOT / "references" / f"{domain}-ENTRY.md").is_file(), domain


def test_shared_runtime_files_are_not_duplicated():
    assert [p.relative_to(SKILL_ROOT) for p in SKILL_ROOT.rglob("feedback.py")] == [
        Path("scripts/feedback.py")
    ]
    assert [
        p.relative_to(SKILL_ROOT) for p in SKILL_ROOT.rglob("feedback.schema.json")
    ] == [Path("feedback.schema.json")]
    assert [p.relative_to(SKILL_ROOT) for p in SKILL_ROOT.rglob("FAQ.md")] == [
        Path("references/FAQ.md")
    ]


def test_skill_has_no_nested_python_manifests():
    assert [p.relative_to(SKILL_ROOT) for p in SKILL_ROOT.rglob("requirements*.txt")] == []


def test_root_entry_is_a_lightweight_router():
    lines = (SKILL_ROOT / "SKILL.md").read_text(encoding="utf-8").splitlines()
    assert len(lines) <= 120
    assert "## MCP 前置" in lines
    assert "## 统一硬边界" in lines
    assert "## 输出契约" in lines
    assert "## 语言协议" in lines


def test_root_blocks_model_invented_mingli_facts_and_example_reuse():
    text = (SKILL_ROOT / "SKILL.md").read_text(encoding="utf-8")
    assert "不使用通用命理知识新增断语" in text
    assert "示例命盘、结论、年份和断语不得迁移到用户输出" in text


def test_root_uses_report_pack_runtime_contract_and_nonblocking_output_rule():
    text = (SKILL_ROOT / "SKILL.md").read_text(encoding="utf-8")
    assert "工具返回的唯一用神裁决是全局唯一口径" in text
    assert "方法论卡只决定表达强度、章节归属和现实建议" in text
    assert "非阻塞工具成功后进入当前 ENTRY 的最终输出契约" in text
    assert "因子快照" not in text


def test_natal_layers_are_orthogonal():
    root_entry = (SKILL_ROOT / "references" / "natal-ENTRY.md").read_text(encoding="utf-8")
    assert "八字侧" in root_entry and "紫微侧" in root_entry
    assert "references/natal-bazi-ENTRY.md" in root_entry
    assert "references/natal-ziwei-ENTRY.md" in root_entry
    for side, other in (("bazi", "ziwei"), ("ziwei", "bazi")):
        entry = (SKILL_ROOT / "references" / f"natal-{side}-ENTRY.md").read_text(encoding="utf-8")
        assert "## 方法论定位" in entry or "## 方法论索引" in entry, side
        assert f"natal-{other}-" not in entry, side
        cards = {
            card.name
            for card in (SKILL_ROOT / "references").glob(f"natal-{side}-*.md")
            if card.name != f"natal-{side}-ENTRY.md"
        }
        routed = set(
            re.findall(rf"`(?:references/)?(natal-{side}-[A-Za-z0-9_-]+\.md)`", entry)
        )
        assert cards == routed, (side, sorted(cards - routed), sorted(routed - cards))


def test_naming_does_not_silently_default_missing_hour():
    naming = (SKILL_ROOT / "references" / "naming-app-naming.md").read_text(encoding="utf-8")
    assert "默认取午时" not in naming
    assert "默认时辰" not in naming
    assert "时辰模糊：先问一次" in naming
    assert "期望五行分支" in naming


def test_root_mcp_uses_explicit_free_surface():
    text = (SKILL_ROOT / "SKILL.md").read_text(encoding="utf-8")
    assert all(domain in text for domain in DOMAINS)
    assert not re.search(r"liki-(?:natal|divination|fengshui|naming)", text)
    manifest = json.loads((SKILL_ROOT / ".mcp.json").read_text(encoding="utf-8"))
    assert manifest["mcpServers"] == {
        "counsel": {
            "type": "streamableHttp",
            "url": "https://liki.tokflux.com/free/mcp",
        },
    }
    assert manifest["x-workflows"]["workflows"]["natal.mingshu"]["writer"]["tools"] == "none"


def test_mcp_tool_calls_are_centralized_in_natal_workflow():
    deployment = yaml.safe_load(
        (ROOT / "distribution/liki-expert/deployment.yaml").read_text(encoding="utf-8")
    )
    tools = deployment["agent"]["tools"]["allow"]["counsel"]
    assert len(tools) == 20
    central_workflow = {
        SKILL_ROOT / "references" / "natal-ENTRY.md",
        SKILL_ROOT / "references" / "natal-app-mingshu.md",
    }
    offenders = []
    for path in sorted(SKILL_ROOT.rglob("*.md")):
        text = path.read_text(encoding="utf-8")
        if path in central_workflow:
            continue
        for tool in tools:
            if re.search(rf"\b{re.escape(tool)}\b", text):
                offenders.append(f"{path.relative_to(SKILL_ROOT)}:{tool}")
    assert offenders == []


def test_natal_workflow_method_names_are_bound_only_in_mcp_manifest():
    manifest = json.loads((SKILL_ROOT / ".mcp.json").read_text(encoding="utf-8"))
    steps = manifest["x-workflows"]["workflows"]["natal.mingshu"]["preflight"]
    assert [(step["server"], step["tool"]) for step in steps] == [
        ("counsel", "natal_report_pack"),
    ]
    deployment = yaml.safe_load(
        (ROOT / "distribution/liki-expert/deployment.yaml").read_text(encoding="utf-8")
    )
    tools = deployment["agent"]["tools"]["allow"]["counsel"]
    for path in SKILL_ROOT.rglob("*.md"):
        text = path.read_text(encoding="utf-8")
        called = {
            tool for tool in tools if re.search(rf"\b{re.escape(tool)}\b", text)
        }
        assert called == set(), (path.name, called)


def test_root_skill_references_no_expert_pack_ids():
    pack_id = re.compile(r"liki-(?:bazi|ziwei|liuyao|qimen|fengshui|naming)")
    offenders = []
    for path in sorted(SKILL_ROOT.rglob("*")):
        if not path.is_file() or "__pycache__" in path.parts or path.suffix not in {
            ".py",
            ".md",
            ".json",
            ".yaml",
            ".yml",
            ".txt",
        }:
            continue
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if pack_id.search(line):
                offenders.append(f"{path.relative_to(SKILL_ROOT)}:{number}")
    assert offenders == []


def test_channel_packages_do_not_expose_internal_host_protocol():
    for channel in ("skillhub", "workbuddy"):
        for variant in ("free", "pro"):
            files = gen.package_manifest(channel, variant)
            for name, payload in files.items():
                if not name.endswith((".md", ".json", ".py")):
                    continue
                text = payload.decode("utf-8")
                assert "## 内部档案同步" not in text, (channel, variant, name)
                assert "sync_ui" not in text, (channel, variant, name)
                assert "is_calibrated" not in text, (channel, variant, name)


def test_workbuddy_plugin_manifests_include_display_description():
    for variant in ("free", "pro"):
        files = gen.package_manifest("workbuddy", variant)
        plugin_name = next(
            name
            for name in files
            if name.endswith("/.codebuddy-plugin/plugin.json")
        )
        plugin = json.loads(files[plugin_name])
        description = plugin.get("displayDescription")
        assert isinstance(description, dict)
        assert description.get("zh")
        assert description.get("en")
        width = len([char for char in description["zh"] if not char.isspace()])
        assert 40 <= width <= 50


def test_channel_manifests_use_only_canonical_methodology_files():
    canonical = {path.name for path in (SKILL_ROOT / "references").glob("*.md")}
    for channel in ("skillhub", "workbuddy"):
        for variant in ("free", "pro"):
            files = gen.package_manifest(channel, variant)
            top = gen.load_package(channel, variant)["top"]
            prefix = f"{top}/references/" if channel == "skillhub" else f"{top}/skills/liki/references/"
            names = {
                Path(name).name
                for name in files
                if prefix in name
            }
            assert names == canonical, (channel, variant)


def test_domain_app_cards_are_reachable_from_entry():
    for domain in DOMAINS:
        cards = sorted((SKILL_ROOT / "references").glob(f"{domain}-app-*.md"))
        assert cards, domain
        entry = SKILL_ROOT / "references" / f"{domain}-ENTRY.md"
        seen: set[Path] = set()
        queue = [entry]
        while queue:
            doc = queue.pop()
            if doc in seen:
                continue
            seen.add(doc)
            for token in CARD_TOKEN.findall(doc.read_text(encoding="utf-8")):
                target = _resolve_card(SKILL_ROOT, token)
                if target is not None and target not in seen:
                    queue.append(target)
        orphans = [card.relative_to(SKILL_ROOT) for card in cards if card not in seen]
        assert orphans == [], f"{domain}: orphan app cards: {orphans}"


def test_natal_topic_cards_are_consolidated():
    app_cards = {
        path.name for path in (SKILL_ROOT / "references").glob("natal-app-*.md")
    }
    assert app_cards == {
        "natal-app-calibration.md",
        "natal-app-compatibility.md",
        "natal-app-mingshu.md",
        "natal-app-topic.md",
    }


def test_report_and_topic_cards_have_professional_quality_contracts():
    mingshu = (SKILL_ROOT / "references" / "natal-app-mingshu.md").read_text(encoding="utf-8")
    topic = (SKILL_ROOT / "references" / "natal-app-topic.md").read_text(encoding="utf-8")
    assert "专业写作规则" in mingshu
    assert "主线优先" in mingshu
    assert "章节公式" in mingshu
    assert "证据与降级" in mingshu
    assert "总评写法" in mingshu
    assert "先用当前时间事实能力确认当前年" in mingshu
    assert "不得用模型记忆日期替代" in mingshu
    manifest = json.loads((SKILL_ROOT / ".mcp.json").read_text(encoding="utf-8"))
    assert manifest["x-workflows"]["workflows"]["natal.mingshu"]["preflight"] == [
        {
            "server": "counsel",
            "tool": "natal_report_pack",
            "arguments": manifest["x-workflows"]["workflows"]["natal.mingshu"]["preflight"][0]["arguments"],
        }
    ]
    assert "只消费 `命书报告包` 返回的证据" in mingshu
    assert "5000–7000" in mingshu
    assert "开卷总评与本期关注" in mingshu
    assert "事业定位与十年战略" in mingshu
    assert "财富结构与金钱策略" in mingshu
    assert "感情婚姻与亲密关系" in mingshu
    assert "未来十年逐年节奏" in mingshu
    assert "近期行动清单" in mingshu
    assert "直接输出完整命书" in mingshu
    assert "全书模式" not in mingshu
    assert "快速模式" not in mingshu
    assert "对应 app 卡" not in mingshu
    assert "natal_chart" not in mingshu
    assert "报告包主题 → 命书章节" in mingshu
    assert "| 命局结构与人生主线 | chart_structure |" in mingshu
    assert "| 家庭六亲与支持系统 | family, children, origin, social |" in mingshu
    assert "bazi_yongshen" not in mingshu
    assert "natal_query" not in mingshu
    assert "natal_liunian_query" not in mingshu
    entry = (SKILL_ROOT / "references" / "natal-ENTRY.md").read_text(encoding="utf-8")
    assert "命书主流程" in entry
    assert "首次本命咨询默认直接出完整命书" in entry
    assert "考时不是前置业务入口" in entry
    assert "（全书模式）" not in entry
    assert "（快速模式）" not in entry
    manifest = json.loads((SKILL_ROOT / ".mcp.json").read_text(encoding="utf-8"))
    assert "natal.mingshu" in manifest["x-workflows"]["workflows"]
    assert "natal_chart" not in entry
    assert "bazi_yongshen" not in entry
    assert "natal_query" not in entry
    assert "natal_liunian_query" not in entry
    assert "主题与证据" in topic
    assert "证据所有权" in topic
    assert "主题修正规则" not in topic
    assert "领域修正规则由 `natal-synthesis.md` 与八字侧内部方法论卡消费" in topic
    assert "组稿公式" in topic
    # Narrative examples use placeholders, not copyable calendar years.
    assert not re.search(r"\b(?:19|20)\d{2}\b", mingshu)
    assert not re.search(r"\b(?:19|20)\d{2}\b", topic)


def test_card_references_are_unambiguous_paths():
    offenders = []
    docs = [SKILL_ROOT / "SKILL.md", SKILL_ROOT / "references" / "FAQ.md"]
    docs.extend(sorted((SKILL_ROOT / "references").glob("*.md")))
    for doc in docs:
        for number, line in enumerate(doc.read_text(encoding="utf-8").splitlines(), 1):
            for token in CARD_TOKEN.findall(line):
                if _resolve_card(SKILL_ROOT, token) is None:
                    offenders.append(f"{doc.relative_to(SKILL_ROOT)}:{number}: {token}")
    assert offenders == []
