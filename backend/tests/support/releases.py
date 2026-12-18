"""Revisions of published releases, for tests that judge a migration against the
release it was written after (the `contract_of` of every widening check of M9b, M10
and M11 names 1.0.0's head). `alembic/RELEASED` moves with each release; these do not."""

V1_0_0 = "9e4b6d2f8a17"  # the head at 1.0.0
V1_1_0 = "f9d5b3a7c1e4"  # the head at 1.1.0 (the setup wizard's migration)
