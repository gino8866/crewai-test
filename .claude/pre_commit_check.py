"""
Pre-commit quality check for CrewAI project.
Checks: syntax validity, necessary docstrings, code redundancy.
"""

import ast
import sys
import subprocess
from pathlib import Path


def get_staged_py_files():
    """Get staged Python files from git."""
    result = subprocess.run(
        ["git", "diff", "--cached", "--name-only", "--diff-filter=ACM"],
        capture_output=True, text=True, cwd=Path(__file__).parent.parent,
    )
    files = [f.strip() for f in result.stdout.splitlines()]
    return [f for f in files if f.endswith(".py") and Path(f).exists()]


def check_syntax(filepath):
    """Check Python syntax validity."""
    try:
        with open(filepath, encoding="utf-8") as f:
            source = f.read()
        ast.parse(source)
        return True, ""
    except SyntaxError as e:
        return False, f"  Syntax error: {e}"


def check_file_docstring(filepath):
    """Check if file has a module-level docstring."""
    try:
        with open(filepath, encoding="utf-8") as f:
            source = f.read()
        tree = ast.parse(source)
        if tree.body and isinstance(tree.body[0], ast.Expr) and isinstance(tree.body[0].value, ast.Constant) and isinstance(tree.body[0].value.value, str):
            return True, ""
        return False, "  Missing module-level docstring (add at top of file)"
    except SyntaxError:
        return True, ""  # already reported by syntax check


def check_function_docstrings(filepath):
    """Check that functions and classes have docstrings."""
    issues = []

    with open(filepath, encoding="utf-8") as f:
        source = f.read()

    try:
        tree = ast.parse(source)
    except SyntaxError:
        return True, []

    for node in ast.walk(tree):
        # Check functions with body > 3 lines (non-trivial)
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            body = node.body
            # Skip __init__, __str__, simple property getters
            if node.name.startswith("__") and node.name.endswith("__"):
                continue
            # Estimate line count
            if hasattr(node, "end_lineno") and hasattr(node, "lineno"):
                line_count = node.end_lineno - node.lineno
            else:
                line_count = len(body)

            if line_count >= 5:
                has_doc = (
                    body
                    and isinstance(body[0], ast.Expr)
                    and isinstance(body[0].value, ast.Constant)
                    and isinstance(body[0].value.value, str)
                )
                if not has_doc:
                    issues.append(
                        f"  {filepath}:{node.lineno} - Function '{node.name}' "
                        f"({line_count} lines) needs a docstring"
                    )

        # Check classes
        if isinstance(node, ast.ClassDef):
            body = node.body
            has_doc = (
                body
                and isinstance(body[0], ast.Expr)
                and isinstance(body[0].value, ast.Constant)
                and isinstance(body[0].value.value, str)
            )
            if not has_doc:
                issues.append(
                    f"  {filepath}:{node.lineno} - Class '{node.name}' needs a docstring"
                )

    return len(issues) == 0, issues


def check_redundant_code(filepath):
    """Check for common code redundancy patterns."""
    issues = []

    with open(filepath, encoding="utf-8") as f:
        source = f.read()

    try:
        tree = ast.parse(source)
    except SyntaxError:
        return True, []

    for node in ast.walk(tree):
        # Empty except blocks
        if isinstance(node, ast.ExceptHandler):
            if not node.body or all(
                isinstance(stmt, ast.Pass) for stmt in node.body
            ):
                issues.append(
                    f"  {filepath}:{node.lineno} - Empty except block, "
                    f"specify exception type or add handling"
                )

        # Functions with too many parameters (potential over-engineering)
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            args = node.args.args
            # Exclude self/cls
            actual_args = [a for a in args if a.arg not in ("self", "cls")]
            if len(actual_args) > 6:
                issues.append(
                    f"  {filepath}:{node.lineno} - Function '{node.name}' has "
                    f"{len(actual_args)} parameters, consider simplifying"
                )

            # Detect placeholder pass-only functions
            if len(node.body) == 1 and isinstance(node.body[0], ast.Pass):
                issues.append(
                    f"  {filepath}:{node.lineno} - Function '{node.name}' "
                    f"is empty (pass only), implement or remove"
                )

            # Check for duplicate code in function body
            check_duplicate_lines(node, filepath, issues)

    return len(issues) == 0, issues


def check_duplicate_lines(func_node, filepath, issues):
    """Basic check for repeated statement patterns within a function."""
    if not hasattr(func_node, "body"):
        return

    lines = []
    for stmt in func_node.body:
        try:
            lines.append(ast.unparse(stmt))
        except ValueError:
            # Skip statements that cannot be unparsed
            continue

    # Check for identical consecutive code blocks (> 2 lines)
    for i in range(len(lines) - 2):
        chunk = lines[i : i + 3]
        count = 0
        for j in range(i + 3, len(lines) - 2):
            if lines[j : j + 3] == chunk:
                count += 1

        if count >= 2:
            issues.append(
                f"  {filepath}:{func_node.lineno} - Function '{func_node.name}' "
                f"has repeated code blocks (possible redundancy)"
            )
            break


def run_all_checks():
    """Run all quality checks on staged Python files."""
    files = get_staged_py_files()

    if not files:
        print("No staged Python files to check.")
        return True

    all_passed = True

    print("Running pre-commit quality checks...\n")

    for filepath in files:
        file_issues = []
        print(f"Checking: {filepath}")

        # 1. Syntax check
        ok, msg = check_syntax(filepath)
        if not ok:
            file_issues.append(msg)

        # 2. File docstring check
        ok, msg = check_file_docstring(filepath)
        if not ok:
            file_issues.append(msg)

        # 3. Function/class docstring check
        ok, func_issues = check_function_docstrings(filepath)
        if not ok:
            file_issues.extend(func_issues)

        # 4. Redundant code check
        ok, dup_issues = check_redundant_code(filepath)
        if not ok:
            file_issues.extend(dup_issues)

        if file_issues:
            all_passed = False
            for issue in file_issues:
                print(f"  FAIL: {issue}")

    print()
    if all_passed:
        print("All checks passed!")
        return True
    else:
        print("Pre-commit checks FAILED. Fix issues above before committing.")
        return False


if __name__ == "__main__":
    success = run_all_checks()
    sys.exit(0 if success else 1)
