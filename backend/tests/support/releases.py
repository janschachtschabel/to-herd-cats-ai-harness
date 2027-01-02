"""Revisions of published releases, for tests that judge a migration against the
release it was written after (the `contract_of` of every widening check of M9b, M10
and M11 names 1.0.0's head). `alembic/RELEASED` moves with each release; these do not."""

V1_0_0 = "9e4b6d2f8a17"  # the head at 1.0.0
V1_1_0 = "f9d5b3a7c1e4"  # the head at 1.1.0 (the setup wizard's migration)
V1_2_0 = "a4c6e8b0d2f7"  # the head at 1.2.0 (people's profiles and a space's files page)
V1_3_0 = V1_2_0  # 1.3.0 brings no migration
V1_4_0 = "a7c1e5d9f3b8"  # the head at 1.4.0 (what a chat had read, with its question)
V1_5_0 = "d4b8f2a6c1e3"  # the head at 1.5.0 (what was forbidden in 1.4.0 stays so)
V1_6_0 = "b7d2f4a8c6e1"  # the head at 1.6.0 (who forbade page writes forbids files)
V1_7_0 = "f6c1b8d3e9a2"  # the head at 1.7.0 (who changed a watched page stands on its entry)
