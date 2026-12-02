from logging.config import fileConfig

from alembic import context

from app import models  # noqa: F401  (precisa importar os modelos pro Alembic enxergar)
from app.database import Base, engine

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# metadata dos modelos, usada pelo Alembic pra comparar com o banco
target_metadata = Base.metadata


def run_migrations_offline():
    context.configure(
        url=str(engine.url),
        target_metadata=target_metadata,
        literal_binds=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online():
    # uso o mesmo engine do app (SQLite rooms.db)
    with engine.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            render_as_batch=True,  # o SQLite não aceita alguns ALTER TABLE, então usa batch
        )
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
