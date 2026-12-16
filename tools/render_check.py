#!/usr/bin/env python3
"""Draw the whole page without a browser, a network or a scan provider.

The app is one long Streamlit script, so an error inside any tab is invisible
until someone clicks that tab. This test replaces Streamlit with a recorder,
blocks every network call, and imports the app twice: once with no scan and once
with a saved scan in the session. If both runs finish, every tab was drawn.

    python tools/render_check.py

Exit code 0 means the page drew. It does NOT mean the numbers are right; the
data checks and the live scan do that.
"""
from __future__ import annotations

import sys
import traceback
import types
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOOLS = ROOT / "tools"


# --------------------------------------------------------------------- recorder
class Recorder:
    """Every st.something(...) call lands here, so a test can look at it."""

    def __init__(self) -> None:
        self.calls: list[tuple[str, dict]] = []
        self.keys: set[str] = set()

    def add(self, name: str, **kw) -> None:
        key = kw.get("key")
        if key is not None:
            if key in self.keys:
                raise RuntimeError(f"duplicate Streamlit widget key: {key}")
            self.keys.add(key)
        self.calls.append((name, kw))

    def count(self, name: str) -> int:
        return sum(1 for n, _ in self.calls if n == name)

    def texts(self) -> str:
        out = []
        for name, kw in self.calls:
            body = kw.get("body") or kw.get("label") or ""
            out.append(f"{name}: {body}")
        return "\n".join(out)


WIDGETS = {"button", "form_submit_button", "download_button", "checkbox", "toggle",
           "radio", "selectbox", "multiselect", "slider", "select_slider", "number_input",
           "text_input", "text_area", "date_input", "time_input", "color_picker",
           "file_uploader", "camera_input", "segmented_control", "pills", "data_editor"}


class Block:
    """Works as `with st.expander(...)` and as `st.container().markdown(...)`."""

    REG = None  # the stub streamlit module, set in make_streamlit

    def __init__(self, rec: Recorder, name: str) -> None:
        self._rec, self._name = rec, name

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def __getattr__(self, attr):
        # A widget inside a column must return a value, exactly like the real one.
        if attr in WIDGETS and Block.REG is not None:
            return getattr(Block.REG, attr)

        def call(*a, **kw):
            if attr in ("columns", "tabs"):
                n = a[0] if a and isinstance(a[0], int) else len(a[0]) if a else 1
                return [Block(self._rec, attr) for _ in range(n)]
            self._rec.add(attr, body=str(a[0]) if a else "")
            return Block(self._rec, attr)
        return call


class Progress(Block):
    def progress(self, *a, **kw):
        return None

    def empty(self):
        return None


class Sidebar(Block):
    pass


def make_streamlit(rec: Recorder) -> types.ModuleType:
    st = types.ModuleType("streamlit")

    class _State(dict):
        def __getattr__(self, k):
            try:
                return self[k]
            except KeyError:
                raise AttributeError(k)

        def __setattr__(self, k, v):
            self[k] = v

        def __delattr__(self, k):
            self.pop(k, None)

    state = _State()
    st.session_state = state
    st.query_params = _State()
    Block.REG = st

    def remember(name):
        def fn(*a, **kw):
            rec.add(name, body=str(a[0]) if a else "", label=str(kw.get("label", "")))
            return Block(rec, name)

        return fn

    # Plain writers.
    for name in ("title", "header", "subheader", "markdown", "caption", "text",
                 "write", "code", "latex", "json", "info", "success", "warning",
                 "error", "exception", "toast", "divider", "help", "badge",
                 "metric", "dataframe", "table", "line_chart", "bar_chart",
                 "area_chart", "pyplot", "altair_chart", "vega_lite_chart",
                 "plotly_chart", "map", "image", "audio", "video", "write_stream",
                 "space", "logo", "feedback", "html"):
        setattr(st, name, remember(name))

    # Layout that returns something usable.
    def columns(spec=1, *a, **kw):
        n = spec if isinstance(spec, int) else len(spec)
        return [Block(rec, "column") for _ in range(n)]

    def tabs(labels, *a, **kw):
        for label in labels:
            rec.add("tab_label", body=str(label))
        return [Block(rec, "tab") for _ in labels]

    def expander(label, *a, **kw):
        rec.add("expander", body=str(label))
        return Block(rec, "expander")

    def container(*a, **kw):
        return Block(rec, "container")

    def form(key, *a, **kw):
        return Block(rec, "form")

    def popover(label, *a, **kw):
        return Block(rec, "popover")

    def status(label, *a, **kw):
        return Block(rec, "status")

    def spinner(label, *a, **kw):
        return Block(rec, "spinner")

    def empty():
        return Block(rec, "empty")

    def progress(value=0, text=""):
        rec.add("progress", body=str(text))
        return Progress(rec, "progress")

    st.columns, st.tabs, st.expander = columns, tabs, expander
    st.container, st.form, st.popover, st.status = container, form, popover, status
    st.spinner, st.empty, st.progress = spinner, empty, progress
    st.sidebar = Sidebar(rec, "sidebar")

    # Widgets return the value a user would pick with no changes. Each keyed
    # widget records its key so a duplicate key fails this check, as it does in
    # Streamlit.
    def _widget(name, value_fn):
        def fn(*a, **kw):
            rec.add(name, body=str(a[0]) if a else "", key=kw.get("key"))
            return value_fn(a, kw)

        return fn

    def _first_option(a, kw):
        opts = a[1] if len(a) > 1 else kw.get("options", [])
        return list(opts)[0] if opts else None

    def _slider_value(a, kw):
        if kw.get("value") is not None:
            return kw["value"]
        if len(a) > 3:
            return a[3]
        return a[1] if len(a) > 1 else 0

    def _number_value(a, kw):
        if kw.get("value") is not None:
            return kw["value"]
        if len(a) > 3:
            return a[3]
        return a[1] if len(a) > 1 else 0

    def _text_value(a, kw):
        if kw.get("value") is not None:
            return kw["value"]
        return a[1] if len(a) > 1 else ""

    st.button = _widget("button", lambda a, kw: False)
    st.form_submit_button = st.button
    st.download_button = _widget("download", lambda a, kw: False)
    st.link_button = _widget("link_button", lambda a, kw: None)
    st.page_link = _widget("page_link", lambda a, kw: None)
    st.checkbox = _widget("checkbox", lambda a, kw: kw.get("value", False))
    st.toggle = st.checkbox
    st.radio = _widget("radio", _first_option)
    st.selectbox = _widget("selectbox", _first_option)
    st.multiselect = _widget("multiselect", lambda a, kw: kw.get("default", []))
    st.slider = _widget("slider", _slider_value)
    st.select_slider = st.slider
    st.number_input = _widget("number_input", _number_value)
    st.text_input = _widget("text_input", _text_value)
    st.text_area = st.text_input
    st.date_input = _widget("date_input", lambda a, kw: kw.get("value"))
    st.time_input = _widget("time_input", lambda a, kw: kw.get("value"))
    st.color_picker = _widget("color_picker", lambda a, kw: kw.get("value", "#000000"))
    st.file_uploader = _widget("file_uploader", lambda a, kw: None)
    st.camera_input = st.file_uploader
    st.segmented_control = _widget("segmented_control", _first_option)
    st.pills = st.segmented_control
    st.data_editor = _widget("data_editor",
                             lambda a, kw: a[0] if a else kw.get("data"))
    st.fragment = lambda *a, **kw: (lambda fn: fn)

    def cache(*a, **kw):
        if a and callable(a[0]):
            return a[0]

        def wrap(fn):
            return fn

        return wrap

    st.cache_data = cache
    st.cache_resource = cache
    st.rerun = lambda *a, **kw: None
    st.stop = lambda *a, **kw: (_ for _ in ()).throw(SystemExit("st.stop"))
    st.switch_page = lambda *a, **kw: None
    st.navigation = lambda *a, **kw: None
    st.set_page_config = lambda *a, **kw: None
    st.experimental_rerun = st.rerun
    st.context = types.SimpleNamespace(cookies={}, headers={}, url="")
    st.components = types.SimpleNamespace(v1=types.SimpleNamespace(html=lambda *a, **kw: None,
                                                                  iframe=lambda *a, **kw: None))
    st.column_config = types.SimpleNamespace(
        **{k: (lambda *a, **kw: None) for k in
           ("NumberColumn", "TextColumn", "ProgressColumn", "CheckboxColumn",
            "SelectboxColumn", "DateColumn", "LinkColumn", "ListColumn",
            "ImageColumn", "LineChartColumn", "BarChartColumn", "JsonColumn")})

    def fallback(name):
        def fn(*a, **kw):
            rec.add(name, body=str(a[0]) if a else "")
            return Block(rec, name)

        return fn

    def __getattr__(name):
        return fallback(name)

    st.__getattr__ = __getattr__  # module __getattr__ only works on modules, so patch below
    return st


# ------------------------------------------------------------------ no network
class _NoNetwork:
    """Any request returns a failure the app already handles."""

    status_code = 503
    ok = False
    text = ""
    content = b""

    def json(self, *a, **kw):
        raise ValueError("no network in render_check")

    def raise_for_status(self):
        raise RuntimeError("no network in render_check")

    def iter_lines(self, *a, **kw):
        return iter(())

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


def block_network() -> None:
    import requests

    def get(*a, **kw):
        return _NoNetwork()

    requests.get = get
    requests.post = get
    requests.head = get
    requests.request = get
    requests.Session.request = lambda self, *a, **kw: _NoNetwork()
    requests.Session.get = lambda self, *a, **kw: _NoNetwork()


# --------------------------------------------------------------------- one run
def draw(seed: bool) -> tuple[Recorder, str]:
    rec = Recorder()
    st = make_streamlit(rec)
    sys.modules["streamlit"] = st
    if str(TOOLS) not in sys.path:
        sys.path.insert(0, str(TOOLS))

    # A helper that imported Streamlit keeps the old stub after the next draw
    # starts. Clear every such module, so a key from the first draw cannot look
    # like a duplicate key in the second.
    for name, mod in list(sys.modules.items()):
        path = str(getattr(mod, "__file__", "") or "")
        stale_helper = path.startswith(str(TOOLS)) and hasattr(mod, "st")
        if (name in ("android_scanner_app", "signals", "method_ui", "investor_methods_ui")
                or name.startswith("custom_") or stale_helper):
            del sys.modules[name]

    if seed:
        import pandas as pd

        sys.path.insert(0, str(TOOLS))
        from scan_archive import read_index  # noqa: E402

        idx = read_index()
        if idx.empty:
            return rec, "SKIP: no saved scan to seed with"
        latest = idx.sort_values("saved_utc").iloc[-1]
        df = pd.read_csv(ROOT / "cache" / "scans" / latest["file"], compression="gzip")
        st.session_state["scan_df"] = df
        st.session_state["top10_df"] = df.head(10).copy()
        st.session_state["scan_meta"] = {"scanned": len(df)}

    import importlib.util

    spec = importlib.util.spec_from_file_location("android_scanner_app", ROOT / "android_scanner_app.py")
    mod = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(mod)
        return rec, ""
    except SystemExit:
        return rec, ""
    except Exception:
        return rec, traceback.format_exc()


if __name__ == "__main__":
    block_network()
    ok = True
    for seed, label in ((False, "cold page"), (True, "page with a saved scan")):
        rec, err = draw(seed)
        tabs = rec.count("tab_label")
        print(f"{label}: {len(rec.calls)} draws, {tabs} tabs")
        if err.startswith("SKIP:"):
            print("  SKIP:", err[5:].strip())
            continue
        if err:
            ok = False
            print("  FAIL:", err.strip().splitlines()[-1])
            print("\n".join("  " + l for l in err.strip().splitlines()[-12:]))
        elif tabs < 10 and seed:
            ok = False
            print("  FAIL: fewer than 10 tabs were drawn")
    print("render_check:", "PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)
