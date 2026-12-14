| Command | Purpose |
| :--- | :--- |
| `uv run alembic init alembic` | Initialize Alembic |
| `uv run alembic revision --autogenerate -m "create users"` | Generate a migration |
| `uv run alembic upgrade head` | Apply pending migrations |
| `uv run alembic downgrade -1` | Revert the last migration |
| `uv run alembic history` | View migration history |
| `uv run alembic current` | View the current database revision |

