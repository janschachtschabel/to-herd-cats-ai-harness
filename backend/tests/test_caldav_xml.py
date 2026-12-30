"""WebDAV XML from a CalDAV server is untrusted (plan M10 task 15, global constraints):
read by `calendars/sync/caldav_xml.py` alone, with no DTD, no entity, bounded in size,
depth and elements; and the request bodies it writes escape what they carry."""

import ast
from pathlib import Path

import pytest

import app
import scripts
from app.modules.calendars.sync import caldav_xml
from app.modules.calendars.sync.caldav_xml import DAV, XmlRefused

MULTISTATUS = b"""<?xml version="1.0" encoding="utf-8"?>
<d:multistatus xmlns:d="DAV:" xmlns:c="urn:ietf:params:xml:ns:caldav">
  <d:response>
    <d:href>/dav/cal/a.ics</d:href>
    <d:propstat>
      <d:prop><d:getetag>"1"</d:getetag><c:calendar-data>BEGIN:VCALENDAR</c:calendar-data></d:prop>
      <d:status>HTTP/1.1 200 OK</d:status>
    </d:propstat>
    <d:propstat>
      <d:prop><d:displayname/></d:prop>
      <d:status>HTTP/1.1 404 Not Found</d:status>
    </d:propstat>
  </d:response>
  <d:response>
    <d:href>/dav/cal/gone.ics</d:href>
    <d:status>HTTP/1.1 404 Not Found</d:status>
  </d:response>
  <d:sync-token>http://example.com/sync/7</d:sync-token>
</d:multistatus>"""


def test_a_multistatus_reads_into_responses_and_its_token() -> None:
    found = caldav_xml.multistatus(MULTISTATUS)
    first, gone = found.responses
    assert first.href == "/dav/cal/a.ics" and first.status is None
    assert first.text(DAV, "getetag") == '"1"'
    assert first.text(caldav_xml.CALDAV, "calendar-data") == "BEGIN:VCALENDAR"
    assert first.text(DAV, "displayname") is None  # a 404 propstat is no value
    assert (gone.href, gone.status) == ("/dav/cal/gone.ics", 404)
    assert found.sync_token == "http://example.com/sync/7"


def test_xml_with_entities_is_refused() -> None:
    laughs = b"""<?xml version="1.0"?>
<!DOCTYPE d [<!ENTITY a "aaaaaaaaaa"><!ENTITY b "&a;&a;&a;&a;&a;&a;&a;&a;">]>
<d:multistatus xmlns:d="DAV:"><d:response><d:href>&b;</d:href></d:response></d:multistatus>"""
    external = b"""<?xml version="1.0"?>
<!DOCTYPE d [<!ENTITY x SYSTEM "file:///etc/passwd">]>
<d:multistatus xmlns:d="DAV:"><d:response><d:href>&x;</d:href></d:response></d:multistatus>"""
    doctype_only = b"""<?xml version="1.0"?><!DOCTYPE d SYSTEM "http://x.test/d.dtd">
<d:multistatus xmlns:d="DAV:"/>"""
    undefined = b"""<d:multistatus xmlns:d="DAV:"><d:href>&nope;</d:href></d:multistatus>"""
    for body in (laughs, external, doctype_only, undefined):
        with pytest.raises(XmlRefused):
            caldav_xml.parse(body)


def test_an_oversized_multistatus_is_cut_off() -> None:
    body = b'<d:multistatus xmlns:d="DAV:">' + b" " * caldav_xml.MAX_BYTES + b"</d:multistatus>"
    with pytest.raises(XmlRefused) as refused:
        caldav_xml.parse(body)
    assert refused.value.code == "calendar_sync.xml_too_large"


def test_deep_nesting_and_too_many_elements_are_refused() -> None:
    deep = b"<a>" * (caldav_xml.MAX_DEPTH + 1) + b"</a>" * (caldav_xml.MAX_DEPTH + 1)
    with pytest.raises(XmlRefused):
        caldav_xml.parse(deep)
    many = b"<a>" + b"<b/>" * caldav_xml.MAX_ELEMENTS + b"</a>"
    with pytest.raises(XmlRefused):
        caldav_xml.parse(many)


def test_malformed_xml_is_refused_with_a_code_never_its_text() -> None:
    with pytest.raises(XmlRefused) as refused:
        caldav_xml.parse(b"<a><b>secret-words</a>")
    assert refused.value.code == "calendar_sync.xml_invalid"
    assert "secret" not in str(refused.value)


def test_request_bodies_escape_what_they_carry() -> None:
    body = caldav_xml.multiget(["/cal/a&b<c>.ics"])
    root = caldav_xml.parse(body)
    assert [h.text for h in root.all(DAV, "href")] == ["/cal/a&b<c>.ics"]
    report = caldav_xml.sync_collection('to"k<en>&')
    assert caldav_xml.parse(report).find(DAV, "sync-token").text == 'to"k<en>&'  # type: ignore[union-attr]


def test_an_error_body_names_its_precondition() -> None:
    body = b"""<?xml version="1.0"?><d:error xmlns:d="DAV:"
      xmlns:c="urn:ietf:params:xml:ns:caldav"><c:no-uid-conflict>
      <d:href>/cal/theirs.ics</d:href></c:no-uid-conflict></d:error>"""
    found = caldav_xml.error(body)
    assert found is not None
    conflict = found.find(caldav_xml.CALDAV, "no-uid-conflict")
    assert conflict is not None and conflict.find(DAV, "href").text == "/cal/theirs.ics"  # type: ignore[union-attr]
    assert caldav_xml.error(b"not xml at all") is None


def _imports(path: Path) -> set[str]:
    found: set[str] = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            found |= {alias.name for alias in node.names}
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            found.add(node.module)
    return found


def test_only_caldav_xml_imports_an_xml_parser() -> None:
    """The plan names `defusedxml`; the standard library's expat, hardened in
    `caldav_xml`, serves instead (no new dependency). Besides it only the operator's
    own S3 store is read with `xml` (`core/s3_client.py`, M9b) and Office files in their bounded child
    (`conversion/office_xml.py`)."""
    root = Path(app.__file__).parent
    allowed = {
        Path("app/modules/calendars/sync/caldav_xml.py"),
        Path("app/core/s3_client.py"),
        Path("app/modules/conversion/office_xml.py"),  # expat, hardened alike
    }
    found = {
        path.relative_to(root.parent)
        for top in (root, Path(scripts.__file__).parent)
        for path in top.rglob("*.py")
        if any(n.split(".")[0] in {"xml", "pyexpat", "defusedxml", "lxml"} for n in _imports(path))
    }
    assert found - allowed == set()
    assert Path("app/modules/calendars/sync/caldav_xml.py") in found  # not vacuous
