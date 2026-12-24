from xconn import App
from xconn.app import ExecutionMode

from deskconn.cli_login.api import component as cli_login_component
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
