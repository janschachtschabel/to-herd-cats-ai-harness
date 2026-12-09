"""The codes a mail's reading or writing names (plan M11 Task 8): what a reader left
out or could not read, never text of the mail (I1, I9)."""

UNREADABLE = "mail.unreadable"  # the parser gave up; only the head was read
TOO_COSTLY = "mail.too_costly"  # the prepass refused, or the child ran out of its limits
TOO_LARGE = "mail.too_large"  # beyond `HERD_MAIL_MAX_BYTES` (or an attachment's cap)
PART_LIMIT = "mail.part_limit"  # parts, attachments or nesting beyond the walk's caps
HEADER_LIMIT = "mail.header_limit"  # header fields beyond their count or length
CHARSET_UNKNOWN = "mail.charset_unknown"  # read with replacement characters
ADDRESS_UNSUPPORTED = "mail.address_unsupported"  # a local part not ASCII, a domain IDNA refuses
HEADER_INVALID = "mail.header_invalid"  # an address or header that does not read
ATTACHMENT_MISSING = "mail.attachment_not_found"  # no attachment of that index

CODES = frozenset(
    {
        UNREADABLE,
        TOO_COSTLY,
        TOO_LARGE,
        PART_LIMIT,
        HEADER_LIMIT,
        CHARSET_UNKNOWN,
        ADDRESS_UNSUPPORTED,
        HEADER_INVALID,
        ATTACHMENT_MISSING,
    }
)


class TooCostly(Exception):
    """The prepass refuses a mail before the parser sees it (`code` in `CODES`)."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code
