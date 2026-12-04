import ast
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

def const_str_or_fstring_prefix(node):
    """Return (kind, value) where kind is 'lit' for a literal string, 'fstring' for an
    f-string giving the leading literal prefix before the first {}, or None if not a string-ish node."""
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return ('lit', node.value)
    if isinstance(node, ast.JoinedStr):
        # f-string: get leading constant prefix (text before first formatted value)
        prefix = ""
        for part in node.values:
            if isinstance(part, ast.Constant) and isinstance(part.value, str):
                prefix += part.value
            else:
                break
        return ('fstring', prefix)
    return None


class ClassIDAnalyzer(ast.NodeVisitor):
    def __init__(self):
        self.class_stack = []
        self.assigned_literal_ids = {}   # class -> set(str)
        self.assigned_prefixes = {}      # class -> set(str) (from f-strings)
        self.queried_ids = {}            # class -> list of (id_str_or_prefix, kind, lineno, call_desc)
        self.module_level_literal_ids = set()
        self.module_level_prefixes = set()
        self.module_level_queries = []
        self.in_class_depth = []

    def visit_ClassDef(self, node):
        self.class_stack.append(node.name)
        self.assigned_literal_ids.setdefault(node.name, set())
        self.assigned_prefixes.setdefault(node.name, set())
        self.queried_ids.setdefault(node.name, [])
        for stmt in node.body:
            self.visit(stmt)
        self.class_stack.pop()

    def _cur_lit_ids(self):
        if self.class_stack:
            return self.assigned_literal_ids[self.class_stack[-1]]
        return self.module_level_literal_ids

    def _cur_prefixes(self):
        if self.class_stack:
            return self.assigned_prefixes[self.class_stack[-1]]
        return self.module_level_prefixes

    def _cur_queries(self):
        if self.class_stack:
            return self.queried_ids[self.class_stack[-1]]
        return self.module_level_queries

    def visit_Call(self, node):
        # id= kwarg (widget construction)
        for kw in node.keywords:
            if kw.arg == "id":
                res = const_str_or_fstring_prefix(kw.value)
                if res:
                    kind, val = res
                    if kind == 'lit':
                        self._cur_lit_ids().add(val)
                    else:
                        self._cur_prefixes().add(val)
        # query_one / query / get_widget_by_id calls
        func = node.func
        func_name = None
        if isinstance(func, ast.Attribute):
            func_name = func.attr
        elif isinstance(func, ast.Name):
            func_name = func.id
        if func_name in ("query_one", "query", "query_exactly_one", "get_widget_by_id"):
            if node.args:
                res = const_str_or_fstring_prefix(node.args[0])
                if res:
                    kind, val = res
                    if val.startswith("#"):
                        self._cur_queries().append((val[1:], kind, node.lineno, func_name))
        for child in ast.iter_child_nodes(node):
            self.visit(child)


def analyze(path):
    rel = path.relative_to(ROOT)
    src = path.read_text(encoding="utf-8", errors="replace")
    try:
        tree = ast.parse(src)
    except SyntaxError:
        return
    a = ClassIDAnalyzer()
    a.visit(tree)

    def check(lit_ids, prefixes, queries, scope_label):
        for qid, kind, lineno, func_name in queries:
            if kind == 'lit':
                if qid in lit_ids:
                    continue
                if any(qid.startswith(p) for p in prefixes if p):
                    continue
                print(f"{rel}:{lineno}: [{scope_label}] {func_name}(\"#{qid}\") -- id not found among assigned ids in this scope. "
                      f"Known literal ids: {sorted(lit_ids)} | known dynamic prefixes: {sorted(p for p in prefixes if p)}")
            else:
                # queried via f-string prefix; check if any assigned literal or prefix starts similarly
                if not qid:
                    continue
                if any(lit.startswith(qid) for lit in lit_ids):
                    continue
                if any(p.startswith(qid) or qid.startswith(p) for p in prefixes if p):
                    continue
                print(f"{rel}:{lineno}: [{scope_label}] {func_name}(f\"#{qid}...\") -- dynamic id prefix not matched among assigned ids. "
                      f"Known literal ids: {sorted(lit_ids)} | known dynamic prefixes: {sorted(p for p in prefixes if p)}")

    for cls in a.queried_ids:
        check(a.assigned_literal_ids[cls], a.assigned_prefixes[cls], a.queried_ids[cls], f"class {cls}")
    check(a.module_level_literal_ids, a.module_level_prefixes, a.module_level_queries, "module level")


if __name__ == "__main__":
    for p in sorted(ROOT.rglob("*.py")):
        if ".git" in p.parts or "tests" in p.parts:
            continue
        analyze(p)

def debug_file(relpath):
    path = ROOT / relpath
    src = path.read_text(encoding="utf-8", errors="replace")
    tree = ast.parse(src)
    a = ClassIDAnalyzer()
    a.visit(tree)
    print(f"--- DEBUG {relpath} ---")
    for cls in a.queried_ids:
        print(f"class {cls}: lit_ids={sorted(a.assigned_literal_ids[cls])}")
        print(f"            prefixes={sorted(p for p in a.assigned_prefixes[cls] if p)}")
        print(f"            queries={a.queried_ids[cls]}")
