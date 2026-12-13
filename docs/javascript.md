# JavaScript and CSRF

## Mounting

`ithibati/ithibati.mjs` mounts the passkey elements of a page.
A `MutationObserver` mounts elements that arrive later and unmounts elements that leave.
Content that htmx, Turbo or a similar library swaps in works without setup.
An element that leaves the page aborts its pending autofill request.

`ithibati/passkeys.mjs` holds the ceremonies.
Its mount functions mount each element once, so a project may call them as well:

| Attribute | Function | Element |
| --- | --- | --- |
| `data-passkey-sign-in` | `mountSignIn` | The sign-in form, with autofill and a button |
| `data-passkey-register` | `mountRegister` | The registration form of an invitation |
| `data-passkey-add` | `mountAddPasskey` | The button that adds a passkey |
| `data-address-link` | `addressLink` | The confirmation of a new address |

The modules are native ES modules without a build step.

## Autofill

The sign-in page asks the browser for conditional mediation.
The browser then offers the site's passkeys in the field's autofill.
A browser without it, or without a passkey for the site, shows no error.
The button starts the same ceremony at once.

## CSRF

The script reads no cookie and no meta tag.
The pages render the header and token onto the passkey elements with `{% csrf_attributes %}`:

```django
{% load ithibati %}
<div data-passkey-sign-in {% csrf_attributes %} data-options-url="..." ...>
```

The tag follows `CSRF_HEADER_NAME`.
It works with `CSRF_USE_SESSIONS` and with `CSRF_COOKIE_HTTPONLY`.
A template of your own carries the tag on the same elements.

## Tokens in links

Invitation and address links carry their token after `#`.
No request carries the fragment, so no access log or `Referer` header records the token.
`passkeys.mjs` reads it from the address and posts it.
The address link keeps its token in `sessionStorage` while the account signs in.
