"""
Pre-commit 代码质量检查脚本
检查项：语法正确性、必要的中文注释、代码冗余度
"""

import ast
import io
import re
import sys
import subprocess
import tokenize
from pathlib import Path


def get_staged_py_files():
    """获取 git 暂存区中的 Python 文件列表"""
    result = subprocess.run(
        ["git", "diff", "--cached", "--name-only", "--diff-filter=ACM"],
        capture_output=True, text=True, cwd=Path(__file__).parent.parent,
    )
    files = [f.strip() for f in result.stdout.splitlines()]
    return [f for f in files if f.endswith(".py") and Path(f).exists()]


def check_syntax(filepath):
    """检查 Python 语法是否合法"""
    try:
        with open(filepath, encoding="utf-8") as f:
            source = f.read()
        ast.parse(source)
        return True, ""
    except SyntaxError as e:
        return False, f"  语法错误: {e}"


def check_file_docstring(filepath):
    """检查文件是否包含模块级文档注释"""
    try:
        with open(filepath, encoding="utf-8") as f:
            source = f.read()
        tree = ast.parse(source)
        if tree.body and isinstance(tree.body[0], ast.Expr) and isinstance(tree.body[0].value, ast.Constant) and isinstance(tree.body[0].value.value, str):
            return True, ""
        return False, "  缺少文件级文档注释（请在文件顶部添加中文注释）"
    except SyntaxError:
        return True, ""  # 语法问题已在其他检查中报告


def check_function_docstrings(filepath):
    """检查函数和类是否包含中文文档注释"""
    issues = []

    with open(filepath, encoding="utf-8") as f:
        source = f.read()

    try:
        tree = ast.parse(source)
    except SyntaxError:
        return True, []

    for node in ast.walk(tree):
        # 检查超过 3 行的非平凡函数
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            body = node.body
            # 跳过 __init__、__str__ 等特殊方法
            if node.name.startswith("__") and node.name.endswith("__"):
                continue
            # 估算函数行数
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
                        f"  {filepath}:{node.lineno} - 函数 '{node.name}' "
                        f"（{line_count} 行）缺少文档注释"
                    )

        # 检查类文档注释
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
                    f"  {filepath}:{node.lineno} - 类 '{node.name}' 缺少文档注释"
                )

    return len(issues) == 0, issues


def check_redundant_code(filepath):
    """检查常见代码冗余模式"""
    issues = []

    with open(filepath, encoding="utf-8") as f:
        source = f.read()

    try:
        tree = ast.parse(source)
    except SyntaxError:
        return True, []

    for node in ast.walk(tree):
        # 空 except 块
        if isinstance(node, ast.ExceptHandler):
            if not node.body or all(
                isinstance(stmt, ast.Pass) for stmt in node.body
            ):
                issues.append(
                    f"  {filepath}:{node.lineno} - 空的 except 块，"
                    f"请添加异常处理或指定异常类型"
                )

        # 参数过多的函数（可能过度设计）
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            args = node.args.args
            # 排除 self/cls
            actual_args = [a for a in args if a.arg not in ("self", "cls")]
            if len(actual_args) > 6:
                issues.append(
                    f"  {filepath}:{node.lineno} - 函数 '{node.name}' 有 "
                    f"{len(actual_args)} 个参数，建议简化设计"
                )

            # 检测空函数（仅 pass）
            if len(node.body) == 1 and isinstance(node.body[0], ast.Pass):
                issues.append(
                    f"  {filepath}:{node.lineno} - 函数 '{node.name}' "
                    f"为空（仅 pass），请实现或删除"
                )

            # 检查函数体内的重复代码
            check_duplicate_lines(node, filepath, issues)

    return len(issues) == 0, issues


def check_duplicate_lines(func_node, filepath, issues):
    """检查函数内是否存在重复的语句模式"""
    if not hasattr(func_node, "body"):
        return

    lines = []
    for stmt in func_node.body:
        try:
            lines.append(ast.unparse(stmt))
        except ValueError:
            # 跳过无法解析的语句
            continue

    # 检查连续重复的代码块（超过 2 行）
    for i in range(len(lines) - 2):
        chunk = lines[i : i + 3]
        count = 0
        for j in range(i + 3, len(lines) - 2):
            if lines[j : j + 3] == chunk:
                count += 1

        if count >= 2:
            issues.append(
                f"  {filepath}:{func_node.lineno} - 函数 '{func_node.name}' "
                f"存在重复代码块（可能有冗余）"
            )
            break


CHINESE_CHARS = re.compile(r'[一-鿿　-〿＀-￯]')


def has_chinese(text):
    """判断文本是否包含中文字符"""
    return bool(CHINESE_CHARS.search(text))


def check_chinese_comments(filepath):
    """检查代码注释和文档字符串是否使用中文"""
    issues = []

    with open(filepath, encoding="utf-8") as f:
        source = f.read()

    # 使用 tokenize 准确提取行内注释（#）
    try:
        tokens = tokenize.generate_tokens(io.StringIO(source).readline)
        for tok in tokens:
            if tok.type == tokenize.COMMENT:
                comment_text = tok.string.lstrip("#").strip()
                if comment_text and not has_chinese(comment_text):
                    issues.append(
                        f"  {filepath}:{tok.start[0]} - 行内注释需要中文: {tok.string.strip()}"
                    )
    except tokenize.TokenError:
        return len(issues) == 0, issues

    # 通过 AST 检查文档字符串是否包含中文
    try:
        tree = ast.parse(source)
        for node in ast.walk(tree):
            for child in ast.iter_child_nodes(node):
                if isinstance(child, ast.Expr) and isinstance(child.value, ast.Constant) and isinstance(child.value.value, str):
                    doc = child.value.value.strip()
                    if doc and len(doc) > 10 and not has_chinese(doc):
                        issues.append(
                            f"  {filepath}:{child.lineno} - 文档字符串需要中文: {doc[:40]}..."
                        )
    except SyntaxError:
        return len(issues) == 0, issues

    return len(issues) == 0, issues


def run_all_checks():
    """对所有暂存的 Python 文件执行质量检查"""
    files = get_staged_py_files()

    if not files:
        print("没有暂存的 Python 文件需要检查。")
        return True

    all_passed = True

    print("正在执行提交前代码质量检查...\n")

    for filepath in files:
        file_issues = []
        print(f"检查中: {filepath}")

        # 1. 语法检查
        ok, msg = check_syntax(filepath)
        if not ok:
            file_issues.append(msg)

        # 2. 文件文档注释检查
        ok, msg = check_file_docstring(filepath)
        if not ok:
            file_issues.append(msg)

        # 3. 函数和类文档注释检查
        ok, func_issues = check_function_docstrings(filepath)
        if not ok:
            file_issues.extend(func_issues)

        # 4. 冗余代码检查
        ok, dup_issues = check_redundant_code(filepath)
        if not ok:
            file_issues.extend(dup_issues)

        # 5. 中文注释检查
        ok, cn_issues = check_chinese_comments(filepath)
        if not ok:
            file_issues.extend(cn_issues)

        if file_issues:
            all_passed = False
            for issue in file_issues:
                print(f"  失败: {issue}")

    print()
    if all_passed:
        print("所有检查通过！")
        return True
    else:
        print("提交前检查失败，请修复以上问题后重试。")
        return False


if __name__ == "__main__":
    success = run_all_checks()
    sys.exit(0 if success else 1)
