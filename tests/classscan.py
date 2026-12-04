"""Whole-project scans for bug CLASSES (not single bugs)."""
import ast, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parent.parent

def is_work_deco(d):
    # @work, @work(...), @textual.work(...)
    f = d.func if isinstance(d, ast.Call) else d
    name = f.id if isinstance(f, ast.Name) else (f.attr if isinstance(f, ast.Attribute) else None)
    return name == "work"

def thread_flag(d):
    if isinstance(d, ast.Call):
        for kw in d.keywords:
            if kw.arg == "thread" and isinstance(kw.value, ast.Constant): return bool(kw.value.value)
    return False

files = [p for p in sorted(ROOT.rglob("*.py")) if ".git" not in p.parts and "tests" not in p.parts and not p.name.startswith(("create_", "fix_"))]
bad_append, empty_split, worker_in_worker, direct_ui = [], [], [], []
for p in files:
    tree = ast.parse(p.read_text(encoding="utf-8"))
    rel = str(p.relative_to(ROOT))
    for fn_node in [x for x in ast.walk(tree) if isinstance(x, (ast.FunctionDef, ast.AsyncFunctionDef))]:
        list_names = set()
        for n in ast.walk(fn_node):
            if isinstance(n, ast.Assign) and isinstance(n.value, (ast.List, ast.ListComp)):
                for t in n.targets:
                    if isinstance(t, ast.Name): list_names.add(t.id)
            if isinstance(n, ast.Assign) and isinstance(n.value, ast.Call) and isinstance(n.value.func, ast.Name) and n.value.func.id == "list":
                for t in n.targets:
                    if isinstance(t, ast.Name): list_names.add(t.id)
        for n in ast.walk(fn_node):
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == "append" \
               and isinstance(n.func.value, ast.Name) and n.func.value.id in list_names and (len(n.args) != 1 or n.keywords):
                bad_append.append((rel, n.lineno, len(n.args)))
    for n in ast.walk(tree):
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute):
            if n.func.attr in ("split", "rsplit", "partition") and n.args and isinstance(n.args[0], ast.Constant) and n.args[0].value == "":
                empty_split.append((rel, n.lineno))
    for cls in [c for c in ast.walk(tree) if isinstance(c, ast.ClassDef)]:
        workers = {}
        for f in cls.body:
            if isinstance(f, (ast.FunctionDef, ast.AsyncFunctionDef)):
                for d in f.decorator_list:
                    if is_work_deco(d):
                        workers[f.name] = (f, thread_flag(d))
        for name, (f, is_thread) in workers.items():
            if not is_thread:
                continue
            # find calls inside this thread worker that are NOT arguments of call_from_thread
            inside_cft = set()
            nested = {x.name: x for x in ast.walk(f) if isinstance(x, (ast.FunctionDef, ast.AsyncFunctionDef)) and x is not f}
            for n in ast.walk(f):
                if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == "call_from_thread":
                    for sub in ast.walk(n):
                        inside_cft.add(id(sub))
                    for arg in n.args:
                        if isinstance(arg, ast.Name) and arg.id in nested:      # def apply(): ...; call_from_thread(apply)
                            for sub in ast.walk(nested[arg.id]):
                                inside_cft.add(id(sub))
            for n in ast.walk(f):
                if isinstance(n, ast.Call) and id(n) not in inside_cft:
                    fn = n.func
                    if isinstance(fn, ast.Attribute) and isinstance(fn.value, ast.Name) and fn.value.id == "self":
                        if fn.attr in workers:
                            worker_in_worker.append((rel, n.lineno, f"{name}() calls worker self.{fn.attr}()"))
                        if fn.attr in ("_log", "_log_pkg", "_log_sys", "_log_plugin", "_log_error"):
                            direct_ui.append((rel, n.lineno, f"{name}() calls self.{fn.attr}() directly"))
                    # self.query_one(...).<mutator>(...)
                    if isinstance(fn, ast.Attribute) and fn.attr in ("update", "write", "write_line", "mount", "remove", "clear", "add_row", "add_class", "remove_class", "focus") \
                       and isinstance(fn.value, ast.Call) and isinstance(fn.value.func, ast.Attribute) and fn.value.func.attr == "query_one":
                        direct_ui.append((rel, n.lineno, f"{name}() mutates widget via query_one().{fn.attr}() directly"))
print("list.append() with != 1 argument (lists):", bad_append or "none")
print("split/rsplit/partition on empty string:", empty_split or "none")
print("thread worker starting another worker :", worker_in_worker or "none")
print("thread worker touching UI directly    :", direct_ui or "none")
