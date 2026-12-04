import ast
import sys
import os
import builtins
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

BUILTIN_NAMES = set(dir(builtins)) | {
    "__file__", "__name__", "__doc__", "__package__", "__builtins__",
    "__spec__", "__loader__", "__path__", "__all__", "__annotations__",
    "__qualname__", "__class__", "__module__", "__dict__",
}

class Scope:
    def __init__(self, kind, parent=None, node=None):
        self.kind = kind  # 'module','function','class','lambda','comprehension'
        self.parent = parent
        self.names = set()
        self.globals = set()
        self.nonlocals = set()
        self.node = node

    def define(self, name):
        self.names.add(name)

class UndefinedNameChecker(ast.NodeVisitor):
    def __init__(self, filename, module_names_global=None):
        self.filename = filename
        self.issues = []
        self.module_scope = Scope('module')
        self.scope_stack = [self.module_scope]
        self.star_imports = False
        self.class_attr_assigns = {}  # class_qualname -> set of attr names assigned via self.X =
        self.class_attr_reads = {}    # class_qualname -> list of (attr, lineno)
        self.class_stack = []
        self.current_self_name_stack = []  # track the 'self'/'cls' param name per function

    # ---------- scope helpers ----------
    def push_scope(self, kind, node=None):
        s = Scope(kind, parent=self.scope_stack[-1], node=node)
        self.scope_stack.append(s)
        return s

    def pop_scope(self):
        self.scope_stack.pop()

    def current(self):
        return self.scope_stack[-1]

    def define(self, name):
        self.current().define(name)

    def is_defined(self, name):
        if name in BUILTIN_NAMES:
            return True
        if self.star_imports:
            return True
        # walk function/module scopes (skip class scopes unless it's the immediate current scope)
        i = len(self.scope_stack) - 1
        first = True
        while i >= 0:
            sc = self.scope_stack[i]
            if sc.kind == 'class' and not first:
                # class scopes are not visible to nested functions
                i -= 1
                first = False
                continue
            if name in sc.names:
                return True
            if sc.kind == 'module':
                break
            i -= 1
            first = False
        return False

    # ---------- visit methods ----------
    def visit_Module(self, node):
        for stmt in node.body:
            self.visit(stmt)

    def visit_Import(self, node):
        for alias in node.names:
            bind = alias.asname or alias.name.split(".")[0]
            self.define(bind)

    def visit_ImportFrom(self, node):
        for alias in node.names:
            if alias.name == "*":
                self.star_imports = True
                continue
            bind = alias.asname or alias.name
            self.define(bind)

    def _handle_target(self, target):
        if isinstance(target, ast.Name):
            self.define(target.id)
        elif isinstance(target, (ast.Tuple, ast.List)):
            for elt in target.elts:
                self._handle_target(elt)
        elif isinstance(target, ast.Starred):
            self._handle_target(target.value)
        elif isinstance(target, (ast.Attribute, ast.Subscript)):
            self.visit(target)  # the value part needs checking, attr itself isn't a Name binding

    def visit_Assign(self, node):
        self.visit(node.value)
        for t in node.targets:
            self._handle_target(t)
            self._record_self_attr_assign(t)

    def visit_AugAssign(self, node):
        self.visit(node.value)
        # aug assign target must already exist typically; treat as both use+def
        self.visit(node.target)
        self._handle_target(node.target)

    def visit_AnnAssign(self, node):
        if node.value:
            self.visit(node.value)
        self._handle_target(node.target)
        self._record_self_attr_assign(node.target)
        # don't visit annotation strictly (could be forward ref string)

    def visit_NamedExpr(self, node):  # walrus
        self.visit(node.value)
        self._handle_target(node.target)

    def visit_For(self, node):
        self.visit(node.iter)
        self._handle_target(node.target)
        self._record_self_attr_assign(node.target)
        for stmt in node.body:
            self.visit(stmt)
        for stmt in node.orelse:
            self.visit(stmt)

    visit_AsyncFor = visit_For

    def visit_With(self, node):
        for item in node.items:
            self.visit(item.context_expr)
            if item.optional_vars:
                self._handle_target(item.optional_vars)
        for stmt in node.body:
            self.visit(stmt)

    visit_AsyncWith = visit_With

    def visit_ExceptHandler(self, node):
        if node.type:
            self.visit(node.type)
        if node.name:
            self.define(node.name)
        for stmt in node.body:
            self.visit(stmt)

    def visit_Global(self, node):
        for n in node.names:
            self.current().globals.add(n)
            self.module_scope.define(n)  # treat as defined at module level for simplicity

    def visit_Nonlocal(self, node):
        for n in node.names:
            self.current().nonlocals.add(n)

    def _args_names(self, args: ast.arguments):
        names = []
        for a in getattr(args, 'posonlyargs', []):
            names.append(a.arg)
        for a in args.args:
            names.append(a.arg)
        if args.vararg:
            names.append(args.vararg.arg)
        for a in args.kwonlyargs:
            names.append(a.arg)
        if args.kwarg:
            names.append(args.kwarg.arg)
        return names

    def _visit_defaults(self, args: ast.arguments):
        for d in args.defaults:
            self.visit(d)
        for d in args.kw_defaults:
            if d is not None:
                self.visit(d)

    def visit_FunctionDef(self, node, is_async=False):
        # decorators evaluated in enclosing scope
        for dec in node.decorator_list:
            self.visit(dec)
        self._visit_defaults(node.args)
        for default_annotation in list(node.args.args) + list(node.args.kwonlyargs):
            if default_annotation.annotation:
                pass  # skip annotation checking (often forward refs / complex)
        if node.returns:
            pass
        # define function name in enclosing scope
        self.define(node.name)
        in_class = self.current().kind == 'class'
        self.push_scope('function', node)
        argnames = self._args_names(node.args)
        for n in argnames:
            self.define(n)
        self_name = None
        if in_class and argnames:
            self_name = argnames[0]
        self.current_self_name_stack.append(self_name)
        for stmt in node.body:
            self.visit(stmt)
        self.current_self_name_stack.pop()
        self.pop_scope()

    def visit_AsyncFunctionDef(self, node):
        self.visit_FunctionDef(node, is_async=True)

    def visit_Lambda(self, node):
        self._visit_defaults(node.args)
        self.push_scope('function', node)
        for n in self._args_names(node.args):
            self.define(n)
        self.visit(node.body)
        self.pop_scope()

    def visit_ClassDef(self, node):
        for dec in node.decorator_list:
            self.visit(dec)
        for base in node.bases:
            self.visit(base)
        for kw in node.keywords:
            self.visit(kw.value)
        self.define(node.name)
        self.class_stack.append(node.name)
        self.push_scope('class', node)
        for stmt in node.body:
            self.visit(stmt)
        self.pop_scope()
        self.class_stack.pop()

    def _comp_generators(self, generators, first_iter_in_parent=True):
        for i, gen in enumerate(generators):
            if i == 0 and first_iter_in_parent:
                pass  # first iter visited in parent scope by caller
            else:
                self.visit(gen.iter)
            self._handle_target(gen.target)
            for cond in gen.ifs:
                self.visit(cond)

    def _visit_comp(self, node, elt_fields):
        # outermost iterable evaluated in enclosing scope
        if node.generators:
            self.visit(node.generators[0].iter)
        self.push_scope('comprehension', node)
        for i, gen in enumerate(node.generators):
            self._handle_target(gen.target)
            if i > 0:
                self.visit(gen.iter)
            for cond in gen.ifs:
                self.visit(cond)
        for f in elt_fields:
            self.visit(f)
        self.pop_scope()

    def visit_ListComp(self, node):
        self._visit_comp(node, [node.elt])

    def visit_SetComp(self, node):
        self._visit_comp(node, [node.elt])

    def visit_GeneratorExp(self, node):
        self._visit_comp(node, [node.elt])

    def visit_DictComp(self, node):
        self._visit_comp(node, [node.key, node.value])

    def visit_Name(self, node):
        if isinstance(node.ctx, ast.Load):
            if not self.is_defined(node.id):
                self.issues.append((node.lineno, node.col_offset, node.id))
        elif isinstance(node.ctx, (ast.Store, ast.Param)):
            self.define(node.id)
        elif isinstance(node.ctx, ast.Del):
            pass

    def _record_self_attr_assign(self, target):
        # record self.X = ... style assigns for the current class (any method)
        if isinstance(target, ast.Attribute) and isinstance(target.value, ast.Name):
            self_name = self.current_self_name_stack[-1] if self.current_self_name_stack else None
            if self_name and target.value.id == self_name and self.class_stack:
                cls = self.class_stack[-1]
                self.class_attr_assigns.setdefault(cls, set()).add(target.attr)

    def visit_Attribute(self, node):
        self.visit(node.value)
        if isinstance(node.ctx, ast.Load) and isinstance(node.value, ast.Name):
            self_name = self.current_self_name_stack[-1] if self.current_self_name_stack else None
            if self_name and node.value.id == self_name and self.class_stack:
                cls = self.class_stack[-1]
                self.class_attr_reads.setdefault(cls, []).append((node.attr, node.lineno))

    def visit_ClassDef_toplevel_attrs(self, node):
        # record class-level (not instance) attribute assignments e.g. BINDINGS = [...]
        pass


def check_file(path: Path):
    src = path.read_text(encoding="utf-8", errors="replace")
    try:
        tree = ast.parse(src, filename=str(path))
    except SyntaxError as e:
        return {"syntax_error": f"{e.msg} at line {e.lineno}, col {e.offset}"}, None
    checker = UndefinedNameChecker(str(path))
    try:
        checker.visit(tree)
    except RecursionError:
        return {"syntax_error": "recursion error during analysis"}, None
    return checker, tree


if __name__ == "__main__":
    pyfiles = sorted(ROOT.rglob("*.py"))
    pyfiles = [p for p in pyfiles if ".git" not in p.parts and "tests" not in p.parts]
    total_issues = 0
    for p in pyfiles:
        rel = p.relative_to(ROOT)
        result, tree = check_file(p)
        if tree is None:
            print(f"[SYNTAX ERROR] {rel}: {result['syntax_error']}")
            continue
        checker = result
        if checker.issues:
            print(f"--- {rel} ---")
            for lineno, col, name in checker.issues:
                print(f"  line {lineno}: possibly undefined name '{name}'")
                total_issues += 1
    print(f"\nTOTAL possible-undefined-name issues: {total_issues}")
