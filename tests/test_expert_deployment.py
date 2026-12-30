"""Contracts for the single Liki expert deployment and assembly image."""

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from _helpers import ROOT


class ExpertDeploymentTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.mkdtemp(prefix="liki-expert-")
        self.out = Path(self._tmp)
        self.addCleanup(shutil.rmtree, self._tmp, ignore_errors=True)

    def generate(self):
        script = ROOT / "scripts/generate_deployment.py"
        subprocess.run(
            [sys.executable, str(script), "--out", str(self.out), *self.arguments],
            check=True,
        )
        manifest = self.out / "liki-expert" / "deployment.json"
        return json.loads(manifest.read_text(encoding="utf-8")), manifest.parent

    @property
    def arguments(self):
        return []

    def test_generates_single_chat_expert(self):
        deployment, _root = self.generate()
        build_id = subprocess.check_output(
            ["git", "-C", str(ROOT), "rev-parse", "--short=12", "HEAD"], text=True
        ).strip()
        self.assertEqual(deployment["metadata"], {"name": "liki-expert", "version": build_id})
        agents = deployment["spec"]["agents"]
        self.assertEqual(len(agents), 1)
        agent = agents[0]
        self.assertEqual(agent["name"], "liki")
        self.assertEqual(agent["version"], build_id)
        self.assertEqual(agent["mode"], "chat")
        self.assertEqual(agent["sub_agents"], [])
        self.assertTrue(agent["description"].startswith("Liki Astrologer (Pro) covers"))
        self.assertNotIn("sharedState", agent)
        self.assertEqual(
            deployment["spec"]["mcpServers"],
            [{"name": "counsel", "endpointEnv": "COUNSEL_MCP_URL"}],
        )

    def test_retires_agui_shared_state(self):
        config = (ROOT / "distribution/liki-expert/deployment.yaml").read_text(encoding="utf-8")
        adapter = (ROOT / "distribution/liki-expert/host-adapter.md").read_text(encoding="utf-8")
        self.assertNotIn("sharedState", config)
        self.assertNotIn("AG-UI 考时候选同步", adapter)

    def test_tool_allowlist_validates_against_catalog(self):
        catalog = self.out / "tool-catalog.json"
        catalog.write_text(json.dumps({
            "servers": {"counsel": {"tools": [
                "time_now", "city_info", "subject_candidates",
                "natal_chart", "natal_liupan", "natal_bond",
                "bazi_yongshen", "natal_query", "natal_liunian_query",
                "natal_report_pack",
                "naming_surname", "naming_pick", "naming_character",
                "naming_compose", "naming_check",
                "liuyao_qigua", "liuyao_ask", "qimen_ask",
                "huangli_ask", "fengshui_ask",
            ]}}
        }), encoding="utf-8")
        script = ROOT / "scripts/generate_deployment.py"
        valid = subprocess.run([
            sys.executable, str(script), "--out", str(self.out / "valid"),
            "--tool-catalog", str(catalog),
        ], capture_output=True, text=True)
        self.assertEqual(valid.returncode, 0, valid.stderr)

        catalog.write_text(json.dumps({
            "servers": {"counsel": {"tools": ["time_now"]}}
        }), encoding="utf-8")
        invalid = subprocess.run([
            sys.executable, str(script), "--out", str(self.out / "invalid"),
            "--tool-catalog", str(catalog),
        ], capture_output=True, text=True)
        self.assertNotEqual(invalid.returncode, 0)
        self.assertIn("allowlist contains tools absent from catalog", invalid.stderr)

    def test_expert_has_the_complete_skill_surface(self):
        deployment, _root = self.generate()
        agent = deployment["spec"]["agents"][0]
        allow = agent["tools"]["allow"]
        self.assertNotIn("engine", allow)
        self.assertEqual(set(allow["counsel"]), {
            "time_now", "city_info", "subject_candidates",
            "natal_chart", "natal_liupan", "natal_bond",
            "bazi_yongshen", "natal_query", "natal_liunian_query",
            "natal_report_pack",
            "naming_surname", "naming_pick", "naming_character",
            "naming_compose", "naming_check",
            "liuyao_qigua", "liuyao_ask", "qimen_ask",
            "huangli_ask", "fengshui_ask",
        })
        self.assertNotIn("liki", allow)
        self.assertNotIn("bazi_chart", allow["counsel"])
        self.assertNotIn("ziwei_chart", allow["counsel"])
        self.assertNotIn("bazi_liupan", allow["counsel"])
        self.assertNotIn("ziwei_liupan", allow["counsel"])

    def test_expert_binds_the_packaged_skill_root(self):
        deployment, _root = self.generate()
        agent = deployment["spec"]["agents"][0]
        self.assertEqual(agent["skills"], {"root": "/skills"})
        self.assertEqual(
            set(agent["tools"]["allow"]["skilltoolset"]),
            {"list_skills", "load_skill", "load_skill_resource"},
        )

    def test_instruction_is_canonical_skill_plus_internal_host_adapter(self):
        deployment, root = self.generate()
        agent = deployment["spec"]["agents"][0]
        path = root / agent["instruction"]["path"]
        text = path.read_text(encoding="utf-8")
        self.assertLess(path.stat().st_size, 6_144)
        self.assertIn("## 统一硬边界", text)
        self.assertIn("## 内部档案同步", text)
        self.assertNotIn("sync_ui", text)
        self.assertNotIn("sharedState", text)
        self.assertIn("standard_time", text)
        self.assertNotIn("## 流程", text)
        self.assertNotIn("## 边界条件", text)

    def test_assembly_dockerfile_copies_generated_deployment_and_skills(self):
        dockerfile = (ROOT / "assembly/Dockerfile").read_text(encoding="utf-8")
        self.assertIn("ARG BASE_IMAGE", dockerfile)
        self.assertIn("COPY dist/deployment/ ${DEPLOYMENT_DIR}/", dockerfile)
        self.assertIn("COPY dist/skills/ /skills/", dockerfile)


if __name__ == "__main__":
    unittest.main()
