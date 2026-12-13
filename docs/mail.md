# Addresses and mail

## Accounts named by their address

A user model whose `USERNAME_FIELD` is an `EmailField` names accounts by their address.
[The user model](getting-started.md#the-user-model) shows such a model.
The sign-in field and the invitation form then ask for an address.
Django's `EmailField` accepts a quoted local part, such as `"eve@other.example"@example.org`.
Such an address reads as another domain.
ithibati's `AddressValidator` refuses it in invitations, registrations and address changes.
The admin and `full_clean()` check only the model's validators.
List `AddressValidator` on the model's `EmailField` to refuse it there as well.

An invitation binds an address and goes out by mail.
The invite page asks for the bound address and locks the field.
One address holds one open invitation at a time.

## Changing the address

`/account/address/` mails a link to the new address.
Only the same account's press on the linked page writes the new address.
The old address holds until then, and it gets a notice afterwards.
A new request replaces an earlier one.
Sign-in uses passkeys without an identifier, so passkeys and sessions stay as they are.

## Mail settings

Django's mail settings deliver the mails, from `DEFAULT_FROM_EMAIL`.
The deploy check `ithibati.E001` refuses a backend that keeps mail on the machine, such as the console backend.
It also refuses the default sender `webmaster@localhost`.
Like Django's `mail.E001`, it runs with `check --deploy` only, so test runs with the locmem backend pass.
In `DEBUG` the check stays silent, so the console backend works in development.

A mail that does not go out keeps its invitation, and the page shows the link instead.
A failed address mail stores nothing, so an earlier request keeps working.

## Templates

Each mail has three templates in `ithibati/email/`: `<name>_subject.txt`, `<name>.txt` and `<name>.html`.

| Mail and its templates | Sent | Context |
| --- | --- | --- |
| `invitation`: [`invitation_subject.txt`](https://github.com/oliverandrich/django-ithibati/blob/main/src/ithibati/templates/ithibati/email/invitation_subject.txt), [`invitation.txt`](https://github.com/oliverandrich/django-ithibati/blob/main/src/ithibati/templates/ithibati/email/invitation.txt), [`invitation.html`](https://github.com/oliverandrich/django-ithibati/blob/main/src/ithibati/templates/ithibati/email/invitation.html) | To the address an invitation binds | `link`, `invitation`, `inviter` |
| `address_link`: [`address_link_subject.txt`](https://github.com/oliverandrich/django-ithibati/blob/main/src/ithibati/templates/ithibati/email/address_link_subject.txt), [`address_link.txt`](https://github.com/oliverandrich/django-ithibati/blob/main/src/ithibati/templates/ithibati/email/address_link.txt), [`address_link.html`](https://github.com/oliverandrich/django-ithibati/blob/main/src/ithibati/templates/ithibati/email/address_link.html) | To a new address, with the link that confirms it | `link`, `address` |
| `address_notice`: [`address_notice_subject.txt`](https://github.com/oliverandrich/django-ithibati/blob/main/src/ithibati/templates/ithibati/email/address_notice_subject.txt), [`address_notice.txt`](https://github.com/oliverandrich/django-ithibati/blob/main/src/ithibati/templates/ithibati/email/address_notice.txt), [`address_notice.html`](https://github.com/oliverandrich/django-ithibati/blob/main/src/ithibati/templates/ithibati/email/address_notice.html) | To the old address, once the new one holds | `address`, the new one |

Override any of them under the same path.
A plain-text template turns autoescaping off; the HTML one keeps it.
Every template receives `site_name`, the value of `RP_NAME`.

## The frame

Every HTML mail extends [`ithibati/email/base.html`](https://github.com/oliverandrich/django-ithibati/blob/main/src/ithibati/templates/ithibati/email/base.html), with the blocks `header`, `content` and `footer`.
Override that one template to give every mail your frame:

```django
{% extends "ithibati/email/base.html" %}
{% block header %}<img src="https://example.com/logo.png" alt="Example" width="120">{% endblock %}
```

The invitation also has a block `intro` for its first sentence.

## MJML

ithibati depends on no MJML package.
With [django-mjml](https://github.com/liminspace/django-mjml), a project's `base.html` can wrap the blocks in MJML.
An untested sketch:

```django
{% load mjml %}
{% mjml %}
<mjml>
  <mj-body>
    <mj-section>
      <mj-column>
        <mj-text>{% block header %}{{ site_name }}{% endblock %}</mj-text>
        <mj-text>{% block content %}{% endblock %}</mj-text>
        <mj-text>{% block footer %}{% endblock %}</mj-text>
      </mj-column>
    </mj-section>
  </mj-body>
</mjml>
{% endmjml %}
```
