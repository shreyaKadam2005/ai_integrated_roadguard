
from pathlib import Path

from sqlalchemy import create_engine, URL
from sqlalchemy.orm import declarative_base, sessionmaker

from app.config import settings

# TiDB SSL certificate
CA_CERT_PATH = Path(__file__).resolve().parents[1] / "certs" / "ca.pem"

DATABASE_URL = URL.create(
    drivername="mysql+pymysql",
    username=settings.MYSQL_USER,
    password=settings.MYSQL_PASSWORD,
    host=settings.MYSQL_HOST,
    port=settings.MYSQL_PORT,
    database=settings.MYSQL_DATABASE
)

engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True,
    echo=False,
    connect_args={
        "ssl": {
            "ca": str(CA_CERT_PATH)
        }
    }
)

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)

Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
