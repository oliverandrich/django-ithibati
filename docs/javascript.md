# JavaScript and CSRF

## The modules

The modules are native ES modules without a build step.
A project needs no node, no bundler and no npm package to use them.
`ithibati/_assets.html` loads `ithibati.mjs`, which imports the others.

| Module | Holds |
| --- | --- |
| [`ithibati/ithibati.mjs`](https://github.com/oliverandrich/django-ithibati/blob/main/src/ithibati/static/ithibati/ithibati.mjs) | The entry: it mounts every element below |
| [`ithibati/passkeys.mjs`](https://github.com/oliverandrich/django-ithibati/blob/main/src/ithibati/static/ithibati/passkeys.mjs) | The passkey ceremonies and the address link |
| [`ithibati/codes.mjs`](https://github.com/oliverandrich/django-ithibati/blob/main/src/ithibati/static/ithibati/codes.mjs) | The copy button of the recovery codes and the lock on Continue |

The `.mjs` extension marks a file as an ES module for node as well.
The tests import the same files in node's test runner, without a `package.json`.
Browsers go by the `Content-Type`; Python's `mimetypes` serves `.mjs` as `text/javascript`.

The scripts hold no text and no URL of their own.
The templates put messages and endpoints into data attributes.
Translations and URL names therefore stay in Django, and a template of your own may change them.

## Mounting

`ithibati/ithibati.mjs` mounts the passkey elements of a page.
A `MutationObserver` mounts elements that arrive later and unmounts elements that leave.

A page that htmx or Turbo swaps in fires no `DOMContentLoaded`.
A script that waits for that event leaves a swapped-in sign-in form without function.
The observer watches the DOM, not a library's events, so it needs no setup for any of them.

An element that leaves the page aborts its pending autofill request.
The browser holds one passkey request per page and refuses a second while the first is open.
A request of a form that left would block the sign-in of the next page.

`ithibati/passkeys.mjs` holds the ceremonies.
Its mount functions mount each element once, so a project may call them as well.
A second mount would add a second listener and a second request.

| Attribute | Function | Element |
| --- | --- | --- |
| `data-passkey-sign-in` | `mountSignIn` | The sign-in form, with autofill and a button |
| `data-passkey-register` | `mountRegister` | The registration form of an invitation |
| `data-passkey-add` | `mountAddPasskey` | The button that adds a passkey |
| `data-address-link` | `addressLink` | The confirmation of a new address |

`mountCodes` from `codes.mjs` mounts a list of recovery codes, marked `data-codes`.
It keeps no record, so call it once per element; `ithibati.mjs` does.

## Autofill

The sign-in page asks the browser for conditional mediation.
The browser then offers the site's passkeys in the field's autofill.
A person picks one there and is signed in, without typing a name first.
The server's options name no account, so they reveal none; the browser offers the passkeys it holds.

A browser without conditional mediation, or without a passkey for the site, shows no error.
Nothing failed in that case, and the button still works.
A press on the button that gets no answer from the server shows a message.
The button starts the same ceremony at once, for browsers without autofill and for other devices.

## CSRF

The script reads no cookie and no meta tag.
The pages render the header and token onto the passkey elements with `{% csrf_attributes %}`.

A script that reads the cookie fails with `CSRF_COOKIE_HTTPONLY` or `CSRF_USE_SESSIONS`.
A meta tag would require a line in the project's base template.
A token fixed in the page also goes stale when `login()` rotates it and the page stays.
The attribute arrives with its element, so the token is as fresh as the element:

```django
{% load ithibati %}
<div data-passkey-sign-in {% csrf_attributes %} data-options-url="..." ...>
```

The tag follows `CSRF_HEADER_NAME`.
It works with `CSRF_USE_SESSIONS` and with `CSRF_COOKIE_HTTPONLY`.
A template of your own carries the tag on the same elements.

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
