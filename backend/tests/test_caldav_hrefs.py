"""A CalDAV server's hrefs (plan M10 task 15, decision 18, I14): one spelling per
resource, members of a calendar only on the origins she confirmed, and our file names
made from our event ids."""

import pytest

from app.core.config import get_settings
from app.modules.calendars.sync.caldav import hrefs
from app.modules.calendars.sync.caldav.hrefs import NotAMember, OriginRefused

CAL = "https://dav.test:8443/dav/calendars/anna/work/"


def test_differently_encoded_hrefs_match_one_resource() -> None:
    assert hrefs.same("/dav/a%20b.ics", "/dav/a b.ics")
    assert hrefs.same("/dav/%7Eanna/x.ics", "/dav/~anna/x.ics")
    assert hrefs.same("/dav/caf%c3%a9.ics", "/dav/café.ics")
    assert hrefs.same("https://DAV.test:8443/dav/a%2fb.ics", "https://dav.test:8443/dav/a%2Fb.ics")
    assert not hrefs.same("/dav/a%2Fb.ics", "/dav/a/b.ics")  # an encoded slash is no slash
    assert not hrefs.same("/dav/a.ics", "/dav/b.ics")


def test_within_names_only_the_confirmed_origins() -> None:
    origins = ("https://dav.test:8443",)
    assert hrefs.within("https://dav.test:8443/dav/x/", origins)
    assert hrefs.within("https://DAV.TEST.:8443/dav/x/", origins)
    assert not hrefs.within("https://dav.test/dav/x/", origins)  # another port
    assert not hrefs.within("https://other.test:8443/dav/x/", origins)
    assert not hrefs.within("http://dav.test:8443/dav/x/", origins)
    assert not hrefs.within("https://user@dav.test:8443/", origins)
    assert not hrefs.within("/relative/only", origins)


def test_members_are_the_calendars_own_children() -> None:
    assert hrefs.member(CAL, "/dav/calendars/anna/work/a%20b.ics") == "a%20b.ics"
    assert hrefs.member(CAL, "https://dav.test:8443/dav/calendars/anna/work/x.ics") == "x.ics"
    with pytest.raises(NotAMember) as other:
        hrefs.member(CAL, "https://other.test:8443/dav/calendars/anna/work/x.ics")
    assert other.value.reason == "href_on_another_host"
    for outside in ("/dav/calendars/anna/home/x.ics", "/dav/calendars/anna/work/", "../x.ics"):
        with pytest.raises(NotAMember) as refused:
            hrefs.member(CAL, outside)
        assert refused.value.reason == "href_outside"


def test_remote_ids_and_file_names_map_one_to_one() -> None:
    ours = "0192f3a4b5c6d7e8f90a1b2c3d4e5f600"
    assert hrefs.file_name(ours) == f"{ours}.ics"
    assert hrefs.remote_id(f"{ours}.ics") == ours
    for segment in ("plain", "x.ICS", ".ics", "a%2Fb.ics", "event.ics"):
        assert hrefs.file_name(hrefs.remote_id(segment)) == segment


def test_plain_http_is_refused_except_listed_hosts(monkeypatch: pytest.MonkeyPatch) -> None:
    settings = get_settings()
    monkeypatch.setattr(settings, "calendar_allowed_hosts", "")
    with pytest.raises(OriginRefused) as refused:
        hrefs.origin("http://nextcloud.lan/remote.php/dav", settings)
    assert refused.value.code == "calendar_sync.origin_not_https"
    assert hrefs.origin("https://Cloud.Example.com:443/x", settings) == "https://cloud.example.com"
    monkeypatch.setattr(settings, "calendar_allowed_hosts", "nextcloud.lan")
    assert hrefs.origin("http://nextcloud.lan:80/remote.php", settings) == "http://nextcloud.lan"
    assert hrefs.origin("http://nextcloud.lan:8080", settings) == "http://nextcloud.lan:8080"
    rules = hrefs.rules("http://nextcloud.lan/remote.php", settings)[0]
    assert rules.allow_http and "nextcloud.lan" in rules.private_hosts
    assert not hrefs.rules("https://cloud.example.com/", settings)[0].allow_http
    with pytest.raises(OriginRefused):
        hrefs.origin("http://cloud.example.com", settings)  # not listed
    with pytest.raises(OriginRefused) as private:
        hrefs.origin("https://10.1.2.3", settings)
    assert private.value.code == "calendar_sync.origin_private"
    for bad in ("ftp://x.test", "https://u:p@x.test", "https://", "not a url"):
        with pytest.raises(OriginRefused):
            hrefs.origin(bad, settings)
