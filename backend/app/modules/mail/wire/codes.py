"""Library errors as fixed codes (plan M11 decision 14, I9). `imaplib` and `smtplib`
put the server's words into their errors; nothing here reads them. What the counting
socket saw (`CountingSocket.failure`: a timeout, a cut, too many bytes) wins over what
the library made of it."""

import imaplib
import smtplib
import ssl

from app.core.egress import EgressBlocked
from app.core.egress_tcp import TcpTimeout, TcpUnreachable
from app.modules.mail.provider import (
    AUTH_FAILED,
    BLOCKED,
    PROTOCOL,
    TIMEOUT,
    TLS,
    UNREACHABLE,
    MailFailed,
    NotAuthorized,
    Part,
)
from app.modules.mail.wire.bounded import CountingSocket


def code_of(exc: BaseException) -> str:
    match exc:
        case MailFailed():
            return exc.code
        case EgressBlocked():
            return BLOCKED
        case TcpTimeout() | TimeoutError():
            return TIMEOUT
        case TcpUnreachable():
            return UNREACHABLE
        case ssl.SSLError() | ssl.CertificateError():
            return TLS
        case smtplib.SMTPAuthenticationError():
            return AUTH_FAILED
        case imaplib.IMAP4.error() | smtplib.SMTPException():
            return PROTOCOL
        case ConnectionError() | OSError():
            return UNREACHABLE
    return PROTOCOL


def translated(exc: BaseException, counting: CountingSocket | None, part: Part) -> MailFailed:
    """`exc` as a `MailFailed` of `part` (a new object, never the library's error)."""
    if counting is not None and counting.failure is not None:
        return MailFailed(counting.failure, part=part)
    code = code_of(exc)
    if isinstance(exc, MailFailed):
        failure = exc.fresh()
        failure.part = failure.part or part
        return failure
    if code == AUTH_FAILED:
        return NotAuthorized(part=part)
    return MailFailed(code, part=part)
