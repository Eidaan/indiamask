/** A small notice in a closed shadow root, so the page's CSS and scripts cannot reach it. */
let host: HTMLElement | null = null;
let box: HTMLElement | null = null;
let timer: ReturnType<typeof setTimeout> | undefined;

const CSS = `
.box{position:fixed;right:20px;bottom:20px;z-index:2147483647;max-width:360px;padding:12px 14px;border-radius:12px;
  font:13px/1.45 system-ui,-apple-system,"Segoe UI",sans-serif;color:#0f172a;background:#ecfdf5;border:1px solid #6ee7b7;
  box-shadow:0 8px 24px rgba(15,23,42,.18);display:flex;gap:10px;align-items:flex-start}
.box[hidden]{display:none}
.dot{flex:none;width:10px;height:10px;margin-top:4px;border-radius:50%;background:#059669}
button{all:unset;cursor:pointer;margin-left:6px;color:#065f46;font-weight:600}
@media (prefers-color-scheme: dark){.box{color:#ecfdf5;background:#064e3b;border-color:#059669}button{color:#a7f3d0}}
`;

export function showToast(message: string, ms = 7000): void {
  if (!host || !host.isConnected) {
    host = document.createElement("indimask-toast");
    const root = host.attachShadow({ mode: "closed" });
    const style = document.createElement("style");
    style.textContent = CSS;
    box = document.createElement("div");
    box.className = "box";
    box.setAttribute("role", "status");
    box.setAttribute("aria-live", "polite");
    root.append(style, box);
    document.documentElement.appendChild(host);
  }
  if (!box) return;
  box.replaceChildren();
  const dot = document.createElement("span");
  dot.className = "dot";
  const text = document.createElement("span");
  text.textContent = message;
  const close = document.createElement("button");
  close.textContent = "OK";
  close.addEventListener("click", () => box?.setAttribute("hidden", ""));
  text.append(close);
  box.append(dot, text);
  box.removeAttribute("hidden");
  clearTimeout(timer);
  timer = setTimeout(() => box?.setAttribute("hidden", ""), ms);
}
