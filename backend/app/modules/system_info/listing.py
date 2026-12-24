"""What `/admin/system` shows of the settings (plan Schlusspaket decision 15, invariant
S6): a fixed list by group. A secret, a file, an address that may carry credentials is
at most "set"; `ORIGIN` shows only scheme, host and port of an address; `PLACE` whether the
directory is there for this process (review RM-4). `READERS` names the settings another
service reads (the worker, the backup service, the migration, the role `convert`): the
API answers no value for them, only where they are set (review RM-1); the rest the API
reads. Every field of `Settings` is either shown here or exempt with its reason
(`tests/test_system_info.py`); the frontend words each shown name
(`locales/<lang>/system.json`, `features/admin/system/System.test.tsx` reads this
file)."""

from enum import StrEnum


class Show(StrEnum):
    VALUE = "value"
    SET_ONLY = "set_only"
    ORIGIN = "origin"
    PLACE = "place"


class Reader(StrEnum):
    API = "api"
    WORKER = "worker"
    BACKUP = "backup"
    CONVERT = "convert"
    MIGRATE = "migrate"


V, S, ORIG, P = Show.VALUE, Show.SET_ONLY, Show.ORIGIN, Show.PLACE

# (group key, names in the order shown); the frontend words `system.groups.<key>`.
_LIST: list[tuple[str, list[tuple[str, Show]]]] = [
    (
        "general",
        [
            ("HERD_PUBLIC_URL", ORIG),
            ("HERD_ENVIRONMENT", V),
            ("HERD_ROLE", V),
            ("HERD_COOKIE_SECURE", V),
            ("HERD_SESSION_TTL_HOURS", V),
            ("HERD_SESSION_IDLE_HOURS", V),
            ("HERD_DEMO_ENABLED", V),
            ("HERD_SETUP_ENABLED", V),
        ],
    ),
    (
        "security",
        [
            ("HERD_SECRET_KEY", S),
            ("HERD_SECRET_KEY_PREVIOUS", S),
            ("HERD_INTERNAL_TOKEN", S),
            ("HERD_INTERNAL_TOKEN_PREVIOUS", S),
            ("HERD_CLAMAV_ADDRESS", S),
            ("HERD_LOGIN_RATE_LIMIT_PER_MINUTE", V),
            ("HERD_LOGIN_IP_RATE_LIMIT_PER_MINUTE", V),
            ("HERD_WRITE_RATE_PER_MINUTE", V),
            ("HERD_UPLOAD_RATE_PER_MINUTE", V),
            ("HERD_OIDC_ALLOWED_HOSTS", V),
            ("HERD_OIDC_RATE_PER_MINUTE", V),
        ],
    ),
    (
        "limits",
        [
            ("HERD_ATTACHMENT_MAX_BYTES", V),
            ("HERD_IMPORT_MAX_BYTES", V),
            ("HERD_MAX_BODY_BYTES", V),
            ("HERD_DIFF_MAX_LINES", V),
        ],
    ),
    (
        "storage",
        [
            ("HERD_STORAGE", V),
            ("HERD_S3_ENDPOINT", ORIG),
            ("HERD_S3_REGION", V),
            ("HERD_S3_BUCKET", V),
            ("HERD_S3_PREFIX", V),
            ("HERD_S3_ACCESS_KEY_ID", S),
            ("HERD_S3_SECRET_ACCESS_KEY", S),
            ("HERD_CONVERT_MAX_BYTES", V),
            ("HERD_CONVERT_CPU_SECONDS", V),
            ("HERD_CONVERT_DOCLING", V),
            ("HERD_CONVERT_DOCLING_SECONDS", V),
            ("HERD_CONVERT_DOCLING_MEMORY_MB", V),
            ("HERD_CONVERT_DOCLING_MAX_BYTES", V),
            ("HERD_CONVERT_OCR", V),
        ],
    ),
    (
        "backup",
        [
            ("HERD_BACKUP_DIR", P),
            ("HERD_BACKUP_SCHEDULE", V),
            ("HERD_BACKUP_KEEP_DAILY", V),
            ("HERD_BACKUP_KEEP_WEEKLY", V),
            ("HERD_BACKUP_KEEP_MONTHLY", V),
            ("HERD_BACKUP_OFFSITE_REPOSITORY", S),
            ("HERD_BACKUP_OFFSITE_PASSWORD", S),
            ("HERD_BACKUP_ALERT_AFTER_HOURS", V),
            ("HERD_BACKUP_UPLOAD_MAX_BYTES", V),
        ],
    ),
    (
        "database",
        [
            ("HERD_DATABASE_SSLMODE", V),
            ("HERD_DATABASE_SSLROOTCERT", S),
            ("HERD_MIGRATE_DATABASE_URL", S),
            ("HERD_MIGRATE_DATABASE_PASSWORD", S),
            ("HERD_DATABASE_RUNTIME_ROLE", S),
        ],
    ),
    (
        "ai",
        [
            ("HERD_AI_EGRESS_PROXY", S),
            ("HERD_RUN_CONCURRENCY", V),
            ("HERD_AI_PERSONAL_AGENTS_MAX", V),
            ("HERD_AI_AUTOMATIONS_MAX", V),
            ("HERD_AI_APPROVAL_HOURS", V),
            ("HERD_MODEL_DIR", V),
            ("HERD_INDEX_BATCH", V),
        ],
    ),
    (
        "mcp",
        [
            ("HERD_MCP_RATE_PER_MINUTE", V),
            ("HERD_MCP_ALLOWED_HOSTS", V),
            ("HERD_MCP_CATALOG_DIR", S),
            ("HERD_MCP_MAX_CALLS_PER_RUN", V),
        ],
    ),
    (
        "calendar",
        [
            ("HERD_CALENDAR_IMPORT_MAX_BYTES", V),
            ("HERD_CALENDAR_ALLOWED_HOSTS", V),
            ("HERD_CALENDAR_SUBSCRIPTION_MINUTES", V),
            ("HERD_CALENDAR_SYNC_MINUTES", V),
        ],
    ),
    (
        "mail",
        [
            ("HERD_MAIL_ALLOWED_HOSTS", V),
            ("HERD_MAIL_MAX_BYTES", V),
            ("HERD_MAIL_TEXT_FETCH_BYTES", V),
            ("HERD_MAIL_SEND_PER_DAY", V),
            ("HERD_MAIL_POLL_MINUTES", V),
            ("HERD_MAIL_MAX_READS_PER_RUN", V),
            ("HERD_MAIL_MAX_SENDS_PER_RUN", V),
        ],
    ),
    ("drive", [("HERD_DRIVE_READ_MAX_BYTES", V), ("HERD_DRIVE_MAX_READS_PER_RUN", V)]),
]

# Who reads a setting the API process does not (in role `all` the one process is the
# worker and runs the migrations too); the shipped stacks give the backup's plan
# (schedule, retention) to the API as well, so it shows them.
_W, _B, _M, _C = Reader.WORKER, Reader.BACKUP, Reader.MIGRATE, Reader.CONVERT
READERS: dict[str, Reader] = {
    "HERD_BACKUP_OFFSITE_REPOSITORY": _B,
    "HERD_BACKUP_OFFSITE_PASSWORD": _B,
    "HERD_BACKUP_ALERT_AFTER_HOURS": _W,
    "HERD_MIGRATE_DATABASE_URL": _M,
    "HERD_MIGRATE_DATABASE_PASSWORD": _M,
    "HERD_DATABASE_RUNTIME_ROLE": _M,
    "HERD_RUN_CONCURRENCY": _W,
    "HERD_AI_APPROVAL_HOURS": _W,
    "HERD_MCP_MAX_CALLS_PER_RUN": _W,
    "HERD_CALENDAR_SUBSCRIPTION_MINUTES": _W,
    "HERD_CALENDAR_SYNC_MINUTES": _W,
    "HERD_MAIL_POLL_MINUTES": _W,
    "HERD_MAIL_MAX_READS_PER_RUN": _W,
    "HERD_MAIL_MAX_SENDS_PER_RUN": _W,
    "HERD_DRIVE_MAX_READS_PER_RUN": _W,
    "HERD_CONVERT_MAX_BYTES": _W,
    "HERD_CONVERT_CPU_SECONDS": _W,
    "HERD_CONVERT_DOCLING_SECONDS": _C,
    "HERD_CONVERT_DOCLING_MEMORY_MB": _C,
    "HERD_CONVERT_DOCLING_MAX_BYTES": _C,
    "HERD_CONVERT_OCR": _C,
    "HERD_INDEX_BATCH": _W,
}

GROUPS: list[tuple[str, list[str]]] = [(key, [n for n, _ in items]) for key, items in _LIST]
SHOWN: dict[str, Show] = {name: show for _, items in _LIST for name, show in items}

_FILE = "a file holding a secret; its value shows as set or unset"
_TUNING = "fine-tuning of a process, without meaning for the administration"
_PORT = "a port inside the container"
EXEMPT: dict[str, str] = {
    "HERD_SECRET_KEY_FILE": _FILE,
    "HERD_INTERNAL_TOKEN_FILE": _FILE,
    "HERD_INTERNAL_TOKEN_PREVIOUS_FILE": _FILE,
    "HERD_BOOTSTRAP_ADMIN_PASSWORD_FILE": _FILE,
    "HERD_S3_SECRET_ACCESS_KEY_FILE": _FILE,
    "HERD_MIGRATE_DATABASE_PASSWORD_FILE": _FILE,
    "HERD_DATABASE_PASSWORD_FILE": _FILE,
    "HERD_DATABASE_PASSWORD": "the database's access; while the app runs it is set",
    "HERD_DATABASE_URL": "often holds a user and a password; always set while the app runs",
    "HERD_TEST_DATABASE_URL": "tests only",
    "HERD_PUBLIC_PORT": _PORT,
    "HERD_INTERNAL_PORT": _PORT,
    "HERD_COLLAB_PORT": _PORT,
    "HERD_COLLAB_API_URL": "an internal address between processes",
    "HERD_COLLAB_SCRIPT": "a path inside the image",
    "HERD_STATIC_DIR": "a path inside the image",
    "HERD_CONVERT_DOCLING_PYTHON": "a path inside the image of the role convert",
    "HERD_DATA_DIR": "a path inside the container; HERD_STORAGE says where files go",
    "HERD_SESSION_COOKIE_NAME": "a technical name without effect for people",
    "HERD_FORWARDED_ALLOW_IPS": "network addresses of the proxy; tells the network layout",
    "HERD_PASSWORD_HASH_CONCURRENCY": _TUNING,
    "HERD_PASSWORD_HASH_QUEUE": _TUNING,
    "HERD_BODY_READ_TIMEOUT_SECONDS": _TUNING,
    "HERD_BODY_TOTAL_TIMEOUT_SECONDS": _TUNING,
    "HERD_LIVE_MAX_LAG_SECONDS": _TUNING,
    "HERD_WORKER_HANDLER_TIMEOUT_SECONDS": _TUNING,
    "HERD_AI_CHECK_TIMEOUT_SECONDS": _TUNING,
    "HERD_RUN_LEASE_SECONDS": _TUNING,
    "HERD_MAIL_PARSE_CPU_SECONDS": _TUNING,
    "HERD_CALENDAR_PARSE_CPU_SECONDS": _TUNING,
    "HERD_BOOTSTRAP_ADMIN_EMAIL": "acts only at the very first start",
    "HERD_BOOTSTRAP_ADMIN_PASSWORD": "a secret acting only at the very first start",
    "HERD_BOOTSTRAP_ORG_NAME": "acts only at the very first start",
    "HERD_LOG_FORMAT": "concerns the operator's logs only",
    "HERD_LOG_LEVEL": "concerns the operator's logs only",
}


def env_name(field: str) -> str:
    return f"HERD_{field.upper()}"


def field_name(name: str) -> str:
    return name.removeprefix("HERD_").lower()
