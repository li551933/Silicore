from __future__ import annotations

import re
import time
from pathlib import Path
from typing import Dict, Iterable, List, Set, Tuple

from .models import GateResult, GateStatus, Issue, Severity
from .workspace import ProjectWorkspace


RTL_SUFFIXES = (".v", ".sv", ".vh", ".svh")


class RTLQualityAnalyzer:
    """Deterministic RTL checks that run without external EDA tools."""

    ASSIGN_RE = re.compile(r"\bassign\s+([A-Za-z_][A-Za-z0-9_]*)\s*=\s*([^;]+);")
    DECL_RE = re.compile(
        r"\b(?:input|output|inout|wire|reg|logic)\b(?:\s+(?:wire|reg|logic|signed|unsigned))*\s*(\[[^\]]+\])?\s*([^;]+);"
    )
    PORT_DECL_RE = re.compile(
        r"\b(?:input|output|inout)\b(?:\s+(?:wire|reg|logic|signed|unsigned))*\s*(\[[^\]]+\])?\s*([A-Za-z_][A-Za-z0-9_]*)"
    )
    ALWAYS_RE = re.compile(r"\balways(?:_comb)?\b")
    IDENT_RE = re.compile(r"\b[A-Za-z_][A-Za-z0-9_]*\b")
    KEYWORDS = {
        "assign",
        "always",
        "always_comb",
        "begin",
        "end",
        "if",
        "else",
        "case",
        "endcase",
        "module",
        "endmodule",
        "input",
        "output",
        "wire",
        "reg",
        "logic",
        "posedge",
        "negedge",
        "or",
    }

    def analyze_workspace(self, workspace: ProjectWorkspace) -> GateResult:
        started = time.perf_counter()
        files = workspace.list_files("rtl", RTL_SUFFIXES)
        issues: List[Issue] = []
        metrics = {"files": len(files), "modules": 0, "assignments": 0}

        if not files:
            issues.append(
                Issue(
                    code="RTL001",
                    severity=Severity.ERROR,
                    message="No RTL source files were found.",
                    root_cause="The rtl/ directory is empty.",
                    suggestion="Add synthesizable .v or .sv files under rtl/.",
                    patch="mkdir -p rtl && add <module>.sv",
                )
            )

        for path in files:
            text = path.read_text(encoding="utf-8", errors="replace")
            file_issues, file_metrics = self.analyze_file(path, text)
            issues.extend(file_issues)
            metrics["modules"] += file_metrics["modules"]
            metrics["assignments"] += file_metrics["assignments"]

        blocking = any(issue.severity in {Severity.ERROR, Severity.CRITICAL} for issue in issues)
        status = GateStatus.FAILED if blocking else (GateStatus.WARNING if issues else GateStatus.PASSED)
        summary = "RTL quality gate found %d issue(s) across %d file(s)." % (len(issues), len(files))
        return GateResult(
            gate_id="rtl_lint",
            name="Gate 2: RTL Lint",
            status=status,
            duration_s=time.perf_counter() - started,
            summary=summary,
            issues=issues,
            metrics=metrics,
        )

    def analyze_file(self, path: Path, text: str) -> Tuple[List[Issue], Dict[str, int]]:
        issues: List[Issue] = []
        lines = text.splitlines()
        declarations = self._declarations(text)
        assignments = list(self.ASSIGN_RE.finditer(text))
        metrics = {
            "modules": len(re.findall(r"\bmodule\b", text)),
            "assignments": len(assignments),
        }

        self._check_module_balance(path, text, issues)
        self._check_missing_semicolons(path, lines, issues)
        self._check_widths(path, assignments, declarations, text, issues)
        self._check_combinational_loops(path, assignments, declarations.keys(), text, issues)
        self._check_latch_risk(path, lines, issues)
        self._check_clock_reset(path, lines, issues)
        return issues, metrics

    def _declarations(self, text: str) -> Dict[str, int]:
        declarations: Dict[str, int] = {}
        for match in self.DECL_RE.finditer(text):
            width = self._width(match.group(1))
            names = match.group(2)
            for raw in names.split(","):
                name = raw.strip().split("=")[0].strip()
                name = re.sub(r"\[[^\]]+\]", "", name).strip()
                if name:
                    declarations[name] = width
        for match in self.PORT_DECL_RE.finditer(text):
            declarations[match.group(2)] = self._width(match.group(1))
        return declarations

    def _width(self, vector: str) -> int:
        if not vector:
            return 1
        match = re.match(r"\[(\d+)\s*:\s*(\d+)\]", vector.strip())
        if not match:
            return 1
        left = int(match.group(1))
        right = int(match.group(2))
        return abs(left - right) + 1

    def _line_for_offset(self, text: str, offset: int) -> int:
        return text.count("\n", 0, offset) + 1

    def _check_module_balance(self, path: Path, text: str, issues: List[Issue]) -> None:
        modules = len(re.findall(r"\bmodule\b", text))
        endmodules = len(re.findall(r"\bendmodule\b", text))
        if modules != endmodules:
            issues.append(
                Issue(
                    code="RTL010",
                    severity=Severity.ERROR,
                    message="Module/endmodule count mismatch: %d module, %d endmodule." % (modules, endmodules),
                    file=str(path),
                    root_cause="A module declaration is not closed or an endmodule is extra.",
                    suggestion="Balance every module declaration with exactly one endmodule.",
                    patch="// Add the missing endmodule or remove the extra endmodule.",
                )
            )

    def _check_missing_semicolons(self, path: Path, lines: List[str], issues: List[Issue]) -> None:
        starters = ("input ", "output ", "wire ", "reg ", "logic ", "assign ")
        in_module_header = False
        for index, raw in enumerate(lines, start=1):
            line = raw.strip()
            if not line or line.startswith("//"):
                continue
            if line.startswith("module "):
                in_module_header = not line.endswith(";")
                continue
            if in_module_header:
                if line.endswith(");"):
                    in_module_header = False
                continue
            if line.startswith(starters) and not line.endswith(";") and not line.endswith(","):
                issues.append(
                    Issue(
                        code="RTL020",
                        severity=Severity.ERROR,
                        message="Potential missing semicolon.",
                        file=str(path),
                        line=index,
                        root_cause="Declaration or continuous assignment is not terminated.",
                        suggestion="Terminate the statement with ';'.",
                        patch=line + ";",
                    )
                )

    def _check_widths(
        self,
        path: Path,
        assignments: Iterable[re.Match],
        declarations: Dict[str, int],
        text: str,
        issues: List[Issue],
    ) -> None:
        for match in assignments:
            lhs = match.group(1)
            rhs = match.group(2)
            lhs_width = declarations.get(lhs)
            if lhs_width is None:
                continue
            identifiers = [name for name in self.IDENT_RE.findall(rhs) if name in declarations]
            for name in identifiers:
                rhs_width = declarations[name]
                if rhs_width != lhs_width:
                    line = self._line_for_offset(text, match.start())
                    issues.append(
                        Issue(
                            code="RTL030",
                            severity=Severity.ERROR,
                            message="Bit-width mismatch: %s is %d bit(s), %s is %d bit(s)." % (
                                lhs,
                                lhs_width,
                                name,
                                rhs_width,
                            ),
                            file=str(path),
                            line=line,
                            root_cause="The assignment connects signals with different declared widths.",
                            suggestion="Resize explicitly with slicing, concatenation, or width extension.",
                            patch="assign %s = %s[%d:0];" % (lhs, name, lhs_width - 1) if lhs_width > 1 else "assign %s = %s[0];" % (lhs, name),
                        )
                    )

    def _check_combinational_loops(
        self,
        path: Path,
        assignments: Iterable[re.Match],
        declared_names: Iterable[str],
        text: str,
        issues: List[Issue],
    ) -> None:
        declared = set(declared_names)
        graph: Dict[str, Set[str]] = {}
        line_by_lhs: Dict[str, int] = {}
        for match in assignments:
            lhs = match.group(1)
            rhs = match.group(2)
            deps = {
                name
                for name in self.IDENT_RE.findall(rhs)
                if name in declared and name not in self.KEYWORDS
            }
            graph[lhs] = deps
            line_by_lhs[lhs] = self._line_for_offset(text, match.start())
            if lhs in deps:
                issues.append(
                    Issue(
                        code="RTL040",
                        severity=Severity.CRITICAL,
                        message="Direct combinational loop on %s." % lhs,
                        file=str(path),
                        line=line_by_lhs[lhs],
                        root_cause="The continuous assignment feeds a signal from itself.",
                        suggestion="Break the feedback with registered state or corrected source signal.",
                        patch="// Replace the self-reference in assign %s = ...;" % lhs,
                    )
                )

        for node in sorted(graph):
            seen: Set[str] = set()
            stack: Set[str] = set()
            if self._has_cycle(node, graph, seen, stack):
                issues.append(
                    Issue(
                        code="RTL041",
                        severity=Severity.CRITICAL,
                        message="Combinational dependency cycle includes %s." % node,
                        file=str(path),
                        line=line_by_lhs.get(node),
                        root_cause="Continuous assignments form a dependency cycle.",
                        suggestion="Register one edge of the cycle or correct the signal dependency.",
                        patch="// Insert a clocked register stage or remove the cyclic assignment path.",
                    )
                )
                break

    def _has_cycle(self, node: str, graph: Dict[str, Set[str]], seen: Set[str], stack: Set[str]) -> bool:
        if node in stack:
            return True
        if node in seen:
            return False
        seen.add(node)
        stack.add(node)
        for nxt in graph.get(node, set()):
            if nxt in graph and self._has_cycle(nxt, graph, seen, stack):
                return True
        stack.remove(node)
        return False

    def _check_latch_risk(self, path: Path, lines: List[str], issues: List[Issue]) -> None:
        in_comb = False
        block_start = 0
        block_lines: List[str] = []
        depth = 0

        for index, raw in enumerate(lines, start=1):
            line = raw.strip()
            if not in_comb and ("always @*" in line or "always_comb" in line):
                in_comb = True
                block_start = index
                block_lines = [line]
                depth = line.count("begin") - line.count("end")
                continue
            if in_comb:
                block_lines.append(line)
                depth += line.count("begin") - line.count("end")
                if depth <= 0 and index > block_start:
                    block = "\n".join(block_lines)
                    if re.search(r"\bif\s*\(", block) and "else" not in block:
                        issues.append(
                            Issue(
                                code="RTL050",
                                severity=Severity.WARNING,
                                message="Combinational always block has if without else.",
                                file=str(path),
                                line=block_start,
                                root_cause="A branch can leave assigned outputs unchanged, inferring a latch.",
                                suggestion="Assign defaults before the if or add a complete else branch.",
                                patch="// Add a default assignment at the top of the always_comb block.",
                            )
                        )
                    in_comb = False

    def _check_clock_reset(self, path: Path, lines: List[str], issues: List[Issue]) -> None:
        for index, raw in enumerate(lines, start=1):
            line = raw.strip()
            if "always" in line and ("posedge" in line or "negedge" in line):
                window = "\n".join(lines[index - 1 : min(index + 12, len(lines))])
                if "rst" not in window.lower() and "reset" not in window.lower():
                    issues.append(
                        Issue(
                            code="RTL060",
                            severity=Severity.WARNING,
                            message="Sequential block does not show an explicit reset in the local block window.",
                            file=str(path),
                            line=index,
                            root_cause="State may power up unknown or rely on tool-specific initialization.",
                            suggestion="Add an explicit reset path when the register is architecturally stateful.",
                            patch="// Add reset handling inside the clocked always block.",
                        )
                    )
