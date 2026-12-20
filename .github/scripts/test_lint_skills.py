#!/usr/bin/env python3
"""Unit tests for lint-skills.py. Run: python3 -m unittest discover -s .github/scripts -p 'test_*.py'"""

from __future__ import annotations

import importlib.util
import tempfile
import unittest
from pathlib import Path

SPEC = importlib.util.spec_from_file_location("lint_skills", Path(__file__).with_name("lint-skills.py"))
lint_skills = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(lint_skills)

BT = chr(96)


def skill(name: str = "demo", description: str = "Does a thing.", body: str = "# Demo\n", extra_fm: str = "") -> str:
    return f"---\nname: {name}\ndescription: {description}\n{extra_fm}---\n\n{body}"


class LintSkillsTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name).resolve()
        (self.root / "skills").mkdir()

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def write(self, rel: str, text: str) -> Path:
        p = self.root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
        return p

    def messages(self) -> list[str]:
        findings, _ = lint_skills.lint(self.root)
        return [str(f) for f in findings]

    def assertClean(self) -> None:
        self.assertEqual(self.messages(), [])

    def assertError(self, needle: str) -> None:
        msgs = self.messages()
        self.assertTrue(any(needle in m for m in msgs), f"{needle!r} not in {msgs}")

    # valid
    def test_valid_skill(self) -> None:
        self.write("skills/demo/SKILL.md", skill())
        self.assertClean()

    def test_optional_keys_and_comments(self) -> None:
        self.write("skills/demo/SKILL.md", skill(extra_fm="disable-model-invocation: true\n# comment\n"))
        self.assertClean()

    def test_missing_skill_md(self) -> None:
        (self.root / "skills" / "demo").mkdir()
        self.assertError("SKILL.md is missing")

    # frontmatter
    def test_missing_frontmatter(self) -> None:
        self.write("skills/demo/SKILL.md", "# Demo\n")
        self.assertError("must start with '---'")

    def test_frontmatter_not_on_first_line(self) -> None:
        self.write("skills/demo/SKILL.md", "\n" + skill())
        self.assertError("must start with '---'")

    def test_unclosed_frontmatter(self) -> None:
        self.write("skills/demo/SKILL.md", "---\nname: demo\ndescription: x\n")
        self.assertError("closing '---' not found")

    def test_malformed_frontmatter_line(self) -> None:
        self.write("skills/demo/SKILL.md", "---\nname: demo\ndescription: x\nthis is not yaml\n---\n")
        self.assertError("expected 'key: value'")

    def test_duplicate_key(self) -> None:
        self.write("skills/demo/SKILL.md", "---\nname: demo\nname: demo\ndescription: x\n---\n")
        self.assertError("duplicate key 'name'")

    def test_unterminated_quote(self) -> None:
        self.write("skills/demo/SKILL.md", '---\nname: demo\ndescription: "unterminated\n---\n')
        self.assertError("unterminated quoted string")

    def test_bom(self) -> None:
        self.write("skills/demo/SKILL.md", "\ufeff" + skill())
        self.assertError("BOM")

    # required fields
    def test_missing_name(self) -> None:
        self.write("skills/demo/SKILL.md", "---\ndescription: x\n---\n")
        self.assertError("'name' is missing")

    def test_missing_description(self) -> None:
        self.write("skills/demo/SKILL.md", "---\nname: demo\n---\n")
        self.assertError("'description' is missing")

    def test_empty_description(self) -> None:
        self.write("skills/demo/SKILL.md", "---\nname: demo\ndescription:\n---\n")
        self.assertError("'description' must be a non-empty string")

    def test_empty_quoted_description(self) -> None:
        self.write("skills/demo/SKILL.md", '---\nname: demo\ndescription: "  "\n---\n')
        self.assertError("'description' must be a non-empty string")

    def test_name_directory_mismatch(self) -> None:
        self.write("skills/demo/SKILL.md", skill(name="other"))
        self.assertError("but directory is 'demo'")

    def test_quoted_name_matches(self) -> None:
        self.write("skills/demo/SKILL.md", '---\nname: "demo"\ndescription: \'Quoted desc\'\n---\n')
        self.assertClean()

    def test_block_scalar_descriptions(self) -> None:
        for marker in (">", "|", ">-", "|-", ">+"):
            with self.subTest(marker=marker):
                self.write("skills/demo/SKILL.md", f"---\nname: demo\ndescription: {marker}\n  First line\n  second line\n---\n")
                self.assertClean()

    def test_empty_block_scalar_description(self) -> None:
        self.write("skills/demo/SKILL.md", "---\nname: demo\ndescription: >\n---\n")
        self.assertError("'description' must be a non-empty string")

    def test_plain_multiline_description(self) -> None:
        self.write("skills/demo/SKILL.md", "---\nname: demo\ndescription: First part\n  continues here\n---\n")
        self.assertClean()

    def test_sequence_description_is_not_string(self) -> None:
        self.write("skills/demo/SKILL.md", "---\nname: demo\ndescription: [a, b]\n---\n")
        self.assertError("'description' must be a non-empty string")

    # links
    def test_valid_relative_link(self) -> None:
        self.write("skills/demo/reference.md", "ref\n")
        self.write("skills/demo/SKILL.md", skill(body="See [reference](reference.md).\n"))
        self.assertClean()

    def test_broken_relative_link(self) -> None:
        self.write("skills/demo/SKILL.md", skill(body="See [reference](reference.md).\n"))
        self.assertError("broken local link 'reference.md'")

    def test_link_with_anchor_and_query(self) -> None:
        self.write("skills/demo/reference.md", "ref\n")
        self.write("skills/demo/SKILL.md", skill(body="[a](reference.md#section) [b](reference.md?x=1) [c](#local)\n"))
        self.assertClean()

    def test_link_with_title_and_angle_brackets(self) -> None:
        self.write("skills/demo/my ref.md", "ref\n")
        self.write("skills/demo/SKILL.md", skill(body='[a](reference.md "Title") [b](<my ref.md>)\n'))
        self.assertError("broken local link 'reference.md'")
        self.assertFalse(any("my ref.md" in m for m in self.messages()))

    def test_percent_encoded_link(self) -> None:
        self.write("skills/demo/my ref.md", "ref\n")
        self.write("skills/demo/SKILL.md", skill(body="[a](my%20ref.md)\n"))
        self.assertClean()

    def test_directory_link(self) -> None:
        self.write("skills/demo/reference/x.md", "x\n")
        self.write("skills/demo/SKILL.md", skill(body="[dir](reference/)\n"))
        self.assertClean()

    def test_external_links_skipped(self) -> None:
        self.write("skills/demo/SKILL.md", skill(body="[a](https://example.com/x) [b](http://e.com) [c](mailto:a@b.c) [d](//cdn/x)\n"))
        self.assertClean()

    def test_links_in_fenced_code_ignored(self) -> None:
        body = f"{BT * 3}markdown\n[x](missing.md)\n{BT * 3}\n\n~~~markdown\n[y](also-missing.md)\n~~~\n"
        self.write("skills/demo/SKILL.md", skill(body=body))
        self.assertClean()

    def test_links_in_inline_code_ignored(self) -> None:
        body = f"Write {BT}[ticket](<url>){BT} and {BT * 2}[a](nope.md){BT * 2}.\n"
        self.write("skills/demo/SKILL.md", skill(body=body))
        self.assertClean()

    def test_unclosed_fence_hides_rest(self) -> None:
        body = f"{BT * 3}\n[x](missing.md)\n"
        self.write("skills/demo/SKILL.md", skill(body=body))
        self.assertClean()

    def test_links_in_reference_files_checked(self) -> None:
        self.write("skills/demo/reference/a.md", "[up](../missing.md)\n")
        self.write("skills/demo/SKILL.md", skill(body="[r](reference/a.md)\n"))
        self.assertError("skills/demo/reference/a.md:1: broken local link '../missing.md'")

    def test_sibling_skill_link(self) -> None:
        self.write("skills/other/SKILL.md", skill(name="other"))
        self.write("skills/demo/SKILL.md", skill(body="[o](../other/SKILL.md)\n"))
        self.assertClean()

    def test_link_escaping_repo(self) -> None:
        self.write("skills/demo/SKILL.md", skill(body="[o](../../../outside.md)\n"))
        self.assertError("outside the repository")

    def test_absolute_link(self) -> None:
        self.write("skills/demo/SKILL.md", skill(body="[o](/etc/hosts)\n"))
        self.assertError("absolute paths are not allowed")

    def test_image_link(self) -> None:
        self.write("skills/demo/SKILL.md", skill(body="![img](missing.png)\n"))
        self.assertError("broken local link 'missing.png'")

    # line count
    def _skill_with_lines(self, total: int) -> str:
        head = skill(body="")
        used = len(head.splitlines())
        return head + "line\n" * (total - used)

    def test_line_count_at_limit_passes(self) -> None:
        self.assertEqual(lint_skills.MAX_SKILL_LINES, 500)
        self.write("skills/demo/SKILL.md", self._skill_with_lines(500))
        self.assertClean()

    def test_line_count_over_limit_fails(self) -> None:
        self.write("skills/demo/SKILL.md", self._skill_with_lines(501))
        self.assertError("exceeds the limit of 500")

    # frontmatter edge cases from review
    def test_nested_list_description(self) -> None:
        self.write("skills/demo/SKILL.md", "---\nname: demo\ndescription:\n  - item\n---\n")
        self.assertError("must be a scalar, not a sequence")

    def test_plain_colon_space_rejected(self) -> None:
        self.write("skills/demo/SKILL.md", "---\nname: demo\ndescription: Use for: reviews\n---\n")
        self.assertError("must not contain ': '")

    def test_plain_colon_space_quoted_ok(self) -> None:
        self.write("skills/demo/SKILL.md", '---\nname: demo\ndescription: "Use for: reviews"\n---\n')
        self.assertClean()

    def test_flow_mapping_rejected(self) -> None:
        self.write("skills/demo/SKILL.md", "---\nname: demo\ndescription: x\nmetadata: {broken\n---\n")
        self.assertError("must be a scalar")

    def test_non_string_descriptions(self) -> None:
        for value in ("# TODO", "null", "~", "false", "TRUE", "123", "1.5"):
            with self.subTest(value=value):
                self.write("skills/demo/SKILL.md", f"---\nname: demo\ndescription: {value}\n---\n")
                self.assertError("'description' must be a non-empty string")

    def test_quoted_non_string_words_ok(self) -> None:
        for value in ('"false"', "'123'", '"null"'):
            with self.subTest(value=value):
                self.write("skills/demo/SKILL.md", f"---\nname: demo\ndescription: {value}\n---\n")
                self.assertClean()

    def test_dots_do_not_close_frontmatter(self) -> None:
        self.write("skills/demo/SKILL.md", "---\nname: demo\ndescription: x\n...\n")
        self.assertError("closing '---' not found")

    def test_multiline_quoted_description(self) -> None:
        self.write("skills/demo/SKILL.md", '---\nname: demo\ndescription: "multi\n  line"\n---\n')
        self.assertClean()

    def test_invalid_escape(self) -> None:
        self.write("skills/demo/SKILL.md", '---\nname: demo\ndescription: "a\\qb"\n---\n')
        self.assertError("invalid escape")

    def test_invalid_block_scalar_header(self) -> None:
        self.write("skills/demo/SKILL.md", "---\nname: demo\ndescription: |--\n  x\n---\n")
        self.assertError("invalid block scalar header")

    def test_block_scalar_header_comment_empty_body(self) -> None:
        self.write("skills/demo/SKILL.md", "---\nname: demo\ndescription: | # TODO\n---\n")
        self.assertError("'description' must be a non-empty string")

    def test_name_with_surrounding_spaces(self) -> None:
        self.write("skills/demo/SKILL.md", '---\nname: " demo "\ndescription: x\n---\n')
        self.assertError("'name' is ' demo '")

    # link edge cases from review
    def test_blockquote_fence_ignored(self) -> None:
        self.write("skills/demo/SKILL.md", skill(body="> ~~~\n> [e](missing.md)\n> ~~~\n\n[after](SKILL.md)\n"))
        self.assertClean()

    def test_list_indented_fence_ignored(self) -> None:
        body = f"- item\n\n    {BT * 3}\n    [e](missing.md)\n    {BT * 3}\n"
        self.write("skills/demo/SKILL.md", skill(body=body))
        self.assertClean()

    def test_multiline_code_span_ignored(self) -> None:
        body = f"text {BT}[e](missing.md)\ncont{BT} [ok](SKILL.md)\n"
        self.write("skills/demo/SKILL.md", skill(body=body))
        self.assertClean()

    def test_multiline_link(self) -> None:
        self.write("skills/demo/SKILL.md", skill(body="[guide](\n  missing.md)\n"))
        self.assertError("broken local link 'missing.md'")

    def test_reference_style_links(self) -> None:
        # The definition points to an existing file, so only reference resolution can report the broken usage.
        self.write("skills/demo/missing-target-placeholder.md", "x\n")
        self.write("skills/demo/SKILL.md", skill(body="[guide][ref] and [other][] and [short]\n\n[ref]: gone.md\n[other]: SKILL.md\n[short]: SKILL.md\n"))
        msgs = self.messages()
        self.assertIn("skills/demo/SKILL.md:6: broken local link 'gone.md'", msgs)
        self.assertTrue(all("gone.md" in m for m in msgs), msgs)

    def test_reference_usage_line_reported(self) -> None:
        self.write("skills/demo/SKILL.md", skill(body="intro\n[guide][ref]\n\n[ref]: SKILL.md\n"))
        self.assertEqual(self.messages(), [])
        self.write("skills/demo/SKILL.md", skill(body="intro\n[guide][gone]\n"))
        self.assertClean()

    def test_fence_then_broken_link_outside(self) -> None:
        for opener in (BT * 3, "~~~", "> ~~~", "- ~~~"):
            with self.subTest(opener=opener):
                closer = opener.lstrip("- >")
                prefix = "> " if opener.startswith(">") else "  " if opener.startswith("-") else ""
                body = f"{opener}\n{prefix}[in](inside.md)\n{prefix}{closer}\n\n[out](outside.md)\n"
                self.write("skills/demo/SKILL.md", skill(body=body))
                msgs = self.messages()
                self.assertTrue(any("outside.md" in m for m in msgs), (opener, msgs))
                self.assertFalse(any("inside.md" in m for m in msgs), (opener, msgs))

    def test_unicode_escape_out_of_range(self) -> None:
        self.write("skills/demo/SKILL.md", '---\nname: demo\ndescription: "\\U00110000"\n---\n')
        self.assertError("invalid escape")

    def test_value_on_next_line(self) -> None:
        self.write("skills/demo/SKILL.md", '---\nname:\n  "demo"\ndescription:\n  next line\n---\n')
        self.assertClean()
        self.write("skills/demo/SKILL.md", "---\nname: demo\ndescription:\n  [a, b]\n---\n")
        self.assertError("must be a scalar")

    def test_block_scalar_name_keeps_newline(self) -> None:
        self.write("skills/demo/SKILL.md", "---\nname: |\n  demo\ndescription: x\n---\n")
        self.assertError("required field: 'name'")
        self.write("skills/demo/SKILL.md", "---\nname: |-\n  demo\ndescription: x\n---\n")
        self.assertClean()

    def test_comment_continuation_line(self) -> None:
        self.write("skills/demo/SKILL.md", "---\nname: demo\ndescription: ok\n  # TODO: improve\n---\n")
        self.assertClean()

    def test_footnote_definition_ignored(self) -> None:
        self.write("skills/demo/SKILL.md", skill(body="text[^1]\n\n[^1]: Some details.\n"))
        self.assertClean()

    def test_link_inside_brackets(self) -> None:
        self.write("skills/demo/SKILL.md", skill(body="[see [manual](missing.md)]\n"))
        self.assertError("broken local link 'missing.md'")

    def test_link_like_text_in_title_ignored(self) -> None:
        self.write("skills/demo/SKILL.md", skill(body='[guide](SKILL.md "[example](missing.md)")\n'))
        self.assertClean()

    def test_multiline_reference_definition(self) -> None:
        self.write("skills/demo/SKILL.md", skill(body="[guide][ref]\n\n[ref]:\n  missing.md\n"))
        self.assertError("broken local link 'missing.md'")

    def test_escaped_backticks_do_not_hide_link(self) -> None:
        self.write("skills/demo/SKILL.md", skill(body="\\" + BT + " [x](missing.md) \\" + BT + "\n"))
        self.assertError("broken local link 'missing.md'")

    def test_long_link_target(self) -> None:
        self.write("skills/demo/SKILL.md", skill(body="[x](" + "a" * 300 + ".md)\n"))
        self.assertError("broken local link")

    def test_broken_reference_definition(self) -> None:
        self.write("skills/demo/SKILL.md", skill(body="no usage\n\n[unused]: missing.md\n"))
        self.assertError("broken local link 'missing.md'")

    def test_image_inside_link(self) -> None:
        self.write("skills/demo/SKILL.md", skill(body="[![image](missing.png)](https://example.com)\n"))
        self.assertError("broken local link 'missing.png'")

    def test_balanced_parentheses_in_destination(self) -> None:
        self.write("skills/demo/a(b).md", "x\n")
        self.write("skills/demo/SKILL.md", skill(body="[x](a(b).md)\n"))
        self.assertClean()

    def test_nul_in_link(self) -> None:
        self.write("skills/demo/SKILL.md", skill(body="[x](%00.md) [y](missing.md)\n"))
        self.assertError("contains a NUL byte")
        self.assertError("broken local link 'missing.md'")


    # exit codes
    def test_main_exit_codes(self) -> None:
        self.write("skills/demo/SKILL.md", skill())
        self.assertEqual(lint_skills.main(["lint-skills.py", str(self.root)]), 0)
        self.write("skills/demo/SKILL.md", skill(name="wrong"))
        self.assertEqual(lint_skills.main(["lint-skills.py", str(self.root)]), 1)


if __name__ == "__main__":
    unittest.main()
