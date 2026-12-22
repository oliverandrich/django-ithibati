// The browser half of the passkey ceremonies. The page's markup names the endpoints and the
// messages in data attributes; this module holds no text of its own.

// The element carries the CSRF header and token from the {% csrf_attributes %} tag, so the
// project's CSRF settings need no counterpart here.
async function postJson(fetch, dataset, url, body) {
  try {
    const response = await fetch(url, {
      method: "POST",
      credentials: "same-origin",
      headers: { "Content-Type": "application/json", [dataset.csrfHeader]: dataset.csrfToken },
      body: JSON.stringify(body),
    });
    return { ok: response.ok, data: await response.json() };
  } catch {
    // No connection, or a page instead of JSON, such as a CSRF refusal or the sign-in page.
    return { ok: false, failed: true, data: {} };
  }
}

// The server refused the passkey, or no answer of the server arrived.
const refusal = (answer, dataset) => (answer.failed ? dataset.failed : dataset.refused);

const browser = () => ({
  fetch: globalThis.fetch.bind(globalThis),
  credentials: navigator.credentials,
  PublicKeyCredential: globalThis.PublicKeyCredential,
  location: window.location,
});

// Errors of an autofill attempt that report no failure of the person's sign-in.
const REFUSALS = new Set(["NotAllowedError", "NotSupportedError"]);

// One sign-in attempt. mediation is "conditional" for autofill and "optional" for the button.
// deps.answered, if any, runs once the request for the options has ended, whatever came of it.
export async function signIn(element, mediation, signal, deps = browser()) {
  const { dataset } = element;
  const message = element.querySelector("[data-passkey-message]");
  const options = await postJson(deps.fetch, dataset, dataset.optionsUrl, {});
  deps.answered?.();
  if (!options.ok) {
    // Autofill starts with the page, before the person pressed anything.
    if (mediation !== "conditional") message.textContent = dataset.failed;
    return;
  }
  let credential;
  try {
    // An older browser lacks the parser; that ends in the message as well.
    const publicKey = deps.PublicKeyCredential.parseRequestOptionsFromJSON(options.data);
    credential = await deps.credentials.get({ publicKey, mediation, signal });
  } catch (error) {
    // A new attempt aborts the pending one; that is not a failure. Neither is an autofill
    // attempt the browser refuses before the person picked anything, or cannot offer at all.
    const unasked = mediation === "conditional" && REFUSALS.has(error.name);
    if (error.name !== "AbortError" && !unasked) message.textContent = dataset.failed;
    return;
  }
  const result = await postJson(deps.fetch, dataset, dataset.verifyUrl, {
    credential: credential.toJSON(),
    next: dataset.next,
  });
  if (result.ok) deps.location.assign(result.data.redirect);
  else message.textContent = refusal(result, dataset);
}

const pending = new WeakMap(); // element → AbortController of its open request

// Elements already mounted. A project may mount them too, so every mount checks here first.
const mounted = new WeakSet();

function firstMount(element) {
  if (mounted.has(element)) return false;
  mounted.add(element);
  return true;
}

function start(element, mediation, answered) {
  pending.get(element)?.abort();
  const controller = new AbortController();
  pending.set(element, controller);
  signIn(element, mediation, controller.signal, { ...browser(), answered });
}

// How long the button waits for the autofill options before it works without them.
const READY_MS = 3000;

async function offersAutofill(element) {
  // Autofill needs a field that offers passkeys; a confirmation page has none.
  const field = element.querySelector('input[autocomplete~="webauthn"]');
  const api = globalThis.PublicKeyCredential;
  if (!field || !api?.parseRequestOptionsFromJSON) return false;
  try {
    return Boolean(await api.isConditionalMediationAvailable?.());
  } catch {
    return false;
  }
}

// Offers passkeys in the username field's autofill and on the button.
export async function mountSignIn(element) {
  if (!firstMount(element)) return;
  const button = element.querySelector("[data-passkey-button]");
  button.addEventListener("click", () => start(element, "optional"));
  const ready = () => (button.disabled = false);
  // The session holds one challenge. Autofill options that reach the server after the button's
  // would replace its challenge, so the button stays disabled until they have an answer.
  button.disabled = true;
  setTimeout(ready, READY_MS);
  // A press after the timeout may have started an attempt meanwhile; autofill would abort it.
  if ((await offersAutofill(element)) && !pending.has(element)) start(element, "conditional", ready);
  else ready();
}

export function unmountSignIn(element) {
  pending.get(element)?.abort();
  pending.delete(element);
}

const TOKEN_KEY = "ithibati.invitation";
const ADDRESS_KEY = "ithibati.address";

// Reads a link's token from the URL fragment and removes it from the address bar, so it ends
// up neither in the history nor in a bookmark. The tab's sessionStorage keeps it under `key`
// for a second mount of the page, which finds the fragment gone, such as after a sign-in.
export function takeToken({ location, history, sessionStorage } = window, key = TOKEN_KEY) {
  const token = location.hash.slice(1);
  if (!token) return sessionStorage.getItem(key) ?? "";
  sessionStorage.setItem(key, token);
  history.replaceState(null, "", location.pathname + location.search);
  return token;
}

const browserRegistration = () => ({
  ...browser(),
  createItem: (text) => Object.assign(document.createElement("li"), { textContent: text }),
});

// Creates the account with a new passkey, then shows its recovery codes once.
export async function register(element, token, username, deps = browserRegistration()) {
  const { dataset } = element;
  const message = element.querySelector("[data-passkey-message]");
  message.textContent = "";
  const options = await postJson(deps.fetch, dataset, dataset.optionsUrl, { token, username });
  if (!options.ok) {
    if (options.failed) message.textContent = dataset.failed;
    else if (options.data.error === "username_invalid") message.textContent = options.data.messages.join(" ");
    else message.textContent = dataset.invitationUnknown;
    return;
  }
  let credential;
  try {
    // An older browser lacks the parser; that ends in the message as well.
    const publicKey = deps.PublicKeyCredential.parseCreationOptionsFromJSON(options.data);
    credential = await deps.credentials.create({ publicKey });
  } catch {
    message.textContent = dataset.failed;
    return;
  }
  const result = await postJson(deps.fetch, dataset, dataset.verifyUrl, { credential: credential.toJSON() });
  if (!result.ok) {
    message.textContent = result.data.error === "invitation_unknown" ? dataset.invitationUnknown : refusal(result, dataset);
    return;
  }
  element.querySelector("[data-recovery-codes]").append(...result.data.recovery_codes.map(deps.createItem));
  element.querySelector("[data-continue]").href = result.data.redirect;
  element.querySelector("[data-passkey-form]").hidden = true;
  element.querySelector("[data-registered]").hidden = false;
}

// An invitation bound to an address shows it; the server refuses any other.
export async function prefill(element, token, deps = browser()) {
  if (!token) return;
  const answer = await postJson(deps.fetch, element.dataset, element.dataset.invitationUrl, { token });
  if (!answer.ok || !answer.data.identifier) return;
  const field = element.querySelector("#username");
  field.value = answer.data.identifier;
  field.readOnly = true;
}

export function mountRegister(element) {
  if (!firstMount(element)) return;
  const token = takeToken();
  // A failed lookup leaves the field open; the server still refuses another address.
  prefill(element, token);
  element.querySelector("[data-passkey-form]").addEventListener("submit", (event) => {
    event.preventDefault();
    register(element, token, event.target.elements.username.value);
  });
}

// Adds a passkey to the signed-in account. Without a recent confirmation the server names
// the confirm page, which leads back here.
export async function addPasskey(element, deps = browser()) {
  const { dataset } = element;
  const message = element.querySelector("[data-passkey-message]");
  message.textContent = "";
  const options = await postJson(deps.fetch, dataset, dataset.optionsUrl, {});
  if (!options.ok) {
    if (options.data.redirect) deps.location.assign(options.data.redirect);
    else message.textContent = dataset.failed;
    return;
  }
  let credential;
  try {
    // An older browser lacks the parser; that ends in the message as well.
    const publicKey = deps.PublicKeyCredential.parseCreationOptionsFromJSON(options.data);
    credential = await deps.credentials.create({ publicKey });
  } catch {
    message.textContent = dataset.failed;
    return;
  }
  const result = await postJson(deps.fetch, dataset, dataset.verifyUrl, { credential: credential.toJSON() });
  // The confirmation may run out while the browser's dialog is open; its redirect leads back.
  if (result.ok || result.data.redirect) deps.location.assign(result.data.redirect);
  else message.textContent = refusal(result, dataset);
}

// The address link's page: keeps the token through a sign-in and puts it into the form that
// confirms it. A result of the server ends the link in this tab.
export function addressLink(element, win = window) {
  const token = takeToken(win, ADDRESS_KEY);
  if ("done" in element.dataset) {
    win.sessionStorage.removeItem(ADDRESS_KEY);
    return;
  }
  const form = element.querySelector("#address-confirm");
  if (form) form.elements.token.value = token;
}

export function mountAddPasskey(element) {
  if (!firstMount(element)) return;
  element.querySelector("[data-passkey-button]").addEventListener("click", () => addPasskey(element));
}
