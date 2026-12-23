import resend

from deskconn import config

EMAIL_FROM = "Deskconn <noreply@deskconn.com>"
# Aliases of the Resend templates defined in deskconn/email/templates.py
EMAIL_TEMPLATE_VERIFICATION_CODE = "deskconn-verification-code"
EMAIL_TEMPLATE_DESKTOP_INVITE = "deskconn-desktop-invite"


def send_user_verification_email(user_email: str, code: str) -> None:
    send_template_email(user_email, EMAIL_TEMPLATE_VERIFICATION_CODE, {"CODE": code})


def send_desktop_invite_email(inviter: str, invitee: str, desktop_name: str, role: str) -> None:
    send_template_email(
        invitee, EMAIL_TEMPLATE_DESKTOP_INVITE, {"INVITER": inviter, "DESKTOP_NAME": desktop_name, "ROLE": role}
    )


def send_template_email(to: str, template: str, variables: dict[str, str | int]) -> None:
    params: resend.Emails.SendParams = {
        "from": EMAIL_FROM,
        "to": [to],
        "template": {"id": template, "variables": variables},
    }

    send_email(params)


def send_email(params: resend.Emails.SendParams) -> None:
    if config.debug():
        print("-------------------------------------")
        print(f"[X_DEBUG] {params['template']['id']} email to {params['to']}: {params['template']['variables']}")
        print("-------------------------------------")
        return
    resend.Emails.send(params)
