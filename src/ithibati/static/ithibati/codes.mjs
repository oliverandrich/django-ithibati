// The copy button beside a list of recovery codes. It stays hidden without a clipboard,
// such as outside a secure context.

const RESET_MS = 2000;

export async function copyCodes(button, clipboard = navigator.clipboard, later = setTimeout) {
  const items = button.closest("[data-codes]").querySelectorAll("li");
  const text = [...items].map((item) => item.textContent.trim()).join("\n");
  try {
    await clipboard.writeText(text);
  } catch {
    return;
  }
  // The first press keeps the label; a press while it says "copied" must not keep that instead.
  button.dataset.label ??= button.textContent;
  button.textContent = button.dataset.copied;
  later(() => (button.textContent = button.dataset.label), RESET_MS);
}

export function mountCopyCodes(button, clipboard = globalThis.navigator?.clipboard) {
  if (!clipboard) return;
  button.hidden = false;
  button.addEventListener("click", () => copyCodes(button, clipboard));
}
