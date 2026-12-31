"""Die Liste der hochgeladenen Dateien darf nie faelschlich als leer gelten (sonst laedt der Lauf die ganze Seite neu)."""
import io, os, sys
import pytest
pytest.importorskip("paramiko")
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
import deploy_strato as d


class C:
    def __init__(self, *a): self.a = list(a)
    def open(self, p):
        x = self.a.pop(0) if len(self.a) > 1 else self.a[0]
        if isinstance(x, Exception): raise x
        return io.BytesIO(x)


def test_halb_geschrieben_wird_erneut_gelesen():
    assert d.lies_manifest(C(b"", b'{"a": "1', b'{"a": "1"}'), "m", pause=0) == {"a": "1"}

def test_fehlt_wirklich():
    assert d.lies_manifest(C(FileNotFoundError()), "m", pause=0) == {}

def test_dauerhaft_unlesbar_bricht_ab():
    with pytest.raises(RuntimeError): d.lies_manifest(C(b"{"), "m", pause=0)

def test_kurz_weg_beim_ersetzen():
    assert d.lies_manifest(C(FileNotFoundError(), b'{"a": "1"}'), "m", pause=0) == {"a": "1"}
