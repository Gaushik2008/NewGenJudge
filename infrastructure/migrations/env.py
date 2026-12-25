from alembic import context

import ngj.models  # noqa: F401  registers every table on Base.metadata
from ngj.shared.db import Base, make_engine

target_metadata = Base.metadata


def run() -> None:
    with make_engine().connect() as connection:
        # render_as_batch lets SQLite alter tables; it is a no-op on PostgreSQL.
        context.configure(connection=connection, target_metadata=target_metadata, render_as_batch=True)
        with context.begin_transaction():
            context.run_migrations()


run()
