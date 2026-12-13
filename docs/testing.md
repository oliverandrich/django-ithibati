# Testing

`ithibati.testing` helps a project's tests.
A test signs in without a browser and without a real authenticator.

## A confirmed sign-in

```python
from ithibati.testing import sign_in_confirmed


def test_the_payout_page(self):
    sign_in_confirmed(self.client, user)
    response = self.client.get("/payout/")
```

`sign_in_confirmed(client, user)` signs a test client in with a fresh confirmation.
Views with `confirmation_required` then let it through.

## Passkeys

`enrol(user)` stores a passkey for `user`.
It returns the `SoftAuthenticator` that holds the passkey's key.
`SoftAuthenticator` answers `create()` and `get()` as a browser's `navigator.credentials` does:

```python
from ithibati.testing import enrol

authenticator = enrol(user)
options = self.client.post("/auth/authentication/options/").json()
credential = authenticator.get(options)
```

The relying party defaults to `ITHIBATI["ORIGIN"]`.

## model_bakery

model_bakery fills a required `USERNAME_FIELD` with random text, without running its validators.
A model that keeps both identifier fields nullable, as in [Chosen at setup](getting-started.md#chosen-at-setup), gets none.
Pass the identifier then, such as `baker.make(User, username="ada")`.
