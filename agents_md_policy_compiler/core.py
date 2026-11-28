"""Hierarchical AGENTS.md parser, merger, and path/command policy compiler."""
import fnmatch
import posixpath
import re
from dataclasses import dataclass, field
from typing import Dict, List, Tuple


_CODE_SPAN_RE = re.compile(r"`([^`]+)`")
_CMD_BULLET_RE = re.compile(r"^[-*]\s+([a-zA-Z0-9_\-]+)\s*:\s*`?([^`\n]+)`?$")


@dataclass
class ParsedAgentsDoc:
    source_path: str
    commands: Dict[str, str] = field(default_factory=dict)
    forbidden_globs: List[str] = field(default_factory=list)
    rules: List[str] = field(default_factory=list)


@dataclass
class CompiledAgentsPolicy:
    target_path: str
    matched_files: List[str]
    commands: Dict[str, str]
    forbidden_globs: List[str]
    rules: List[str]

    def to_compact_prompt(self) -> str:
        lines = [f"# Effective AGENTS Policy for `{self.target_path}`"]
        if self.commands:
            lines.append("## Commands")
            for k, v in sorted(self.commands.items()):
                lines.append(f"- {k}: `{v}`")
        if self.forbidden_globs:
            lines.append("## Forbidden Paths")
            for g in self.forbidden_globs:
                lines.append(f"- `{g}`")
        if self.rules:
            lines.append("## Rules")
            for r in self.rules:
                lines.append(f"- {r}")
        return "\n".join(lines)


def parse_agents_md(content: str, source_path: str = "AGENTS.md") -> ParsedAgentsDoc:
    doc = ParsedAgentsDoc(source_path=source_path.replace("\\", "/"))
    section = "rules"
    for raw_line in content.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if line.startswith("#"):
            heading = line.lstrip("#").strip().lower()
            if "command" in heading or "build" in heading or "test" in heading:
                section = "commands"
            elif "forbid" in heading or "deny" in heading or "restrict" in heading:
                section = "forbidden"
            else:
                section = "rules"
            continue

        if section == "commands":
            m = _CMD_BULLET_RE.match(line)
            if m:
                doc.commands[m.group(1).lower()] = m.group(2).strip()
            else:
                codes = _CODE_SPAN_RE.findall(line)
                if codes:
                    doc.commands[f"cmd_{len(doc.commands)+1}"] = codes[0].strip()
        elif section == "forbidden":
            cleaned = line.lstrip("-* ").strip().strip("`")
            if cleaned:
                doc.forbidden_globs.append(cleaned)
        else:
            cleaned = line.lstrip("-* ").strip()
            if cleaned and cleaned not in doc.rules:
                doc.rules.append(cleaned)
    return doc


def _norm_rel(path: str) -> str:
    p = path.replace("\\", "/")
    while p.startswith("./"):
        p = p[2:]
    return p.lstrip("/")


def _dir_depth(agents_path: str) -> Tuple[int, str]:
    norm = _norm_rel(agents_path)
    d = posixpath.dirname(norm)
    if not d:
        return (0, "")
    return (len(d.split("/")), d)


def compile_agents_hierarchy(docs_by_path: Dict[str, str], target_path: str) -> CompiledAgentsPolicy:
    norm_target = _norm_rel(target_path)
    applicable: List[Tuple[int, str, ParsedAgentsDoc]] = []
    for path, content in docs_by_path.items():
        norm_p = _norm_rel(path)
        depth, parent_dir = _dir_depth(norm_p)
        if parent_dir == "" or norm_target == parent_dir or norm_target.startswith(parent_dir + "/"):
            applicable.append((depth, norm_p, parse_agents_md(content, norm_p)))

    applicable.sort(key=lambda item: item[0])
    commands: Dict[str, str] = {}
    forbidden: List[str] = []
    rules: List[str] = []
    matched: List[str] = []

    for _, p, parsed in applicable:
        matched.append(p)
        commands.update(parsed.commands)
        for fg in parsed.forbidden_globs:
            if fg not in forbidden:
                forbidden.append(fg)
        for r in parsed.rules:
            if r not in rules:
                rules.append(r)

    return CompiledAgentsPolicy(
        target_path=norm_target,
        matched_files=matched,
        commands=commands,
        forbidden_globs=forbidden,
        rules=rules,
    )


def is_path_forbidden(policy: CompiledAgentsPolicy, candidate_path: str) -> bool:
    norm = _norm_rel(candidate_path)
    base = posixpath.basename(norm)
    for pat in policy.forbidden_globs:
        if fnmatch.fnmatch(norm, pat) or fnmatch.fnmatch(base, pat):
            return True
    return False
