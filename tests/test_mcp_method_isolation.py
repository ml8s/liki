#!/usr/bin/env python3
"""Concrete MCP method names are bound only in the Skill-owned .mcp.json."""

import json
import os
import pathlib
import re
import unittest

from _helpers import ROOT, SKILL_ROOT

MANIFEST = SKILL_ROOT / ".mcp.json"
CATALOG = pathlib.Path(
    os.environ.get("TOOL_CATALOG", ROOT.parent / "liki-mcp" / "tools" / "mcp-tool-catalog.json")
)


class MCPMethodIsolation(unittest.TestCase):
    def test_manifest_binds_natal_mingshu(self):
        manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
        x_liki = manifest["x-workflows"]
        workflow = x_liki["workflows"]["natal.mingshu"]
        self.assertEqual(workflow["intent"], "natal")
        self.assertTrue(workflow["requires"]["subject_confirmed"])
        preflight = workflow["preflight"]
        self.assertEqual([(item["server"], item["tool"]) for item in preflight], [
            ("counsel", "natal_report_pack"),
        ])
        self.assertEqual(workflow["writer"]["tools"], "none")
        self.assertTrue(workflow["resources"])

    def test_authored_skill_content_has_no_concrete_mcp_methods(self):
        catalog = json.loads(CATALOG.read_text(encoding="utf-8"))
        method_names = {
            tool
            for server in catalog["servers"].values()
            for tool in server["tools"]
        }
        pattern = re.compile(r"\b(" + "|".join(map(re.escape, sorted(method_names))) + r")\b")
        offenders = []
        for path in SKILL_ROOT.rglob("*"):
            allowed_extensions = {".md", ".json", ".yaml", ".yml", ".py"}
            if path == MANIFEST or not path.is_file() or path.suffix.lower() not in allowed_extensions:
                continue
            for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
                match = pattern.search(line)
                if match:
                    offenders.append(f"{path.relative_to(SKILL_ROOT)}:{number}: {match.group(0)}")
        self.assertEqual(offenders, [])


if __name__ == "__main__":
    unittest.main()
