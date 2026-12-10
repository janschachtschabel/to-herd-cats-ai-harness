"""The mail wire (plan M11 Tasks 9a to 9c): IMAP and SMTP through `imaplib` and
`smtplib`, the only package that imports them (`tests/test_mail_imports.py`), on
sockets the guarded TCP egress dialled (`core/egress_tcp.py`), counted
(`bounded.py`), in the wire's own threads (`pool.py`)."""
