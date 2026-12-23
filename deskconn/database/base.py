from sqlalchemy import MetaData
from sqlalchemy.orm import declarative_base

DESKCONN_SCHEMA = "deskconn"

metadata = MetaData(schema=DESKCONN_SCHEMA)
Base = declarative_base(metadata=metadata)
