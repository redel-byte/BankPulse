# Authentication and user tests

Run from the project root:

```powershell
uv sync --group dev
uv run pytest -q
```

Validation result: **106 tests passed**. Ruff checks and formatting also passed.

## What was written

| File | Purpose |
| --- | --- |
| `conftest.py` | Shared user factory, password hash, seeded roles/users/assignments, test database, HTTP client, token headers, and expired tokens. |
| `fakes/fake_user_repository.py` | Uses the existing fake to return users by email or ID without a database; formatting and documentation were added. |
| `unit/test_auth.py` | Successful login, incorrect credentials, blocked users, successful refresh, and missing/blocked users during refresh. |
| `unit/test_user.py` | User schema validation, safe response serialization, password hashing before saving, unknown roles, and missing-user controller errors. |
| `api/test_auth_api.py` | Actual HTTP login and refresh, usable access tokens, input validation, missing/invalid/expired credentials, token types, and access after blocking or deleting a user. |
| `api/test_user_api.py` | Creation, retrieval, listing, pagination, partial updates, blocking/unblocking, role permissions, assignment scope, duplicate emails, rollback, validation, and hidden password fields. |
| `integration/test_user_repository.py` | SQLAlchemy lookups, ordering, persistence, default status, email uniqueness, role foreign keys, transaction rollback, and repository flush without commit. |

Parametrized tests run the same behavior with several inputs. Each input counts
as one test case.

## Isolation and scope

Tests set their own database URL, JWT secret, and temporary log directory before
importing the application. Each database test gets a new in-memory SQLite
database with foreign keys enabled. API fixtures override both `get_db` and
`get_auth_db`, retaining separate authentication and business sessions. Overrides
and temporary resources are cleaned up afterward. The development database is
not used.

Authentication tests exercise the application's real password and token helpers.
Unit authentication tests use the fake repository; controller unit tests use
`MagicMock` for repository calls. API and repository tests use real SQLAlchemy
sessions.

Permissions reflect the current implementation: administrators and managers can
create users, managers can create only clients, and only managers can edit the
profiles of their assigned clients. Administrators change user status. Confirm
these rules against the intended product requirements before changing them.

SQLite tests do not validate PostgreSQL migrations, PostgreSQL-specific behavior,
row locking, or concurrent transactions. No production code was changed.

An optional `pytest-cov` run failed inside SQLAlchemy's compiled cache-key code
with `TypeError: 'InternalTraversal' object is not callable`. No coverage
percentage is claimed. The standard test run passes without coverage enabled.
