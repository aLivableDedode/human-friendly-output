"""Unit tests for lint_readability.py and repository dogfooding."""

import json
from pathlib import Path
import subprocess
import sys
import unittest

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import lint_readability as linter  # noqa: E402


class LintRuleTests(unittest.TestCase):
    def test_wide_table_error_and_warning(self):
        warn_md = "| A | B | C | D | E | F |\n|---|---|---|---|---|---|\n| 1 | 2 | 3 | 4 | 5 | 6 |\n"
        err_md = "| A | B | C | D | E | F | G |\n|---|---|---|---|---|---|---|\n| 1 | 2 | 3 | 4 | 5 | 6 | 7 |\n"
        ok_md = "| A | B | C | D | E |\n|---|---|---|---|---|\n| 1 | 2 | 3 | 4 | 5 |\n"
        self.assertEqual([f["severity"] for f in linter.lint_text(warn_md)], ["warning"])
        self.assertEqual([f["severity"] for f in linter.lint_text(err_md)], ["error"])
        self.assertEqual(linter.lint_text(ok_md), [])

    def test_details_block_exempts_top_level_density(self):
        md = (
            "## 核心结论\n\n正常摘要。\n\n"
            "<details>\n<summary>展开明细</summary>\n\n"
            "| A | B | C | D | E | F | G |\n|---|---|---|---|---|---|---|\n| 1 | 2 | 3 | 4 | 5 | 6 | 7 |\n\n"
            "</details>\n"
        )
        self.assertEqual(linter.lint_text(md), [])

    def test_bare_id_cluster_detection(self):
        bad = "本次改动涉及 R3、R7、C2，请重点回归。\n"
        good = "本次改动涉及 R3（终身限一次）、R7（失败回滚）与 C2（提交换绑接口）。\n"
        good_code = "代码里定义了 `R3, R7` 常量。\n"
        self.assertEqual([f["rule"] for f in linter.lint_text(bad)], ["BARE_ID_CLUSTER"])
        self.assertEqual(linter.lint_text(good), [])
        self.assertEqual(linter.lint_text(good_code), [])

    def test_ai_filler_and_excessive_bold(self):
        bad = "这是一个非常好的问题，**第一**、**第二**、**第三**、**第四**都很关键。\n"
        rules = {f["rule"] for f in linter.lint_text(bad)}
        self.assertIn("AI_FILLER", rules)
        self.assertIn("EXCESSIVE_BOLD", rules)

    def test_long_paragraph_and_long_sentence(self):
        long_para = "\n".join(["这是短句。"] * 6) + "\n"
        long_cn = "这是一个没有任何标点停顿而且不断往里面塞入各种条件和从句导致人脑工作记忆瞬间溢出完全不知道主语在干什么的超级长句子而且还继续补充额外说明示例。\n"
        self.assertIn("LONG_PARAGRAPH", {f["rule"] for f in linter.lint_text(long_para)})
        self.assertIn("LONG_CN_SENTENCE", {f["rule"] for f in linter.lint_text(long_cn)})

    def test_ungrouped_long_list(self):
        items = "\n".join(f"- 第 {i} 条检查项" for i in range(1, 9)) + "\n"
        self.assertIn("UNGROUPED_LONG_LIST", {f["rule"] for f in linter.lint_text(items)})

    def test_frontmatter_and_fenced_code_are_ignored(self):
        md = (
            "---\nname: demo\ndescription: R1 R2 R3\n---\n\n"
            "## 核心结论\n\n简短说明。\n\n"
            "```markdown\n这是一个非常好的问题 R1、R2\n| 1 | 2 | 3 | 4 | 5 | 6 | 7 |\n```\n"
        )
        self.assertEqual(linter.lint_text(md), [])

    def test_missing_decision_header(self):
        md = "# 标题\n\n正文第一段。\n"
        self.assertIn(
            "MISSING_DECISION_HEADER",
            {f["rule"] for f in linter.lint_text(md, require_decision_header=True)},
        )


class RepoArtifactsTests(unittest.TestCase):
    def test_before_and_after_examples(self):
        before = (REPO_ROOT / "tests/fixtures/bad-wall-of-text.md").read_text(encoding="utf-8")
        before_rules = {f["rule"] for f in linter.lint_text(before, require_decision_header=True)}
        for expected in ("WIDE_TABLE", "BARE_ID_CLUSTER", "AI_FILLER", "LONG_PARAGRAPH", "UNGROUPED_LONG_LIST"):
            self.assertIn(expected, before_rules)

        after = (REPO_ROOT / "examples/good-human-first.md").read_text(encoding="utf-8")
        self.assertEqual(linter.lint_text(after, require_decision_header=True), [])

    def test_examples_directory_contains_only_passing_positive_examples(self):
        example_files = sorted((REPO_ROOT / "examples").glob("*.md"))
        self.assertTrue(example_files, "examples/ should contain at least one positive example")
        for path in example_files:
            content = path.read_text(encoding="utf-8")
            findings = linter.lint_text(content, path.name, require_decision_header=True)
            self.assertEqual(findings, [], f"{path.name} in examples/ failed strict lint: {findings}")

    def test_dogfood_skill_and_readme_strict(self):
        for rel in ("SKILL.md", "README.md"):
            content = (REPO_ROOT / rel).read_text(encoding="utf-8")
            findings = linter.lint_text(content, rel, require_decision_header=True)
            self.assertEqual(findings, [], f"{rel} failed strict lint: {findings}")

    def test_cli_json_and_exit_codes(self):
        script = str(REPO_ROOT / "scripts/lint_readability.py")
        ok = subprocess.run(
            [sys.executable, "-B", script, str(REPO_ROOT / "SKILL.md"), "--strict", "--json"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(ok.returncode, 0)
        payload = json.loads(ok.stdout)
        self.assertEqual(payload["status"], "PASS")
        self.assertEqual(payload["error_count"], 0)

        bad = subprocess.run(
            [sys.executable, "-B", script, str(REPO_ROOT / "tests/fixtures/bad-wall-of-text.md"), "--strict"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(bad.returncode, 1)

    def test_html_digest_template_has_no_external_cdn(self):
        html = (REPO_ROOT / "templates/review-digest.html.tpl").read_text(encoding="utf-8")
        self.assertNotIn("http://", html)
        self.assertNotIn("https://", html)
        self.assertEqual(html.count("<details"), html.count("</details>"))
        self.assertIn("<script>", html)
        self.assertIn("</script>", html)


if __name__ == "__main__":
    unittest.main()
