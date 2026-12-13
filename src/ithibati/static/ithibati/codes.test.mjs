import assert from "node:assert/strict";
import { test } from "node:test";

import { copyCodes, mountCodes } from "./codes.mjs";

function element(fields = {}) {
  const attributes = {};
  const listeners = {};
  return {
    hidden: true,
    textContent: "",
    dataset: {},
    setAttribute: (name, value) => (attributes[name] = value),
    getAttribute: (name) => attributes[name] ?? null,
    removeAttribute: (name) => delete attributes[name],
    hasAttribute: (name) => name in attributes,
    addEventListener: (type, listener) => (listeners[type] = listener),
    listeners,
    ...fields,
  };
}

// A [data-codes] box: the list, its copy button, and, if asked, Continue and the second way.
function box(codes, { proceed = false } = {}) {
  const items = codes.map((code) => ({ textContent: ` ${code} ` }));
  const press = element({ hidden: false });
  const parts = {
    "[data-copy-codes]": element({ textContent: "Copy codes", dataset: { copied: "Copied" } }),
    "[data-continue]": proceed ? element({ hidden: false }) : null,
    "[data-codes-saved]": proceed ? element({ querySelector: () => press }) : null,
  };
  return {
    querySelectorAll: () => items,
    querySelector: (selector) => parts[selector],
    copy: parts["[data-copy-codes]"],
    proceed: parts["[data-continue]"],
    saved: parts["[data-codes-saved]"],
    press,
  };
}

const clipboard = { writeText: async () => {} };
const refusing = { writeText: async () => Promise.reject(new Error("no")) };

function click(target) {
  const event = { defaultPrevented: false, preventDefault: () => (event.defaultPrevented = true) };
  target.listeners.click?.(event);
  return event;
}

test("the codes go to the clipboard one per line, and the button says so", async () => {
  const written = [];
  const codes = box(["abc", "def"]);
  await copyCodes(codes, { writeText: async (text) => written.push(text) }, () => {});
  assert.deepEqual(written, ["abc\ndef"]);
  assert.equal(codes.copy.textContent, "Copied");
});

test("the button takes its label back after a moment", async () => {
  const codes = box(["abc"]);
  let later;
  await copyCodes(codes, clipboard, (callback) => (later = callback));
  later();
  assert.equal(codes.copy.textContent, "Copy codes");
});

test("a refused clipboard leaves the label as it was", async () => {
  const codes = box(["abc"]);
  await copyCodes(codes, refusing, () => {});
  assert.equal(codes.copy.textContent, "Copy codes");
});

test("the button shows only where a clipboard exists", () => {
  const without = box(["abc"]);
  mountCodes(without, undefined);
  assert.equal(without.copy.hidden, true);
  const present = box(["abc"]);
  mountCodes(present, clipboard);
  assert.equal(present.copy.hidden, false);
  assert.equal(typeof present.copy.listeners.click, "function");
});

test("a second press while it says so still brings the label back", async () => {
  const codes = box(["abc"]);
  const timers = [];
  await copyCodes(codes, clipboard, (callback) => timers.push(callback));
  await copyCodes(codes, clipboard, (callback) => timers.push(callback));
  for (const callback of timers) callback();
  assert.equal(codes.copy.textContent, "Copy codes");
});

test("Continue stays locked until the codes are copied", async () => {
  const codes = box(["abc"], { proceed: true });
  mountCodes(codes, clipboard);
  assert.equal(codes.proceed.getAttribute("aria-disabled"), "true");
  assert.equal(click(codes.proceed).defaultPrevented, true);
  await copyCodes(codes, clipboard, () => {});
  assert.equal(codes.proceed.hasAttribute("aria-disabled"), false);
  assert.equal(click(codes.proceed).defaultPrevented, false);
});

test("the second way unlocks Continue without the clipboard", () => {
  const codes = box(["abc"], { proceed: true });
  mountCodes(codes, clipboard);
  assert.equal(codes.saved.hidden, false);
  click(codes.press);
  assert.equal(codes.proceed.hasAttribute("aria-disabled"), false);
});

test("a refused clipboard unlocks Continue, so nobody is stuck", async () => {
  const codes = box(["abc"], { proceed: true });
  mountCodes(codes, refusing);
  await copyCodes(codes, refusing, () => {});
  assert.equal(codes.proceed.hasAttribute("aria-disabled"), false);
});

test("without a clipboard Continue is never locked", () => {
  const codes = box(["abc"], { proceed: true });
  mountCodes(codes, undefined);
  assert.equal(codes.proceed.hasAttribute("aria-disabled"), false);
  assert.equal(codes.saved.hidden, true);
});
