"""The router for tests: a session to register procedures on, and its accounts, machines, roles and keys."""

import uuid

import pytest
from xconn.exception import ApplicationError
from xconn.requests import RegisterRequest

from deskconn import router

MACHINE = "machine-1"


class RegistrationSession:
    def __init__(self):
        self.handlers = {}

    def register(self, uri, handler):
        return RegisterRequest(uri, handler, session=self)

    async def _execute_register(self, request):
        self.handlers[request.procedure] = request.handler


class FakeRouter:
    """The router's accounts, machines, roles and keys, as its procedures answer them."""

    def __init__(self):
        self.accounts, self.machines, self.roles, self.keys, self.grants = {}, {}, {}, {}, []

    def account(self, email, name="Owner", verified=True):
        account = router.Account(id=uuid.uuid4(), email=email, name=name, verified=verified)
        self.accounts[email] = account
        return account

    def machine(self, owner, authid=MACHINE, role="owner"):
        machine = router.Machine(
            id=uuid.uuid4(), authid=authid, name="laptop", public_key="ab" * 32, realm=f"realm-{uuid.uuid4()}"
        )
        self.machines[machine.id] = machine
        self.roles[(machine.id, owner.email)] = role
        return machine

    def install(self, monkeypatch):
        async def account(_, email):
            return self.accounts.get(email.lower())

        async def machine(_, *, id=None, authid=None):
            return next((m for m in self.machines.values() if m.id == id or m.authid == authid), None)

        async def role(_, machine_id, email):
            return self.roles.get((machine_id, email.lower()))

        async def keys(_, email):
            return self.keys.get(email.lower(), [])

        async def grant(_, email, public_key, name, role=None):
            self.grants.append((email, public_key, name, role))
            return self.granted

        for name, fake in (("account", account), ("machine", machine), ("role", role), ("keys", keys)):
            monkeypatch.setattr(router, name, fake)
        monkeypatch.setattr(router, "grant", grant)
        self.granted = router.Key(email="", public_key="", expires_at=None, role=None)


async def raises(uri, call):
    with pytest.raises(ApplicationError) as error:
        await call
    assert error.value.uri == uri
