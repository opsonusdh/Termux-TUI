# tests

No Textual needed -- `stubs.py` stands in for Textual/Rich so the project's own logic can be executed anywhere
(including on the phone, even with the real Textual installed: the stand-ins only exist inside the test process).

    python tests/run_tests.py      # 40 experiments that execute the real code (plugin loading, parsing, handlers...)
    python tests/layout_regression.py  # 42 real-Textual geometry checks at phone and desktop sizes
    python tests/classscan.py      # whole-project scans: 2-arg list.append, empty split, worker-in-worker, UI-from-thread
    python tests/checker.py        # undefined names (NameError) in every file
    python tests/self_attr_check2.py   # self.x read but never defined
    python tests/id_check.py       # query_one("#id") with no widget of that id

Device-specific behaviour (colours, Termux:API, pkg output) is covered by the checklist in
FIXES_AND_EXPERIMENTS.md instead.
