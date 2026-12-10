"""A broken Overpass server answers 200; that must be a failure, not 'no roads'."""
import pytest

from backend.assess import osm_layers as ol


class _Reply:
    status_code, ok, reason = 200, True, "OK"

    def __init__(self, body):
        self.body = body

    def json(self):
        if self.body is None:
            raise ValueError("not json")
        return self.body


def test_error_page_and_runtime_error_are_failures():
    assert ol._broken_answer(_Reply(None))
    assert ol._broken_answer(_Reply({"elements": [], "remark": "runtime error: open64: 2 No such file"}))
    assert ol._broken_answer(_Reply({"elements": []})) is None


@pytest.mark.parametrize("body", [None, {"elements": [], "remark": "runtime error: Query timed out"}])
def test_the_request_raises_so_another_server_is_tried(monkeypatch, body):
    import requests
    from osmnx import _http

    monkeypatch.setattr(requests, "post", lambda *a, **k: _Reply(body))
    monkeypatch.setattr(_http, "_retrieve_from_cache", lambda url: None)
    with pytest.raises(ol.ResponseStatusCodeError):
        ol._polite_overpass_request({"data": "q"})
