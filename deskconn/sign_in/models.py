from sqlalchemy import Text
from sqlalchemy.orm import mapped_column

from deskconn.database.base import Base
from deskconn.database.types import UtcDateTime


class SignIn(Base):
    """A site signing in through the web app: a one-time code, until it's redeemed or
    expires."""

    __tablename__ = "sign_ins"
    __table_args__ = {"schema": "share"}

    code_hash = mapped_column(Text, primary_key=True)
    challenge = mapped_column(Text, nullable=False)
    expires_at = mapped_column(UtcDateTime, nullable=False, index=True)
    email = mapped_column(Text, nullable=False, index=True)
    # The site signing in (helpers.SIGN_IN_APPS): what its key may do.
    app = mapped_column(Text, nullable=False, default="share", server_default="share")
