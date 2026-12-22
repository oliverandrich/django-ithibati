import assert from "node:assert/strict";
import { test } from "node:test";

import {
  addPasskey,
  mountAddPasskey,
  addressLink,
  mountSignIn,
  prefill,
  register,
  signIn,
  takeToken,
} from "./passkeys.mjs";

// The module takes the CSRF header and token from the element, never from a cookie.
globalThis.document = { cookie: "csrftoken=from-cookie", querySelector: () => null };
const CSRF = { csrfHeader: "X-PROJECT-CSRF", csrfToken: "token-1" };

function element(next = "") {
  const message = { textContent: "" };
  return {
    message,
    dataset: {
      ...CSRF,
      optionsUrl: "/auth/authentication/options/",
      verifyUrl: "/auth/authentication/",
      next,
      refused: "refused",
      failed: "failed",
    },
    querySelector: (selector) => (selector === "[data-passkey-message]" ? message : null),
  };
}

function environment({ verify = { status: 200, body: { redirect: "/queue" } }, get } = {}) {
  const requests = [];
  const calls = { get: [], assigned: null };
  return {
    requests,
    calls,
    deps: {
      fetch: async (url, init) => {
        requests.push({ url, init, body: JSON.parse(init.body) });
        const answer = url.includes("options") ? { status: 200, body: { challenge: "c" } } : verify;
        return { ok: answer.status < 400, status: answer.status, json: async () => answer.body };
      },
      credentials: {
        get: get ?? (async (options) => {
          calls.get.push(options);
          return { toJSON: () => ({ id: "credential" }) };
        }),
      },
      PublicKeyCredential: { parseRequestOptionsFromJSON: (json) => ({ parsed: json }) },
      location: { assign: (url) => (calls.assigned = url) },
    },
  };
}

test("a passkey signs in and follows the redirect", async () => {
  const { requests, calls, deps } = environment();
  await signIn(element("/queue"), "optional", new AbortController().signal, deps);
  assert.equal(requests[0].url, "/auth/authentication/options/");
  assert.deepEqual(calls.get[0].publicKey, { parsed: { challenge: "c" } });
  assert.equal(calls.get[0].mediation, "optional");
  assert.deepEqual(requests[1].body, { credential: { id: "credential" }, next: "/queue" });
  for (const { init } of requests) {
    assert.deepEqual(init.headers, { "Content-Type": "application/json", "X-PROJECT-CSRF": "token-1" });
  }
  assert.equal(calls.assigned, "/queue");
});

test("a refused passkey shows a message and stays on the page", async () => {
  const { calls, deps } = environment({ verify: { status: 400, body: { error: "passkey_refused" } } });
  const target = element();
  await signIn(target, "optional", new AbortController().signal, deps);
  assert.equal(target.message.textContent, "refused");
  assert.equal(calls.assigned, null);
});

test("an aborted request ends quietly", async () => {
  const abort = Object.assign(new Error("aborted"), { name: "AbortError" });
  const { requests, deps } = environment({ get: async () => Promise.reject(abort) });
  const target = element();
  await signIn(target, "conditional", new AbortController().signal, deps);
  assert.equal(requests.length, 1, "no verification after an abort");
  assert.equal(target.message.textContent, "");
});

test("an autofill attempt the browser refuses shows nothing, since nobody asked for it", async () => {
  // NotSupportedError: a browser without an authenticator for discoverable credentials.
  for (const name of ["NotAllowedError", "NotSupportedError"]) {
    const refused = Object.assign(new Error("no"), { name });
    const { deps } = environment({ get: async () => Promise.reject(refused) });
    const target = element();
    await signIn(target, "conditional", new AbortController().signal, deps);
    assert.equal(target.message.textContent, "", name);
  }
});

test("a cancelled ceremony asks to try again", async () => {
  const cancelled = Object.assign(new Error("no"), { name: "NotAllowedError" });
  const { deps } = environment({ get: async () => Promise.reject(cancelled) });
  const target = element();
  await signIn(target, "optional", new AbortController().signal, deps);
  assert.equal(target.message.textContent, "failed");
});

function registerElement() {
  const parts = {
    message: { textContent: "" },
    form: { hidden: false },
    registered: { hidden: true },
    codes: { children: [], append(...items) { this.children.push(...items); } },
    next: { href: "/" },
  };
  const selectors = {
    "[data-passkey-message]": parts.message,
    "[data-passkey-form]": parts.form,
    "[data-registered]": parts.registered,
    "[data-recovery-codes]": parts.codes,
    "[data-continue]": parts.next,
  };
  return {
    parts,
    dataset: {
      ...CSRF,
      optionsUrl: "/auth/registration/options/",
      verifyUrl: "/auth/registration/",
      invitationUnknown: "unknown",
      refused: "refused",
      failed: "failed",
    },
    querySelector: (selector) => selectors[selector],
  };
}

function registerEnvironment({ options = { status: 200, body: { challenge: "c" } }, create } = {}) {
  const requests = [];
  return {
    requests,
    deps: {
      fetch: async (url, init) => {
        requests.push({ url, body: JSON.parse(init.body) });
        const answer = url.includes("options")
          ? options
          : { status: 200, body: { recovery_codes: ["aaaa", "bbbb"], redirect: "/queue" } };
        return { ok: answer.status < 400, status: answer.status, json: async () => answer.body };
      },
      credentials: { create: create ?? (async () => ({ toJSON: () => ({ id: "new" }) })) },
      PublicKeyCredential: { parseCreationOptionsFromJSON: (json) => ({ parsed: json }) },
      createItem: (text) => ({ textContent: text }),
    },
  };
}

test("a registration shows the recovery codes and the way on", async () => {
  const { requests, deps } = registerEnvironment();
  const target = registerElement();
  await register(target, "token-1", "ada", deps);
  assert.deepEqual(requests[0].body, { token: "token-1", username: "ada" });
  assert.deepEqual(requests[1].body, { credential: { id: "new" } });
  assert.equal(target.parts.form.hidden, true);
  assert.equal(target.parts.registered.hidden, false);
  assert.deepEqual(target.parts.codes.children.map((item) => item.textContent), ["aaaa", "bbbb"]);
  assert.equal(target.parts.next.href, "/queue");
});

test("an unknown invitation says so", async () => {
  const options = { status: 400, body: { error: "invitation_unknown" } };
  const { requests, deps } = registerEnvironment({ options });
  const target = registerElement();
  await register(target, "token-1", "ada", deps);
  assert.equal(target.parts.message.textContent, "unknown");
  assert.equal(requests.length, 1);
});

test("an invalid username shows the server's messages", async () => {
  const options = { status: 400, body: { error: "username_invalid", messages: ["Taken.", "Too long."] } };
  const { deps } = registerEnvironment({ options });
  const target = registerElement();
  await register(target, "token-1", "ada", deps);
  assert.equal(target.parts.message.textContent, "Taken. Too long.");
});

test("a cancelled ceremony asks to try again", async () => {
  const cancelled = Object.assign(new Error("no"), { name: "NotAllowedError" });
  const { requests, deps } = registerEnvironment({ create: async () => Promise.reject(cancelled) });
  const target = registerElement();
  await register(target, "token-1", "ada", deps);
  assert.equal(target.parts.message.textContent, "failed");
  assert.equal(requests.length, 1);
});

function storage() {
  const items = new Map();
  return {
    getItem: (key) => items.get(key) ?? null,
    setItem: (key, value) => items.set(key, value),
    removeItem: (key) => items.delete(key),
  };
}

test("the token leaves the address bar", () => {
  const replaced = [];
  const token = takeToken({
    location: { hash: "#token-1", pathname: "/invite/", search: "" },
    history: { replaceState: (state, title, url) => replaced.push(url) },
    sessionStorage: storage(),
  });
  assert.equal(token, "token-1");
  assert.deepEqual(replaced, ["/invite/"]);
});

test("the token survives a second mount after the address bar lost it", () => {
  const sessionStorage = storage();
  const history = { replaceState: () => {} };
  takeToken({ location: { hash: "#token-1", pathname: "/invite/", search: "" }, history, sessionStorage });
  const again = takeToken({ location: { hash: "", pathname: "/invite/", search: "" }, history, sessionStorage });
  assert.equal(again, "token-1");
});

function mountable(withAutofillField) {
  const button = { disabled: false, addEventListener: (type, press) => (button.press = press) };
  return {
    button,
    dataset: { ...CSRF, optionsUrl: "/o/", verifyUrl: "/v/", next: "", refused: "r", failed: "f" },
    querySelector: (selector) => {
      if (selector === "[data-passkey-button]") return button;
      if (selector === 'input[autocomplete~="webauthn"]') return withAutofillField ? {} : null;
      return { textContent: "" };
    },
  };
}

test("autofill starts only where a field and the browser offer it", async () => {
  const fetched = [];
  globalThis.fetch = async (url) => {
    fetched.push(url);
    return new Promise(() => {}); // the ceremony never finishes in this test
  };
  const isConditionalMediationAvailable = async () => true;
  // Node has a navigator of its own, whose property only has a getter.
  Object.defineProperty(globalThis, "navigator", { value: { credentials: {} }, configurable: true });
  globalThis.window = { location: {} };
  // Some browsers offer autofill but lack the parser; an attempt would show an unasked message.
  globalThis.PublicKeyCredential = { isConditionalMediationAvailable };
  await mountSignIn(mountable(true));
  assert.deepEqual(fetched, [], "no autofill request without the parser");
  globalThis.PublicKeyCredential = { isConditionalMediationAvailable, parseRequestOptionsFromJSON: (json) => json };
  await mountSignIn(mountable(false));
  assert.deepEqual(fetched, [], "no autofill request without a field");
  await mountSignIn(mountable(true));
  assert.deepEqual(fetched, ["/o/"]);
});

// Mounts a sign-in form in a browser that answers `available` and a server that answers `fetch`.
async function mounted(t, { fetch = () => new Promise(() => {}), available = async () => true, ...rest } = {}) {
  t.mock.timers.enable({ apis: ["setTimeout"] });
  Object.defineProperty(globalThis, "navigator", {
    value: { credentials: { get: () => new Promise(() => {}) } },
    configurable: true,
  });
  globalThis.window = { location: {} };
  globalThis.PublicKeyCredential =
    rest.api === null
      ? undefined
      : { isConditionalMediationAvailable: available, parseRequestOptionsFromJSON: (json) => json };
  globalThis.fetch = fetch;
  const target = mountable(rest.field ?? true);
  mountSignIn(target);
  await settled();
  return target.button;
}

const settled = () => new Promise((resolve) => setImmediate(resolve));

test("the button waits for the autofill options, so their challenge cannot replace its own", async (t) => {
  let answer;
  const button = await mounted(t, { fetch: () => new Promise((resolve) => (answer = resolve)) });
  assert.equal(button.disabled, true, "while the options are on their way");
  answer({ ok: true, json: async () => ({ challenge: "c" }) });
  await settled();
  assert.equal(button.disabled, false, "once they arrived");
});

test("the button works once the autofill options failed", async (t) => {
  const button = await mounted(t, { fetch: async () => { throw new TypeError("Failed to fetch"); } });
  assert.equal(button.disabled, false);
});

test("the button waits three seconds at most", async (t) => {
  const server = await mounted(t);
  t.mock.timers.tick(2999);
  assert.equal(server.disabled, true);
  t.mock.timers.tick(1);
  assert.equal(server.disabled, false, "for the server");
  t.mock.timers.reset();
  const browser = await mounted(t, { available: () => new Promise(() => {}) });
  assert.equal(browser.disabled, true);
  t.mock.timers.tick(3000);
  assert.equal(browser.disabled, false, "for the browser's answer about autofill");
});

test("the button works at once without autofill", async (t) => {
  const refuses = async () => { throw new Error("no"); };
  for (const options of [{ field: false }, { api: null }, { available: async () => false }, { available: refuses }]) {
    assert.equal((await mounted(t, options)).disabled, false);
    t.mock.timers.reset();
  }
});

test("a late answer about autofill leaves the pressed button's attempt alone", async (t) => {
  let answer;
  const signals = [];
  const fetch = async () => ({ ok: true, json: async () => ({ challenge: "c" }) });
  const button = await mounted(t, { fetch, available: () => new Promise((resolve) => (answer = resolve)) });
  navigator.credentials.get = ({ signal }) => (signals.push(signal), new Promise(() => {}));
  t.mock.timers.tick(3000);
  button.press();
  await settled();
  answer(true);
  await settled();
  assert.equal(signals.length, 1, "no autofill attempt");
  assert.equal(signals[0].aborted, false);
});

function addEnvironment({ options = { status: 200, body: { challenge: "c" } }, create } = {}) {
  const requests = [];
  const calls = { assigned: null };
  return {
    requests,
    calls,
    deps: {
      fetch: async (url, init) => {
        requests.push({ url, body: JSON.parse(init.body) });
        const answer = url.includes("options") ? options : { status: 200, body: { redirect: "/account/passkeys/" } };
        return { ok: answer.status < 400, status: answer.status, json: async () => answer.body };
      },
      credentials: { create: create ?? (async () => ({ toJSON: () => ({ id: "another" }) })) },
      PublicKeyCredential: { parseCreationOptionsFromJSON: (json) => ({ parsed: json }) },
      location: { assign: (url) => (calls.assigned = url) },
    },
  };
}

test("an added passkey reloads the list", async () => {
  const { requests, calls, deps } = addEnvironment();
  await addPasskey(element(), deps);
  assert.deepEqual(requests[1].body, { credential: { id: "another" } });
  assert.equal(calls.assigned, "/account/passkeys/");
});

test("a missing confirmation leads to the confirm page", async () => {
  const options = { status: 403, body: { error: "confirmation_required", redirect: "/account/confirm/?next=/x" } };
  const { requests, calls, deps } = addEnvironment({ options });
  await addPasskey(element(), deps);
  assert.equal(calls.assigned, "/account/confirm/?next=/x");
  assert.equal(requests.length, 1);
});

test("a cancelled ceremony when adding asks to try again", async () => {
  const cancelled = Object.assign(new Error("no"), { name: "NotAllowedError" });
  const { calls, deps } = addEnvironment({ create: async () => Promise.reject(cancelled) });
  const target = element();
  await addPasskey(target, deps);
  assert.equal(target.message.textContent, "failed");
  assert.equal(calls.assigned, null);
});

test("a confirmation that ran out during the ceremony leads to the confirm page", async () => {
  const requests = [];
  const calls = { assigned: null };
  const deps = {
    fetch: async (url, init) => {
      requests.push(url);
      const answer = url.includes("options")
        ? { status: 200, body: { challenge: "c" } }
        : { status: 403, body: { error: "confirmation_required", redirect: "/account/confirm/?next=/y" } };
      return { ok: answer.status < 400, status: answer.status, json: async () => answer.body };
    },
    credentials: { create: async () => ({ toJSON: () => ({ id: "another" }) }) },
    PublicKeyCredential: { parseCreationOptionsFromJSON: (json) => json },
    location: { assign: (url) => (calls.assigned = url) },
  };
  await addPasskey(element(), deps);
  assert.equal(calls.assigned, "/account/confirm/?next=/y");
});

function prefillElement() {
  const field = { value: "", readOnly: false };
  return {
    field,
    dataset: { ...CSRF, invitationUrl: "/auth/invitation/" },
    querySelector: (selector) => (selector === "#username" ? field : undefined),
  };
}

function answering(status, body) {
  const requests = [];
  const fetch = async (url, init) => {
    requests.push({ url, body: JSON.parse(init.body) });
    return { ok: status < 400, status, json: async () => body };
  };
  return { requests, deps: { fetch } };
}

test("an invitation bound to an address fills the field and locks it", async () => {
  const { requests, deps } = answering(200, { identifier: "ada@example.org" });
  const target = prefillElement();
  await prefill(target, "token-1", deps);
  assert.deepEqual(requests, [{ url: "/auth/invitation/", body: { token: "token-1" } }]);
  assert.equal(target.field.value, "ada@example.org");
  assert.equal(target.field.readOnly, true);
});

test("an open or unknown invitation leaves the field to the invitee", async () => {
  for (const [status, body] of [[200, { identifier: "" }], [400, { error: "invitation_unknown" }]]) {
    const target = prefillElement();
    await prefill(target, "token-1", answering(status, body).deps);
    assert.equal(target.field.value, "");
    assert.equal(target.field.readOnly, false);
  }
});

function addressWindow(hash, sessionStorage = storage()) {
  return {
    location: { hash, pathname: "/account/address/confirm/", search: "" },
    history: { replaceState: () => {} },
    sessionStorage,
  };
}

function addressElement({ done = false, signedIn = true } = {}) {
  const form = { elements: { token: { value: "" } } };
  return {
    form,
    dataset: done ? { done: "" } : {},
    querySelector: (selector) => (selector === "#address-confirm" && signedIn ? form : null),
  };
}

test("the link's token goes into the form that confirms it", () => {
  const target = addressElement();
  addressLink(target, addressWindow("#token-1"));
  assert.equal(target.form.elements.token.value, "token-1");
});

test("signed out, the tab keeps the token for the return; a result forgets it", () => {
  const sessionStorage = storage();
  addressLink(addressElement({ signedIn: false }), addressWindow("#token-1", sessionStorage));
  assert.equal(sessionStorage.getItem("ithibati.address"), "token-1");
  const back = addressElement();
  addressLink(back, addressWindow("", sessionStorage));
  assert.equal(back.form.elements.token.value, "token-1");
  addressLink(addressElement({ done: true }), addressWindow("", sessionStorage));
  assert.equal(sessionStorage.getItem("ithibati.address"), null);
});

test("every ceremony sends the element's CSRF header and token", async () => {
  const headers = [];
  const fetch = async (url, init) => {
    headers.push(init.headers);
    return { ok: false, status: 400, json: async () => ({}) };
  };
  const deps = { fetch, location: { assign: () => {} } };
  await register(registerElement(), "token-1", "ada", deps);
  await addPasskey(element(), deps);
  await prefill(prefillElement(), "token-1", deps);
  assert.equal(headers.length, 3);
  for (const sent of headers) {
    assert.deepEqual(sent, { "Content-Type": "application/json", "X-PROJECT-CSRF": "token-1" });
  }
});

test("other failures of an autofill attempt still show the message", async () => {
  const mismatch = Object.assign(new Error("no"), { name: "SecurityError" });
  const { deps } = environment({ get: async () => Promise.reject(mismatch) });
  const target = element();
  await signIn(target, "conditional", new AbortController().signal, deps);
  assert.equal(target.message.textContent, "failed");
});

test("mounting twice adds one listener, so a project may mount the elements itself", () => {
  const listeners = [];
  const button = { addEventListener: (type, listener) => listeners.push(type) };
  const target = { querySelector: () => button, dataset: {} };
  mountAddPasskey(target);
  mountAddPasskey(target);
  assert.deepEqual(listeners, ["click"]);
});

// No connection, and an HTML page where JSON was expected, such as Django's CSRF refusal.
const BROKEN = {
  offline: async () => { throw new TypeError("Failed to fetch"); },
  html: async () => ({ ok: true, json: async () => JSON.parse("<html>") }),
};

// Answers the options as usual and breaks the request that sends the credential.
const brokenAtTheEnd = (working, broken) => (url, init) =>
  url.includes("options") ? working(url, init) : broken();

test("a request that fails after a press shows a message", async () => {
  for (const [name, broken] of Object.entries(BROKEN)) {
    const signing = environment().deps;
    const registering = registerEnvironment().deps;
    for (const fetch of [broken, null]) {
      const target = element();
      await signIn(target, "optional", null, { ...signing, fetch: fetch ?? brokenAtTheEnd(signing.fetch, broken) });
      assert.equal(target.message.textContent, "failed", `signIn ${name}`);

      const form = registerElement();
      const deps = { ...registering, fetch: fetch ?? brokenAtTheEnd(registering.fetch, broken) };
      await register(form, "token-1", "ada", deps);
      assert.equal(form.parts.message.textContent, "failed", `register ${name}`);

      const adding = element();
      await addPasskey(adding, deps);
      assert.equal(adding.message.textContent, "failed", `addPasskey ${name}`);
    }
  }
});

test("autofill stays silent when its options do not arrive, since nobody pressed anything", async () => {
  const target = element();
  await signIn(target, "conditional", null, { ...environment().deps, fetch: BROKEN.offline });
  assert.equal(target.message.textContent, "");
});

test("a press in a browser without the passkey API shows a message", async () => {
  const PublicKeyCredential = undefined;
  const target = element();
  await signIn(target, "optional", null, { ...environment().deps, PublicKeyCredential });
  assert.equal(target.message.textContent, "failed");
  const deps = { ...registerEnvironment().deps, PublicKeyCredential };
  const form = registerElement();
  await register(form, "token-1", "ada", deps);
  assert.equal(form.parts.message.textContent, "failed");
  const adding = element();
  await addPasskey(adding, deps);
  assert.equal(adding.message.textContent, "failed");
});
