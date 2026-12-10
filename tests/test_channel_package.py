"""Contract tests for channel-specific Liki distribution packages."""

import json
import struct
import sys
from pathlib import Path

import yaml

from _helpers import ROOT

sys.path.insert(0, str(ROOT / "scripts"))
import build_channel_package as gen  # noqa: E402


def test_catalog_declares_four_packages():
    assert set(gen.load_catalog()["packages"]["skillhub"]) == {"free", "pro"}
    assert gen.load_package("skillhub", "free")["top"] == "liki-free"
    assert gen.load_package("skillhub", "pro")["top"] == "liki-pro"
    assert gen.load_package("workbuddy", "free")["top"] == "liki-free"
    assert gen.load_package("workbuddy", "pro")["top"] == "liki-pro"
    assert gen.load_catalog()["packages"]["workbuddy"]["maxTurns"] == 40

    free = gen.load_variant("free")
    pro = gen.load_variant("pro")
    assert set(free["mcpServers"]) == {"counsel"}
    assert set(pro["mcpServers"]) == {"counsel"}
    assert free["payment"]["enabled"] is False
    assert pro["payment"]["enabled"] is True


def test_workbuddy_pro_manifest_is_generated_without_source_mirror():
    files = gen.package_manifest("workbuddy", "pro")
    assert files["liki-pro/.mcp.json"]
    assert files["liki-pro/agents/liki-pro.md"]
    assert files["liki-pro/skills/liki/SKILL.md"]
    assert files["liki-pro/.codebuddy-plugin/plugin.json"]
    mcp = json.loads(files["liki-pro/.mcp.json"])
    assert set(mcp["mcpServers"]) == {"counsel"}
    assert mcp["mcpServers"]["counsel"]["type"] == "http"
    assert mcp["mcpServers"]["counsel"]["x-workbuddy"]["auth"]["type"] == "none"
    pro_text = (
        files["liki-pro/agents/liki-pro.md"].decode()
        + files["liki-pro/skills/liki/SKILL.md"].decode()
    )
    assert "Payment-Needed" in pro_text
    assert "is_calibrated" not in pro_text
    assert "sync_ui" not in pro_text

    references = {name for name in files if name.startswith("liki-pro/skills/liki/references/")}
    canonical = {
        f"liki-pro/skills/liki/references/{path.name}"
        for path in (ROOT / "skills/liki/references").glob("*.md")
    }
    assert references == canonical
    assert not (ROOT / "distribution/workbuddy/liki-pro/skills").exists()


def test_workbuddy_free_manifest_has_no_payment_flow():
    files = gen.package_manifest("workbuddy", "free")
    for required in (
        "liki-free/.mcp.json",
        "liki-free/agents/liki-free.md",
        "liki-free/skills/liki/SKILL.md",
        "liki-free/.codebuddy-plugin/plugin.json",
        "liki-free/avatars/expert.png",
        "liki-free/skills/liki/feedback.schema.json",
        "liki-free/skills/liki/scripts/feedback.py",
    ):
        assert files[required]
    mcp = json.loads(files["liki-free/.mcp.json"])
    assert set(mcp["mcpServers"]) == {"counsel"}
    assert all(server["type"] == "http" for server in mcp["mcpServers"].values())
    rendered = files["liki-free/agents/liki-free.md"] + files["liki-free/skills/liki/SKILL.md"]
    assert b"Payment-Needed" not in rendered
    assert b"Payment-Proof" not in rendered

def test_skillhub_frontmatter_uses_platform_dialects():
    for variant, slug in (("free", "liki"), ("pro", "liki-pro")):
        package = gen.load_package("skillhub", variant)
        payload = gen.package_manifest("skillhub", variant)[f"{package['top']}/SKILL.md"]
        text = payload.decode()
        assert text.startswith("---\n")
        metadata = yaml.safe_load(text.split("---\n")[1])
        assert metadata["name"] == slug
        assert metadata["slug"] == slug
        assert metadata["displayName"] == metadata["display_name"]
        assert metadata["summary"] == metadata["description_zh"]
        assert "channel:free" not in text


def test_free_and_pro_packages_share_methodology_payloads():
    for channel in ("skillhub", "workbuddy"):
        packages = {variant: gen.package_manifest(channel, variant) for variant in ("free", "pro")}
        reference_prefix = "references/" if channel == "skillhub" else "skills/liki/references/"
        normalized = {}
        for variant, files in packages.items():
            normalized[variant] = {
                name.split(reference_prefix, 1)[1]: payload
                for name, payload in files.items()
                if reference_prefix in name
            }
        assert set(normalized["free"]) == set(normalized["pro"])
        assert normalized["free"] == normalized["pro"]

        if channel == "workbuddy":
            core_prefix = "skills/liki/"
            core = {}
            for variant, files in packages.items():
                core[variant] = {
                    name.split(core_prefix, 1)[1]: payload
                    for name, payload in files.items()
                    if core_prefix in name
                }
            assert set(core["free"]) == set(core["pro"])
            assert sorted(
                name for name, payload in core["free"].items() if payload != core["pro"][name]
            ) == ["SKILL.md"]

    free_files = gen.package_manifest("skillhub", "free")
    pro_files = gen.package_manifest("skillhub", "pro")
    normalized_free = {
        name.split("/", 1)[1]: payload for name, payload in free_files.items() if name != "__artifact__"
    }
    normalized_pro = {
        name.split("/", 1)[1]: payload for name, payload in pro_files.items() if name != "__artifact__"
    }
    assert set(normalized_free) == set(normalized_pro)
    differences = sorted(
        name
        for name, payload in normalized_free.items()
        if payload != normalized_pro[name]
    )
    assert differences == [".mcp.json", "SKILL.md"]


def test_paid_skill_changes_only_identity_and_payment_guidance():
    payment = (
        ROOT / "distribution/workbuddy/liki-pro/overlays/payment.md"
    ).read_text(encoding="utf-8").strip()
    identity_fields = {
        "name",
        "display_name",
        "display_name_en",
        "description",
        "description_zh",
        "description_en",
        "slug",
        "displayName",
        "summary",
    }
    documents = {
        "skillhub": (
            "liki-free/SKILL.md",
            "liki-pro/SKILL.md",
        ),
        "workbuddy": (
            "liki-free/skills/liki/SKILL.md",
            "liki-pro/skills/liki/SKILL.md",
        ),
    }
    for channel, (free_name, pro_name) in documents.items():
        free_files = gen.package_manifest(channel, "free")
        pro_files = gen.package_manifest(channel, "pro")
        free = free_files[free_name].decode("utf-8")
        pro = pro_files[pro_name].decode("utf-8")
        free_frontmatter = yaml.safe_load(free.split("---\n")[1])
        pro_frontmatter = yaml.safe_load(pro.split("---\n")[1])
        changed_fields = {
            key
            for key in set(free_frontmatter) | set(pro_frontmatter)
            if free_frontmatter.get(key) != pro_frontmatter.get(key)
        }
        assert changed_fields <= identity_fields

        free_body = free.split("---\n", 2)[2]
        pro_body = pro.split("---\n", 2)[2]
        free_identity = next(
            line for line in free_body.splitlines() if line.startswith("你是灵机")
        )
        pro_identity = next(
            line for line in pro_body.splitlines() if line.startswith("你是灵机")
        )
        assert "## 付费工具与支付回执" in pro
        assert "## 付费工具与支付回执" not in free
        assert "Payment-Needed" in pro
        assert "Payment-Needed" not in free
        normalized_pro = pro_body.replace(pro_identity, free_identity, 1).replace(payment, "", 1)
        assert [line for line in normalized_pro.splitlines() if line.strip()] == [
            line for line in free_body.splitlines() if line.strip()
        ]


def test_workbuddy_plugin_is_projected_from_market_metadata():
    for variant in ("free", "pro"):
        package = gen.load_package("workbuddy", variant)
        plugin = gen.plugin_doc(variant, package["top"])
        expected_display = "灵机（专业版）" if variant == "pro" else "灵机"
        expected_profession = "Liki Astrologer (Pro)" if variant == "pro" else "Liki Astrologer"
        assert plugin["displayName"]["zh"] == expected_display
        assert plugin["profession"]["en"] == expected_profession
        assert len(plugin["quickPrompts"]) == 3
        assert plugin["defaultInitPrompt"] == plugin["quickPrompts"][0]


def test_workbuddy_avatars_are_platform_safe():
    for package_id in ("liki-free", "liki-pro"):
        svg = ROOT / "distribution/workbuddy" / package_id / "avatars/expert.svg"
        png = ROOT / "distribution/workbuddy" / package_id / "avatars/expert.png"
        svg_text = svg.read_text(encoding="utf-8")
        assert "<text" not in svg_text
        assert "font-family" not in svg_text
        payload = png.read_bytes()
        assert payload[:8] == b"\x89PNG\r\n\x1a\n"
        assert struct.unpack(">II", payload[16:24]) == (512, 512)


def test_builder_writes_and_verifies_zip(tmp_path: Path):
    for channel in ("skillhub", "workbuddy"):
        for variant in ("free", "pro"):
            target = tmp_path / channel / f"liki-{variant}.zip"
            generated = gen.build(channel, variant, target)
            assert generated == target
            assert gen.check(channel, variant, target) == 0
