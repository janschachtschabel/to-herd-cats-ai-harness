"""The one policy `email` reads a mail under (plan M11 decision 13 (2)), shared by
the parser (`reading.parse`) and the prepass, so both read a part's type and
boundary alike (review R8-3): `compat32` that hands header values back as stored
(8-bit bytes as surrogates, which `text.unescape` reads as UTF-8), never as a
`Header` that turns them into replacement characters."""

from email.policy import Compat32


class _Raw(Compat32):
    def header_fetch_parse(self, name: str, value: str) -> str:
        return value


RAW = _Raw()
