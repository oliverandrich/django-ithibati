import assert from "node:assert/strict";
import { test } from "node:test";

import { MOUNTS, sync } from "./ithibati.mjs";

function page(elements) {
  return { querySelectorAll: (selector) => elements.filter((element) => element.matches === selector) };
}

function recorder() {
  const calls = [];
  const mounts = {
    "[data-x]": [(element) => calls.push(["mount", element]), (element) => calls.push(["unmount", element])],
  };
  return { calls, mounts };
}

test("each element mounts once, however often the page changes", () => {
  const { calls, mounts } = recorder();
  const element = { matches: "[data-x]", isConnected: true };
  const root = page([element]);
  sync(root, mounts);
  sync(root, mounts);
  assert.deepEqual(calls, [["mount", element]]);
});

test("an element that left the page unmounts once", () => {
  const { calls, mounts } = recorder();
  const element = { matches: "[data-x]", isConnected: true };
  sync(page([element]), mounts);
  element.isConnected = false;
  sync(page([]), mounts);
  sync(page([]), mounts);
  assert.deepEqual(calls, [["mount", element], ["unmount", element]]);
});

test("every element of the templates has a mount", () => {
  assert.deepEqual(Object.keys(MOUNTS).sort(), [
    "[data-address-link]",
    "[data-copy-codes]",
    "[data-passkey-add]",
    "[data-passkey-register]",
    "[data-passkey-sign-in]",
  ]);
});
