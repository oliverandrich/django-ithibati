// A [data-codes] box: a list of recovery codes, its copy button and, after new codes, Continue.
// The copy button stays hidden without a clipboard, such as outside a secure context.
// With one, Continue stays locked until the codes are copied or saved another way.

const RESET_MS = 2000;

export async function copyCodes(codes, clipboard = navigator.clipboard, later = setTimeout) {
  const button = codes.querySelector("[data-copy-codes]");
  const text = [...codes.querySelectorAll("li")].map((item) => item.textContent.trim()).join("\n");
  const copied = await clipboard.writeText(text).then(
    () => true,
    () => false,
  );
  // A refusal unlocks Continue as well, so a broken clipboard leaves nobody stuck.
  unlock(codes);
  if (!copied) return;
  // The first press keeps the label; a press while it says "copied" must not keep that instead.
  button.dataset.label ??= button.textContent;
  button.textContent = button.dataset.copied;
  later(() => (button.textContent = button.dataset.label), RESET_MS);
}

export function mountCodes(codes, clipboard = globalThis.navigator?.clipboard) {
  if (!clipboard) return;
  const button = codes.querySelector("[data-copy-codes]");
  button.hidden = false;
  button.addEventListener("click", () => copyCodes(codes, clipboard));
  const proceed = codes.querySelector("[data-continue]");
  if (!proceed) return;
  // A link cannot be disabled: aria-disabled informs assistive technology, the listener blocks it.
  proceed.setAttribute("aria-disabled", "true");
  proceed.addEventListener("click", (event) => {
    if (proceed.hasAttribute("aria-disabled")) event.preventDefault();
  });
  const saved = codes.querySelector("[data-codes-saved]");
  saved.hidden = false;
  saved.querySelector("button").addEventListener("click", () => unlock(codes));
}

function unlock(codes) {
  codes.querySelector("[data-continue]")?.removeAttribute("aria-disabled");
}
