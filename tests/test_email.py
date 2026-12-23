import pytest
import resend
from xconn._framework.async_ import register_async
from xconn.exception import ApplicationError
from xconn.types import Invocation

from deskconn import router
from deskconn.email import api, delivery
from tests.test_core import RegistrationSession

URI = "com.deskconn.email.send"
IAM = {"caller_authrole": router.ROLE}


async def handler():
    session = RegistrationSession()
    await register_async(session, URI, api.component.procedures[URI])
    return session.handlers[URI]


@pytest.mark.asyncio
async def test_codes_and_invites_are_emailed(monkeypatch):
    sent = []
    monkeypatch.setattr(
        delivery, "send_template_email", lambda to, template, variables: sent.append((to, template, variables))
    )
    send = await handler()

    await send(Invocation(["a@example.com", "123456", "login"], {}, IAM))
    kwargs = {"inviter": "o@example.com", "resource": "laptop", "role": "member"}
    await send(Invocation(["b@example.com", None, "invite"], kwargs, IAM))

    assert sent == [
        ("a@example.com", delivery.EMAIL_TEMPLATE_VERIFICATION_CODE, {"CODE": "123456"}),
        (
            "b@example.com",
            delivery.EMAIL_TEMPLATE_DESKTOP_INVITE,
            {"INVITER": "o@example.com", "DESKTOP_NAME": "laptop", "ROLE": "member"},
        ),
    ]


@pytest.mark.asyncio
async def test_only_the_router_sends_email(monkeypatch):
    monkeypatch.setattr(delivery, "send_template_email", lambda *_: pytest.fail("sent"))
    send = await handler()
    with pytest.raises(ApplicationError) as error:
        await send(Invocation(["a@example.com", "1", "login"], {}, {"caller_authrole": "user:cryptosign"}))
    assert error.value.uri == "wamp.error.not_authorized"


@pytest.mark.asyncio
async def test_codes_need_a_known_purpose_and_a_code(monkeypatch):
    monkeypatch.setattr(delivery, "send_template_email", lambda *_: pytest.fail("sent"))
    send = await handler()
    for args in (["a@example.com", None, "login"], ["a@example.com", "1", "other"]):
        with pytest.raises(ApplicationError) as error:
            await send(Invocation(args, {}, IAM))
        assert error.value.uri == "wamp.error.invalid_argument"


@pytest.mark.asyncio
async def test_a_failed_delivery_is_reported_to_the_router(monkeypatch):
    def fail(*_):
        raise RuntimeError("resend is down")

    monkeypatch.setattr(delivery, "send_template_email", fail)
    send = await handler()
    with pytest.raises(ApplicationError) as error:
        await send(Invocation(["a@example.com", "1", "login"], {}, IAM))
    assert error.value.uri == "com.deskconn.error.email_not_sent"


@pytest.mark.asyncio
async def test_only_debug_mode_keeps_email_from_the_provider(monkeypatch, capsys):
    sent = []
    monkeypatch.setattr(resend.Emails, "send", sent.append)
    send = await handler()

    await send(Invocation(["a@example.com", "123456", "login"], {}, IAM))
    assert sent == [] and "123456" in capsys.readouterr().out

    monkeypatch.setenv("X_DEBUG", "false")
    await send(Invocation(["a@example.com", "123456", "login"], {}, IAM))
    kwargs = {"inviter": "o@example.com", "resource": "laptop", "role": "member"}
    await send(Invocation(["b@example.com", None, "invite"], kwargs, IAM))
    assert [(email["from"], email["to"], email["template"]["id"]) for email in sent] == [
        ("Deskconn <noreply@deskconn.com>", ["a@example.com"], "deskconn-verification-code"),
        ("Deskconn <noreply@deskconn.com>", ["b@example.com"], "deskconn-desktop-invite"),
    ]
