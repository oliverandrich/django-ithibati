# JavaScript and CSRF

ithibati's pages load their script themselves, so a project has nothing to set up.
It works on plain pages and on pages that htmx or Turbo swap in, and with every CSRF setting.
The rest of this page matters for templates of your own.

## In templates of your own

Load the script with `ithibati/_assets.html` and keep the data attributes of ithibati's template.
`{% csrf_attributes %}` renders the CSRF header and token onto the element:

```django
{% load ithibati %}
{% include "ithibati/_assets.html" %}
<div data-passkey-sign-in {% csrf_attributes %} data-options-url="..." ...>
```

These attributes mark the elements:

| Attribute | Function | Element |
| --- | --- | --- |
| `data-passkey-sign-in` | `mountSignIn` | The sign-in form, with autofill and a button |
| `data-passkey-register` | `mountRegister` | The registration form of an invitation |
| `data-passkey-add` | `mountAddPasskey` | The button that adds a passkey |
| `data-address-link` | `addressLink` | The confirmation of a new address |

A list of recovery codes carries `data-codes`; see [Recovery codes](templates.md#recovery-codes).

## Mounting

`ithibati.mjs` mounts the elements of a page.
A `MutationObserver` mounts elements that arrive later and unmounts elements that leave.
It watches the DOM, not a library's events, so htmx and Turbo need no setup.

A project may also call the mount functions of `passkeys.mjs` itself.
They mount each element once, so a second call changes nothing.
`mountCodes` from `codes.mjs` keeps no record, so call it once per element.

An element that leaves the page aborts its pending autofill request.
The browser holds one passkey request per page and refuses a second while the first is open.

## Autofill

The sign-in page asks the browser for conditional mediation.
The browser then offers the site's passkeys in the field's autofill.
A person picks one there and is signed in, without typing a name first.
The server's options name no account, so they reveal none; the browser offers the passkeys it holds.

A browser without conditional mediation, or without a passkey for the site, shows no error.
Nothing failed in that case, and the button still works.
The button is disabled until the script runs and the request for the autofill options has an answer.
Both ask for a challenge, and the session holds one, so the later request would end the earlier one.
Without an answer, the button works after three seconds.
A press on the button that gets no answer from the server shows a message.
The button starts the same ceremony at once, for browsers without autofill and for other devices.

## CSRF

The script reads no cookie and no meta tag, only the attributes of `{% csrf_attributes %}`.
The tag follows `CSRF_HEADER_NAME`.
It works with `CSRF_USE_SESSIONS` and with `CSRF_COOKIE_HTTPONLY`, where a script cannot read the cookie.
`login()` rotates the token, so one fixed in the page goes stale; this one arrives with its element.

## Tokens in links

Invitation and address links carry their token after `#`.
No request carries the fragment, so no access log, proxy or `Referer` header records the token.
`passkeys.mjs` reads it from the address and posts it.
It then removes the fragment from the address bar, so the token stays out of history and bookmarks.

Opening a link spends nothing.
An invitation is spent by a finished registration, an address change by a press on Confirm.
A mail scanner that opens the link therefore spends neither.

The tab's `sessionStorage` keeps the token, since the address bar no longer has it.
A reload finds it there, and so does the address link after a sign-in.
Another tab or a closed browser loses it, and the link has to be opened again.

## The modules

The modules are native ES modules without a build step.
A project needs no node, no bundler and no npm package to use them.
`ithibati/_assets.html` loads `ithibati.mjs`, which imports the others.

| Module | Holds |
| --- | --- |
| [`ithibati/ithibati.mjs`](https://github.com/oliverandrich/django-ithibati/blob/main/src/ithibati/static/ithibati/ithibati.mjs) | The entry: it mounts every element above |
| [`ithibati/passkeys.mjs`](https://github.com/oliverandrich/django-ithibati/blob/main/src/ithibati/static/ithibati/passkeys.mjs) | The passkey ceremonies and the address link |
| [`ithibati/codes.mjs`](https://github.com/oliverandrich/django-ithibati/blob/main/src/ithibati/static/ithibati/codes.mjs) | The copy button of the recovery codes and the lock on Continue |

The `.mjs` extension marks a file as an ES module for node as well.
The tests import the same files in node's test runner, without a `package.json`.
Browsers go by the `Content-Type`; Python's `mimetypes` serves `.mjs` as `text/javascript`.

The scripts hold no text and no URL of their own.
The templates put messages and endpoints into data attributes.
Translations and URL names therefore stay in Django, and a template of your own may change them.
