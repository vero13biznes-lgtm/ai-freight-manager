# Database Connection
from prisma import Prisma
from prisma.errors import PrismaError
import structlog

logger = structlog.get_logger()

db = Prisma(auto_register=True)


async def connect_db() -> None:
    """Connect to database."""
    try:
        await db.connect()
        logger.info("database_connected")
    except PrismaError as e:
        logger.error("database_connection_failed", error=str(e))
        raise


async def disconnect_db() -> None:
    """Disconnect from database."""
    try:
        await db.disconnect()
        logger.info("database_disconnected")
    except PrismaError as e:
        logger.error("database_disconnect_failed", error=str(e))