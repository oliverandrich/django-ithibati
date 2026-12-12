import assert from "node:assert/strict";
import { test } from "node:test";

import { copyCodes, mountCopyCodes } from "./codes.mjs";

function button(codes) {
  const items = codes.map((code) => ({ textContent: ` ${code} ` }));
  const listeners = {};
  return {
    hidden: true,
    textContent: "Copy codes",
    dataset: { copied: "Copied" },
    closest: () => ({ querySelectorAll: () => items }),
    addEventListener: (type, listener) => (listeners[type] = listener),
    listeners,
  };
}

test("the codes go to the clipboard one per line, and the button says so", async () => {
  const written = [];
  const target = button(["abc", "def"]);
  await copyCodes(target, { writeText: async (text) => written.push(text) }, () => {});
  assert.deepEqual(written, ["abc\ndef"]);
  assert.equal(target.textContent, "Copied");
});

test("the button takes its label back after a moment", async () => {
  const target = button(["abc"]);
  let later;
  await copyCodes(target, { writeText: async () => {} }, (callback) => (later = callback));
  later();
  assert.equal(target.textContent, "Copy codes");
});

test("a refused clipboard leaves the label as it was", async () => {
  const target = button(["abc"]);
  await copyCodes(target, { writeText: async () => Promise.reject(new Error("no")) }, () => {});
  assert.equal(target.textContent, "Copy codes");
});

test("the button shows only where a clipboard exists", () => {
  const without = button(["abc"]);
  mountCopyCodes(without, undefined);
  assert.equal(without.hidden, true);
  const present = button(["abc"]);
  mountCopyCodes(present, { writeText: async () => {} });
  assert.equal(present.hidden, false);
  assert.equal(typeof present.listeners.click, "function");
});

test("a second press while it says so still brings the label back", async () => {
  const target = button(["abc"]);
  const timers = [];
  const clipboard = { writeText: async () => {} };
  await copyCodes(target, clipboard, (callback) => timers.push(callback));
  await copyCodes(target, clipboard, (callback) => timers.push(callback));
  for (const callback of timers) callback();
  assert.equal(target.textContent, "Copy codes");
});
