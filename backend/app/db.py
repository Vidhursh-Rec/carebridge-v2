from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

from app.config import DATABASE_URL

# prepare_threshold=None: Supabase's pooler (transaction mode) can't use prepared statements.
pool = ConnectionPool(
    DATABASE_URL,
    min_size=1,
    max_size=5,
    kwargs={"row_factory": dict_row, "prepare_threshold": None},
    # Supabase's pooler drops idle connections; test each one before use so jobs don't crash on a dead one.
    check=ConnectionPool.check_connection,
    max_idle=240,
    open=False,
)


def get_conn():
    """FastAPI dependency. Commits when the request finishes without error."""
    with pool.connection() as conn:
        yield conn
