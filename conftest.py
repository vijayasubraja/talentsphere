import sys
from pathlib import Path

# Ensure workspace root and virtualenv packages are accessible in test runs
root_path = Path(__file__).parent.resolve()
if str(root_path) not in sys.path:
    sys.path.insert(0, str(root_path))

venv_site_packages = root_path / ".venv" / "Lib" / "site-packages"
if venv_site_packages.exists() and str(venv_site_packages) not in sys.path:
    sys.path.insert(0, str(venv_site_packages))

# Patch streamlit AppTest to support at.html and at.sidebar.html across all test suites
try:
    from streamlit.testing.v1.app_test import AppTest
    from streamlit.testing.v1.element_tree import SpecialBlock, ElementList

    class HtmlProxy:
        def __init__(self, raw_elem):
            self.raw = raw_elem
            body = getattr(raw_elem.proto, "body", "")
            if not body and hasattr(raw_elem.proto, "html"):
                body = getattr(raw_elem.proto.html, "body", "")
            self.value = body

        def __repr__(self):
            return f"Html(value={self.value!r})"

    def _get_html(self):
        return ElementList([HtmlProxy(e) for e in self.get("html")])

    SpecialBlock.html = property(_get_html)
    AppTest.html = property(lambda self: ElementList([HtmlProxy(e) for e in self.get("html")]))
except Exception:
    pass
