# Templates and styling

## The pages

Every page extends `BASE_TEMPLATE` and fills its blocks `title` and `content`.
Each page includes `ithibati/_assets.html`, which loads `ithibati/ithibati.css` and `ithibati/ithibati.mjs`.
The base template therefore needs nothing else.
The pages use only `ithibati-*` classes, so they leave the project's styles alone.

## Custom properties

The stylesheet reads custom properties. Set them on `:root` or on `.ithibati`:

```css
:root {
  --ithibati-accent: #0a7d55;
  --ithibati-radius: 0;
  --ithibati-font: "Inter", sans-serif;
}
```

| Property | Use |
| --- | --- |
| `--ithibati-font` | The pages' font |
| `--ithibati-mono` | The font of recovery codes |
| `--ithibati-text` | Text |
| `--ithibati-muted` | Hints and secondary text |
| `--ithibati-background` | Fields and the page |
| `--ithibati-surface` | Boxes, such as the list of recovery codes |
| `--ithibati-border` | Borders |
| `--ithibati-accent` | Buttons, links and focus rings |
| `--ithibati-on-accent` | Text on the accent |
| `--ithibati-danger` | Errors and delete buttons |
| `--ithibati-radius` | Corner radius |
| `--ithibati-gap` | Space between the parts of a page |

Every rule sits in `:where()`, so any selector of the project wins over it.

## Dark mode

The colours use `light-dark()` and follow the page's `color-scheme`.
A page without one stays light.
With `<meta name="color-scheme" content="light dark">` the pages turn dark with the system.
ithibati sets no colour scheme itself.

## The templates

Every page receives `base_template`, the value of `BASE_TEMPLATE`, and extends it.
It fills the blocks `title` and `content`.
The rest of its context:

| Template | Page | Context |
| --- | --- | --- |
| [`ithibati/login.html`](https://github.com/oliverandrich/django-ithibati/blob/main/src/ithibati/templates/ithibati/login.html) | `ithibati:login` | `next`; `field`: the identifier field's `label`, `type` and `autocomplete` |
| [`ithibati/invite.html`](https://github.com/oliverandrich/django-ithibati/blob/main/src/ithibati/templates/ithibati/invite.html) | `ithibati:invite` | `field`, as on the sign-in page |
| [`ithibati/recover.html`](https://github.com/oliverandrich/django-ithibati/blob/main/src/ithibati/templates/ithibati/recover.html) | `ithibati:recover` | `form`, `next`; after the last code: `recovery_codes`, `continue_url` |
| [`ithibati/confirm.html`](https://github.com/oliverandrich/django-ithibati/blob/main/src/ithibati/templates/ithibati/confirm.html) | `ithibati:confirm` | `form`, `next`; after the last code: `recovery_codes`, `continue_url` |
| [`ithibati/passkeys.html`](https://github.com/oliverandrich/django-ithibati/blob/main/src/ithibati/templates/ithibati/passkeys.html) | `ithibati:passkeys` | `passkeys`, the account's passkeys; `error` |
| [`ithibati/recovery_codes.html`](https://github.com/oliverandrich/django-ithibati/blob/main/src/ithibati/templates/ithibati/recovery_codes.html) | `ithibati:recovery_codes` | `remaining`, the unused codes; after a new set: `recovery_codes` |
| [`ithibati/invitations.html`](https://github.com/oliverandrich/django-ithibati/blob/main/src/ithibati/templates/ithibati/invitations.html) | `ithibati:invitations` | `form`, `pending`; after an invitation: `sent_to`, or `link` and `failed_to` |
| [`ithibati/address.html`](https://github.com/oliverandrich/django-ithibati/blob/main/src/ithibati/templates/ithibati/address.html) | `ithibati:address` | `pending`, the open request; after a refusal: `error`, `value` |
| [`ithibati/address_confirm.html`](https://github.com/oliverandrich/django-ithibati/blob/main/src/ithibati/templates/ithibati/address_confirm.html) | `ithibati:address_confirm` | `pending`; after a press: `changed` and `told`, or `error` |

The pages include these partials:

| Template | Use |
| --- | --- |
| [`ithibati/_assets.html`](https://github.com/oliverandrich/django-ithibati/blob/main/src/ithibati/templates/ithibati/_assets.html) | Loads `ithibati.css` and `ithibati.mjs` |
| [`ithibati/_codes.html`](https://github.com/oliverandrich/django-ithibati/blob/main/src/ithibati/templates/ithibati/_codes.html) | A list of `recovery_codes` with its copy button; with `continue_url` also Continue |
| [`ithibati/_new_codes.html`](https://github.com/oliverandrich/django-ithibati/blob/main/src/ithibati/templates/ithibati/_new_codes.html) | The heading and text above a new set of codes, then `_codes.html` |

The mails are listed in [Addresses and mail](mail.md#templates).

## Templates of your own

Override any template of the list above under `templates/ithibati/`.
Put it in an app listed before `ithibati`, or in a `DIRS` directory.
A template of your own may leave out `ithibati/_assets.html` and load the scripts itself.
It then keeps the data attributes the scripts look for; see [JavaScript and CSRF](javascript.md).

## Recovery codes

Every list of recovery codes renders through `ithibati/_codes.html`.
It shows a copy button where the browser offers a clipboard.
After new codes, it also renders Continue, locked until the codes are copied.
"I saved them another way" unlocks Continue without the clipboard.
Without a clipboard, or without JavaScript, nothing locks.

A list of your own keeps the attributes of `_codes.html`: `data-codes`, `data-copy-codes`, `data-continue` and `data-codes-saved`.
`mountCodes()` from `ithibati/codes.mjs` mounts it.

## Translations

ithibati ships English and German.
Django's `LocaleMiddleware` picks the language, as for the rest of the project.
