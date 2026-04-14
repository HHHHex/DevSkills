#!/usr/bin/env python3

from __future__ import annotations

import argparse
import re
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class TaskItem:
    line: str
    details: list[str] = field(default_factory=list)


@dataclass
class TaskGroup:
    title: str
    overview: list[str] = field(default_factory=list)
    task_items: list[TaskItem] = field(default_factory=list)
    requirement_sources: list[str] = field(default_factory=list)
    original_info: list[str] = field(default_factory=list)
    references: list[str] = field(default_factory=list)
    pending: list[str] = field(default_factory=list)
    self_tests: list[str] = field(default_factory=list)


def split_sections(lines: list[str]) -> dict[str, list[str]]:
    sections: dict[str, list[str]] = {}
    current = "__preamble__"
    buf: list[str] = []
    for line in lines:
        if line.startswith("## "):
            sections[current] = buf
            current = line[3:].strip()
            buf = [line]
        else:
            buf.append(line)
    sections[current] = buf
    return sections


def parse_bullets(block: list[str]) -> list[str]:
    out: list[str] = []
    for line in block:
        stripped = line.strip()
        if stripped.startswith("- ") or re.match(r"^\d+\.\s", stripped):
            out.append(stripped)
    return out


def parse_task_groups(lines: list[str]) -> list[TaskGroup]:
    groups: list[TaskGroup] = []
    i = 0
    while i < len(lines):
        line = lines[i]
        if line.startswith("### "):
            title = line[4:].strip()
            group = TaskGroup(title=title)
            i += 1
            current_subheading = None
            while i < len(lines):
                line = lines[i]
                if line.startswith("### "):
                    break
                if line.strip() == "---":
                    i += 1
                    continue
                if line.startswith("#### "):
                    current_subheading = line[5:].strip().rstrip("：:")
                    i += 1
                    continue
                stripped = line.strip()
                if stripped.startswith("- [") or stripped.startswith("- 功能代码任务：") or stripped.startswith("- UI任务："):
                    task = TaskItem(line=line)
                    i += 1
                    while i < len(lines):
                        next_line = lines[i]
                        next_stripped = next_line.strip()
                        if not next_stripped:
                            task.details.append(next_line)
                            i += 1
                            continue
                        if next_line.startswith("### ") or next_line.startswith("#### "):
                            break
                        if next_stripped == "---":
                            break
                        if next_stripped.startswith("- [") or next_stripped.startswith("- 功能代码任务：") or next_stripped.startswith("- UI任务："):
                            break
                        task.details.append(next_line)
                        i += 1
                    group.task_items.append(task)
                    continue
                if current_subheading == "任务概述":
                    if stripped:
                        group.overview.append(line)
                elif current_subheading == "需求来源":
                    if stripped:
                        group.requirement_sources.append(line)
                elif current_subheading == "原文信息":
                    if stripped:
                        group.original_info.append(line)
                elif current_subheading == "相关文档及设计":
                    if stripped:
                        group.references.append(line)
                elif current_subheading == "待确认":
                    if stripped:
                        group.pending.append(line)
                i += 1
            groups.append(group)
            continue
        i += 1
    return groups


def parse_self_test_groups(lines: list[str]) -> dict[str, list[str]]:
    groups: dict[str, list[str]] = {}
    current = None
    for line in lines:
        if line.startswith("### "):
            current = line[4:].strip()
            groups[current] = [line]
            continue
        if current is not None:
            groups[current].append(line)
    return groups


def replace_title(src_title: str, suffix: str) -> str:
    base = re.sub(r"(开发指导手册|需求澄清|技术方案|自测清单)$", "", src_title).rstrip()
    return f"{base} {suffix}".strip()


def render_requirements(title: str, intro: list[str], scope: list[str], groups: list[TaskGroup]) -> str:
    out: list[str] = [f"# {replace_title(title, '需求澄清')}", ""]
    out.extend(intro)
    out.append("")
    out.extend(scope)
    out.append("")
    out.append("## 3. 开发任务")
    out.append("")
    for idx, group in enumerate(groups):
        out.append(f"### {group.title}")
        out.append("")
        if group.overview:
            out.extend(group.overview)
        else:
            out.append("- 待补充")
        out.append("")
        out.append("#### 需求来源：")
        out.append("")
        out.extend(group.requirement_sources or ["- 无"])
        out.append("")
        if idx != len(groups) - 1:
            out.append("---")
            out.append("")
    return "\n".join(out).rstrip() + "\n"


def render_dev_guide(title: str, intro: list[str], scope: list[str], groups: list[TaskGroup], self_tests: dict[str, list[str]]) -> str:
    out: list[str] = [f"# {replace_title(title, '开发指导手册')}", ""]
    out.extend(intro)
    out.append("")
    out.extend(scope)
    out.append("")
    out.append("## 3. 开发任务")
    out.append("")
    for idx, group in enumerate(groups):
        out.append(f"### {group.title}")
        out.append("")
        out.append("#### 任务概述：")
        out.append("")
        out.extend(group.overview or ["- 待补充"])
        out.append("")
        for task in group.task_items:
            out.append(task.line)
            out.extend(task.details)
        out.append("")
        out.append("#### 需求来源：")
        out.append("")
        out.extend(group.requirement_sources or ["- 无"])
        out.append("")
        out.append("#### 原文信息：")
        out.append("")
        out.extend(group.original_info or ["1. 无"])
        out.append("")
        out.append("#### 相关文档及设计：")
        out.append("")
        out.extend(group.references or ["- 无"])
        out.append("")
        out.append("#### 待确认：")
        out.append("")
        out.extend(group.pending or ["1. 无"])
        out.append("")
        if idx != len(groups) - 1:
            out.append("---")
            out.append("")
    out.append("## 4. 自测清单")
    out.append("")
    for idx, group in enumerate(groups):
        section = self_tests.get(group.title)
        out.extend(section or [group.title, "", "- [ ] 待补充"])
        out.append("")
        if idx != len(groups) - 1:
            out.append("---")
            out.append("")
    return "\n".join(out).rstrip() + "\n"


def render_technical_solution(title: str, intro: list[str], scope: list[str], groups: list[TaskGroup], self_tests: dict[str, list[str]]) -> str:
    out: list[str] = [f"# {replace_title(title, '技术方案')}", ""]
    out.append("## 1. 简介")
    out.append("")
    out.extend([line for line in intro[1:]] if intro and intro[0].startswith("## ") else intro)
    out.append("")
    out.extend(scope)
    out.append("")
    out.append("## 3. 技术方案")
    out.append("")
    for idx, group in enumerate(groups):
        out.append(f"### {group.title}")
        out.append("")
        for task in group.task_items:
            clean = re.sub(r"^- \[[ xX]\]\s*", "- ", task.line)
            out.append(clean)
            out.extend(task.details)
        out.append("")
        if idx != len(groups) - 1:
            out.append("---")
            out.append("")
    return "\n".join(out).rstrip() + "\n"


def render_self_test(title: str, groups: list[TaskGroup], self_tests: dict[str, list[str]]) -> str:
    out = [f"# {replace_title(title, '自测清单')}", "", "## 1. 简介", "", f"- 本文用于 {replace_title(title, '')} 的开发自测、联调和验收确认。".rstrip(), "", "## 2. 自测清单", ""]
    for idx, group in enumerate(groups):
        section = self_tests.get(group.title)
        out.extend(section or [group.title, "", "- [ ] 待补充"])
        out.append("")
        if idx != len(groups) - 1:
            out.append("---")
            out.append("")
    return "\n".join(out).rstrip() + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description="从开发指导手册母版裁剪四份文档")
    parser.add_argument("master", type=Path, help="开发指导手册路径")
    parser.add_argument("--output-dir", type=Path, required=True, help="输出目录")
    args = parser.parse_args()

    content = args.master.read_text(encoding="utf-8").splitlines()
    if not content or not content[0].startswith("# "):
        raise SystemExit("母版文档缺少一级标题")

    title = content[0][2:].strip()
    sections = split_sections(content[1:])
    intro = sections.get("1. 简介", ["## 1. 简介"])
    scope = sections.get("2. 范围", ["## 2. 范围"])
    dev_tasks = sections.get("3. 开发任务", ["## 3. 开发任务"])
    self_test = sections.get("4. 自测清单", ["## 4. 自测清单"])

    groups = parse_task_groups(dev_tasks[1:] if dev_tasks and dev_tasks[0].startswith("## ") else dev_tasks)
    self_test_groups = parse_self_test_groups(self_test[1:] if self_test and self_test[0].startswith("## ") else self_test)

    args.output_dir.mkdir(parents=True, exist_ok=True)
    files = {
        "requirements-clarification.md": render_requirements(title, intro, scope, groups),
        "development-guide.md": render_dev_guide(title, intro, scope, groups, self_test_groups),
        "technical-solution.md": render_technical_solution(title, intro, scope, groups, self_test_groups),
        "self-test-checklist.md": render_self_test(title, groups, self_test_groups),
    }
    for name, text in files.items():
        (args.output_dir / name).write_text(text, encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
