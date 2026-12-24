from xconn import App
from xconn.app import ExecutionMode

from deskconn import config
from deskconn.cli_login.api import component as cli_login_component
from deskconn.database.session import session_maker
from deskconn.email.api import component as email_component
from deskconn.share.api import component as share_component
from deskconn.sign_in.api import component as sign_in_component


app = App()
app.set_execution_mode(ExecutionMode.ASYNC)


app.include_component(cli_login_component)
app.include_component(email_component)
app.include_component(share_component)
app.include_component(sign_in_component)
app.set_schema_procedure("com.deskconn.account.schema.get")


def run():
    import resend
    from xconn.framework import ClientConfig, connect

    config.load()
    # Fail now rather than on the first call that needs them.
    session_maker()
    if not config.debug():
        resend.api_key = config.required("RESEND_API_KEY")
    connect(
        "main:app",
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
