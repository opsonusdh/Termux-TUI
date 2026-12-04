import ast
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

KNOWN_BASE_ATTRS = {
    "app", "screen", "screen_stack", "styles", "query", "query_one", "query_exactly_one",
    "mount", "mount_all", "remove", "remove_children", "focus", "blur", "focused",
    "id", "classes", "name", "display", "visible", "disabled", "loading",
    "add_class", "remove_class", "toggle_class", "has_class", "set_class", "set_classes",
    "refresh", "update", "render", "compose", "on_mount", "on_unmount", "on_show", "on_hide",
    "call_later", "call_after_refresh", "call_from_thread", "run_worker", "set_timer",
    "set_interval", "post_message", "notify", "bell", "push_screen", "pop_screen",
    "pop_screen_wait", "switch_screen", "install_screen", "uninstall_screen", "dismiss",
    "data_bind", "parent", "children", "size", "region",
    "virtual_size", "scroll_to", "scroll_visible", "scroll_home", "scroll_end",
    "scroll_offset", "container_size", "outer_size", "content_size", "border_title",
    "border_subtitle", "tooltip", "value", "cursor_position", "cursor_type",
    "placeholder", "password", "selection", "highlighted", "index", "options",
    "label", "variant", "theme", "dark", "light", "title", "sub_title", "icon",
    "log", "console", "run", "run_async", "exit", "suspend", "set_focus",
    "get_widget_by_id", "get_child_by_id", "walk_children", "ancestors",
    "ancestors_with_self", "is_mounted", "is_running", "is_attached",
    "workers", "set_reactive", "mutate_reactive", "capture_mouse", "release_mouse",
    "automatic_refresh", "auto_refresh", "set_styles", "animate",
    "node", "button", "input", "control", "key", "character",
    "write", "write_line", "clear", "lines", "line_count", "max_lines",
    "add_columns", "add_column", "add_row", "add_rows", "remove_row",
    "sort", "get_row", "get_cell", "update_cell", "cursor_row", "cursor_column",
    "row_count", "column_count", "zebra_stripes", "cursor_coordinate",
    "add_leaf", "add", "root", "cursor_node", "select_node", "toggle", "expand",
    "collapse", "show_root", "guide_depth", "clear_options", "add_option",
    "add_options", "add_item", "add_items", "append", "extend", "insert",
    "query_children",
    "action_quit", "action_toggle_dark", "action_focus_next", "action_focus_previous",
    "COMMANDS", "BINDINGS", "CSS", "CSS_PATH", "TITLE", "SUB_TITLE", "ENABLE_COMMAND_PALETTE",
    "register_theme", "set_theme", "get_theme", "available_themes", "current_theme",
    "AUTO_FOCUS", "screen_class_name",
    "plugin_manager",
}

class Analyzer(ast.NodeVisitor):
    def __init__(self):
        self.class_members = {}   # class name -> set of all member names (methods, class vars, self.X=)
        self.class_reads = {}     # class name -> list of (attr, lineno)
        self.class_stack = []
        self.self_name_stack = []

    def visit_ClassDef(self, node):
        self.class_stack.append(node.name)
        self.class_members.setdefault(node.name, set())
        # gather base class names (string) for info only
        for stmt in node.body:
            if isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef)):
                self.class_members[node.name].add(stmt.name)
            elif isinstance(stmt, ast.Assign):
                for t in stmt.targets:
                    if isinstance(t, ast.Name):
                        self.class_members[node.name].add(t.id)
                    elif isinstance(t, ast.Tuple):
                        for e in t.elts:
                            if isinstance(e, ast.Name):
                                self.class_members[node.name].add(e.id)
            elif isinstance(stmt, ast.AnnAssign):
                if isinstance(stmt.target, ast.Name):
                    self.class_members[node.name].add(stmt.target.id)
        for stmt in node.body:
            self.visit(stmt)
        self.class_stack.pop()

    def visit_FunctionDef(self, node):
        in_class = bool(self.class_stack) and self._immediate_parent_is_class
        args = node.args
        argnames = [a.arg for a in args.posonlyargs] + [a.arg for a in args.args]
        self_name = argnames[0] if argnames else None
        self.self_name_stack.append(self_name if self.class_stack else None)
        for stmt in node.body:
            self.visit(stmt)
        self.self_name_stack.pop()

    visit_AsyncFunctionDef = visit_FunctionDef

    @property
    def _immediate_parent_is_class(self):
        return True

    def visit_Assign(self, node):
        self.visit(node.value)
        for t in node.targets:
            self._maybe_record_attr_assign(t)
            self.visit(t)

    def visit_AnnAssign(self, node):
        if node.value:
            self.visit(node.value)
        self._maybe_record_attr_assign(node.target)

    def visit_AugAssign(self, node):
        self.visit(node.value)
        self.visit(node.target)

    def visit_For(self, node):
        self.visit(node.iter)
        self._maybe_record_attr_assign(node.target)
        for s in node.body:
            self.visit(s)
        for s in node.orelse:
            self.visit(s)
    visit_AsyncFor = visit_For

    def visit_With(self, node):
        for item in node.items:
            self.visit(item.context_expr)
            if item.optional_vars:
                self._maybe_record_attr_assign(item.optional_vars)
        for s in node.body:
            self.visit(s)
    visit_AsyncWith = visit_With

    def _maybe_record_attr_assign(self, target):
        if isinstance(target, ast.Attribute) and isinstance(target.value, ast.Name):
            self_name = self.self_name_stack[-1] if self.self_name_stack else None
            if self_name and target.value.id == self_name and self.class_stack:
                self.class_members[self.class_stack[-1]].add(target.attr)
        elif isinstance(target, (ast.Tuple, ast.List)):
            for e in target.elts:
                self._maybe_record_attr_assign(e)
        elif isinstance(target, ast.Starred):
            self._maybe_record_attr_assign(target.value)

    def visit_Attribute(self, node):
        self.visit(node.value)
        if isinstance(node.ctx, ast.Load) and isinstance(node.value, ast.Name):
            self_name = self.self_name_stack[-1] if self.self_name_stack else None
            if self_name and node.value.id == self_name and self.class_stack:
                self.class_reads.setdefault(self.class_stack[-1], []).append((node.attr, node.lineno))


def analyze_file(path):
    rel = path.relative_to(ROOT)
    src = path.read_text(encoding="utf-8", errors="replace")
    try:
        tree = ast.parse(src)
    except SyntaxError:
        return
    a = Analyzer()
    a.visit(tree)
    for cls, reads in a.class_reads.items():
        members = a.class_members.get(cls, set())
        seen = set()
        for attr, lineno in reads:
            if attr in members or attr in KNOWN_BASE_ATTRS:
                continue
            if attr.startswith("on_") or attr.startswith("watch_") or attr.startswith("compute_") or attr.startswith("validate_") or attr.startswith("action_"):
                continue
            key = (cls, attr)
            print(f"{rel}:{lineno}: class {cls}: self.{attr}  [members defined: {len(members)}]")

if __name__ == "__main__":
    for p in sorted(ROOT.rglob("*.py")):
        if ".git" in p.parts or "tests" in p.parts:
            continue
        analyze_file(p)
