// The entry the templates load: it mounts passkeys.mjs on the elements of ithibati's pages.
// A project with its own templates may import passkeys.mjs and mount the elements itself.
import { mountCopyCodes } from "./codes.mjs";
import { addressLink, mountAddPasskey, mountRegister, mountSignIn, unmountSignIn } from "./passkeys.mjs";

// selector → [mount, unmount]; unmount runs once the element has left the page.
export const MOUNTS = {
  "[data-passkey-sign-in]": [mountSignIn, unmountSignIn],
  "[data-passkey-register]": [mountRegister],
  "[data-passkey-add]": [mountAddPasskey],
  "[data-address-link]": [(element) => addressLink(element)],
  "[data-copy-codes]": [(element) => mountCopyCodes(element)],
};

const live = new Map(); // element → its unmount, if any

export function sync(root, mounts = MOUNTS) {
  for (const [selector, [mount, unmount]] of Object.entries(mounts)) {
    for (const element of root.querySelectorAll(selector)) {
      if (live.has(element)) continue;
      live.set(element, unmount);
      mount(element);
    }
  }
  for (const [element, unmount] of live) {
    if (element.isConnected) continue;
    live.delete(element);
    unmount?.(element);
  }
}

if (typeof document !== "undefined") {
  // A module runs after parsing, so the page's elements exist. The observer covers content that
  // a library such as htmx swaps in or out later, whatever events that library fires.
  sync(document);
  new MutationObserver(() => sync(document)).observe(document.documentElement, {
    childList: true,
    subtree: true,
  });
}
