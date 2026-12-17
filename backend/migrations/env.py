from alembic import context

from app import models  # noqa: F401  (registers tables)
from app.db import Base, engine


def run(connection):
    context.configure(connection=connection, target_metadata=Base.metadata, render_as_batch=True)
    with context.begin_transaction():
        context.run_migrations()


given = context.config.attributes.get("connection")
if given is not None:
    run(given)
else:  # `alembic ...` from the command line
    with engine.connect() as connection:
        run(connection)
        connection.commit()
