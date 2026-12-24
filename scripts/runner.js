// Embeds the example runner (docs/_live, built to /live/) and talks to it.

const base = new URL("../", import.meta.url);

export const siteURL = (path) => new URL(path, base).href;

export const currentTheme = () => (document.body.dataset.mdColorScheme === "slate" ? "dark" : "light");

const runners = new Set();
new MutationObserver(() => {
  for (const runner of runners) runner.post({ type: "theme", theme: currentTheme() });
}).observe(document.body, { attributes: true, attributeFilter: ["data-md-color-scheme"] });

export class Runner {
  /**
   * @param {HTMLElement} parent where the iframe goes
   * @param {object} handlers onReady, onDone(error, ms), onFailed(error), onPrint(stream, text), onURL(url), onSize(px)
   */
  constructor(parent, { title, fill = false, ...handlers }) {
    this.handlers = handlers;
    this.frame = document.createElement("iframe");
    this.frame.title = title;
    this.frame.className = "wyb-frame";
    this.frame.src = siteURL(`live/?theme=${currentTheme()}${fill ? "&fill" : ""}`);
    this.receive = this.receive.bind(this);
    addEventListener("message", this.receive);
    parent.append(this.frame);
    runners.add(this);
    this.runs = 0;
  }

  post(message) {
    this.frame.contentWindow?.postMessage(message, location.origin);
  }

  /** Runs `code`, replacing whatever ran before. Waits for Python if it's still starting. */
  run(code) {
    this.pending = { type: "run", id: ++this.runs, code };
    if (this.ready) this.post(this.pending);
  }

  receive(event) {
    if (event.source !== this.frame.contentWindow || event.data?.source !== "wyb-live") return;
    const { type, ...detail } = event.data;
    if (type === "ready") {
      this.ready = true;
      this.handlers.onReady?.(detail.timings);
      if (this.pending) this.post(this.pending);
    } else if (type === "done") {
      if (detail.id === this.runs) this.handlers.onDone?.(detail.error, detail.ms);
    } else if (type === "failed") this.handlers.onFailed?.(detail.error);
    else if (type === "print") this.handlers.onPrint?.(detail.stream, detail.text);
    else if (type === "url") this.handlers.onURL?.(detail.url);
    else if (type === "size") this.handlers.onSize?.(detail.height);
  }

  destroy() {
    removeEventListener("message", this.receive);
    runners.delete(this);
    this.frame.remove();
  }
}

// Playground links carry the code itself: deflated, then base64url.
async function pipe(bytes, stream) {
  return new Uint8Array(await new Response(new Blob([bytes]).stream().pipeThrough(stream)).arrayBuffer());
}

export async function encodeCode(code) {
  const bytes = await pipe(new TextEncoder().encode(code), new CompressionStream("deflate-raw"));
  let binary = "";
  for (const byte of bytes) binary += String.fromCharCode(byte);
  return btoa(binary).replaceAll("+", "-").replaceAll("/", "_").replaceAll("=", "");
}

export async function decodeCode(text) {
  const binary = atob(text.replaceAll("-", "+").replaceAll("_", "/"));
  const bytes = Uint8Array.from(binary, (character) => character.charCodeAt(0));
  return new TextDecoder().decode(await pipe(bytes, new DecompressionStream("deflate-raw")));
}
