# Browser sign-in: protocol

How the share, files, shell and review sites sign in through the web app. This service's side is
`deskconn/sign_in/`. The procedures and table keep the `share` name they started with. The CLI's
login is separate (`deskconn/cli_login/`).

## The flow

The share site is its own origin, so it keeps its own login key. It signs in through the web app,
as OAuth's authorization code with PKCE:

1. It makes a key and a random `verifier`, kept in the tab (sessionStorage), and sends the user to
   the web app's `/share/authorize?challenge=base64url(sha256(verifier))&state=…`.
2. The web app, signed in (signing in first if need be), calls `share.signin.authorize(challenge)`
   and sends the code back to the share site's `/signin#code=…&state=…`: always to its configured
   address, never to one from the link, and in the fragment, which no server sees.
3. The share site checks `state` is its tab's and calls `share.signin.redeem(code, verifier,
   public_key)` (anonymous, as `deskconn-cli`). The service checks the verifier and grants the key
   with the role `user:share` (`io.xconn.iam.principal.grant`; a role key in the router's
   `iam.key_roles`). It isn't a full login: the router never admits a role key to a machine's realm,
   and on `com.deskconn` it may only look up shares, and list and revoke the account's own. So a
   script on the share site, which shows content anyone sent, could at worst see and stop the
   account's shares: it can't make one, or act on its machines. To open a share it joins the
   machine's realm with `share.info`'s guest ticket.

The key never travels in a link, and a code is used once (a wrong verifier uses it up too) within
two minutes, so a link someone else made, or a code sent to another browser, signs nobody in.

The files site (files.deskconn.com, the Files app on a page of its own) signs in the same way,
through the web app's `/files/authorize`, with `share.signin.authorize(challenge, app="files")`.
Its key is granted as "Deskconn Files", with the role `user:files`: on `com.deskconn` it may only
read its account and machine list, and renew or remove itself; the router lets it into the
account's machines (`iam.resources.key_roles`) with that role, where it may only use their files,
as the machine checks too. A code remembers the `app` it was made for, so a share site code never
redeems for a files key.

The shell site (shell.deskconn.com, the Terminal app on a page of its own) does too, through
`/shell/authorize` with `app="shell"`. Its key is granted as "Deskconn Shell", with the role
`user:shell`: the same on `com.deskconn`, and on the account's machines it may only open shells.

The review site (review.deskconn.com, the Text Editor on a page of its own) does too, through
`/review/authorize` with `app="review"`. Its key is granted as "Deskconn Review", with the role
`user:review`: the same on `com.deskconn`, and on the account's machines it may only browse, open and
save files, and read their git status and last committed version; not delete, move, copy or search
them.

## RPCs (realm `com.deskconn`)

Errors are WAMP errors; `io.xconn.error.*` URIs are in `deskconn/sign_in/uris.py`.

| Procedure | Caller | Arguments | Result |
|---|---|---|---|
| `com.deskconn.share.signin.authorize` | `user:cryptosign`, verified | `challenge`; kwarg `app`: `share` (default), `files`, `shell` or `review` | `{code}`, for that site to redeem within two minutes |
| `com.deskconn.share.signin.redeem` | `xconnio:deskconn:app:cli` (anonymous) | `code, verifier, public_key` | `{authid, expires_at}`: the key is now the user's share site key (`user:share`), files site key (`user:files`), shell site key (`user:shell`) or review site key (`user:review`); raises `share_sign_in_invalid` |

A code is kept only as its sha256, in `share.sign_ins`, until it's redeemed. Expired ones are deleted
at the next `signin.authorize`, and an account's with the account (`io.xconn.iam.account.on_delete`,
handled with its [shares](shares.md#accounts-and-machines)).
