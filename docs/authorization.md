# API authorization

All business routes require an access bearer token and an active database user.
Login, refresh, health, and API documentation remain public. Refresh verifies its
own refresh token. Roles and assignments are read from the database on each request.

| Operation | Client | Gestionnaire | Admin |
| --- | --- | --- | --- |
| Read users, accounts, transactions and operation details | Own | Assigned clients | All |
| Create users | Denied | Client role only | Any existing role |
| Update client information | Denied | Assigned clients | Denied |
| Change user status | Denied | Denied | Allowed |
| Create accounts or change account status | Denied | Assigned clients | Denied |
| Deposit, withdraw or transfer | Own accounts | Denied | Denied |
| Read/manage roles and assignments | Denied | Denied | Allowed |

Managers can create clients as explicitly requested for this project. A newly
created client must be assigned by an admin before a manager can access it.
Admin does not automatically inherit client or manager write permissions.
Transfers retain the existing rule that both accounts belong to the same client.

`core/rbac.py` authenticates the user and provides reusable role checks.
`core/authorization.py` provides the `Access` dependency, resource checks, and
scoped list queries. Routes apply these checks before calling controllers.
List filtering occurs in SQL before pagination; optional filters cannot expand scope.
Authentication and authorization use a separate read session so they do not start
transactions on the session used by controller writes.

Missing/invalid authentication returns 401; forbidden roles and blocked users
return 403. Records outside the caller's scope return 404, while lists omit them.

Tests in `tests/test_user_authorization.py` exercise real HTTP routes, token
verification, ORM queries and committed/denied writes using an isolated SQLite
database. They do not validate PostgreSQL-specific locking or concurrent changes
to assignments while a write is in progress. Controller calls outside these HTTP
routes must enforce their caller's authorization separately.
