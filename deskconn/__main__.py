"""Starts the service: python -m deskconn"""

import resend
from xconn.framework import ClientConfig, connect

from deskconn import config
from deskconn.database.session import session_maker


def run():
    config.load()
    # Fail now rather than on the first call that needs them.
    session_maker()
    if not config.debug():
        resend.api_key = config.required("RESEND_API_KEY")
    connect(
        "deskconn.app:app",
        ClientConfig(
            url=config.required("ROUTER_URL"),
            realm="com.deskconn",
            authid=config.required("DESKCONN_ACCOUNT_AUTHID"),
            authmethod="cryptosign",
            private_key=config.required("DESKCONN_ACCOUNT_PRIVATE_KEY"),
            serializer="msgpack",
        ),
    )


if __name__ == "__main__":
    run()
