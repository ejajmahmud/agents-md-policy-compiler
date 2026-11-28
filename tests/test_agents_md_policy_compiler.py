import unittest
from agents_md_policy_compiler import compile_agents_hierarchy, is_path_forbidden


class TestAgentsMdPolicyCompiler(unittest.TestCase):
    def test_nearest_overrides_and_union_forbidden(self):
        docs = {
            "AGENTS.md": "## Commands\n- test: `pytest`\n- lint: `ruff check`\n## Forbidden\n- `.env*`\n## Rules\n- Keep functions small",
            "packages/billing/AGENTS.md": "## Commands\n- test: `pytest packages/billing`\n## Forbidden\n- `secrets/*.pem`\n## Rules\n- Use Decimal for money",
            "packages/auth/AGENTS.md": "## Commands\n- test: `pytest packages/auth`",
        }
        pol = compile_agents_hierarchy(docs, "packages/billing/invoice.py")
        self.assertEqual(pol.matched_files, ["AGENTS.md", "packages/billing/AGENTS.md"])
        self.assertEqual(pol.commands["test"], "pytest packages/billing")
        self.assertEqual(pol.commands["lint"], "ruff check")
        self.assertTrue(is_path_forbidden(pol, ".env.prod"))
        self.assertTrue(is_path_forbidden(pol, "secrets/key.pem"))
        self.assertFalse(is_path_forbidden(pol, "packages/billing/invoice.py"))
        self.assertIn("Decimal", pol.to_compact_prompt())


if __name__ == "__main__":
    unittest.main()
