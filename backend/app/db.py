from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import NullPool

from .config import get_settings

_s = get_settings()
if _s.serverless:
    # Each request may run on a fresh machine, so hold no connections of our own: the
    # database's pooler does the pooling. Prepared statements break behind that pooler.
    engine = create_engine(_s.database_url, poolclass=NullPool, connect_args={"prepare_threshold": None})
else:
    engine = create_engine(_s.database_url, pool_pre_ping=True)
SessionLocal = sessionmaker(engine, expire_on_commit=False)


def get_db():
    """One session per request. Services commit; an error rolls back."""
    with SessionLocal() as db:
        yield db
