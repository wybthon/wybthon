// The playground: an editor on one side, the example running on the other.
import { decodeCode, encodeCode, Runner, siteURL } from "./runner.js";
import { createEditor } from "./vendor/editor.js";

const DRAFT = "wybthon-playground";
const isMac = /Mac|iPhone|iPad/.test(navigator.platform);

const icon = (path) => `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="${path}"/></svg>`;
const MARKUP = `
  <div class="wyb-ide__bar">
    <button type="button" class="wyb-tool" data-run title="Run (${isMac ? "⌘" : "Ctrl"}+Enter)">
      ${icon("M8 5.1v13.8a1 1 0 0 0 1.5.86l11-6.9a1 1 0 0 0 0-1.72l-11-6.9A1 1 0 0 0 8 5.1Z")}<span>Run</span>
    </button>
    <label class="wyb-ide__samples" for="wyb-sample"><span>Example</span>
      <select id="wyb-sample"></select>
    </label>
    <span class="wyb-ide__status" role="status" data-status></span>
    <button type="button" class="wyb-tool wyb-tool--quiet" data-share>
      ${icon("M18 16.1a2.9 2.9 0 0 0-2 .8l-7.1-4.2a3.3 3.3 0 0 0 0-1.4L16 7.1A3 3 0 1 0 15 5l.1.7L8 9.8a3 3 0 1 0 0 4.4l7.1 4.2-.1.6a2.9 2.9 0 1 0 3-2.9Z")}<span>Copy link</span>
    </button>
  </div>
  <div class="wyb-ide__panes">
    <section class="wyb-ide__code" aria-label="Code"></section>
    <section class="wyb-ide__result" aria-label="Result">
      <div class="wyb-ide__address" data-address>/</div>
      <div class="wyb-ide__stage" data-stage></div>
      <div class="wyb-ide__console">
        <div class="wyb-ide__console-bar"><strong>Console</strong><button type="button" data-clear>Clear</button></div>
        <div class="wyb-ide__output" data-output role="log" tabindex="0" aria-label="Console output"></div>
      </div>
    </section>
  </div>`;

const read = () => {
  try {
    return localStorage.getItem(DRAFT);
  } catch {
    return null; // storage is off
  }
};
const save = (code) => {
  try {
    localStorage.setItem(DRAFT, code);
  } catch {}
};

let current = null;

export async function mount(host) {
  if (host.childElementCount && current?.host === host) return;
  current?.destroy();

  host.innerHTML = MARKUP;
  const find = (selector) => host.querySelector(selector);
  const [run, sample, status, share, stage, address, output] = [
    "[data-run]", "#wyb-sample", "[data-status]", "[data-share]", "[data-stage]", "[data-address]", "[data-output]",
  ].map(find);

  // Python prints in fragments; lines from one stream share an element.
  function print(kind, text) {
    let last = output.lastElementChild;
    if (!last || last.dataset.kind !== kind) {
      last = document.createElement("pre");
      last.dataset.kind = kind;
      output.append(last);
    }
    last.append(text);
    output.scrollTop = output.scrollHeight;
  }

  function start() {
    output.replaceChildren();
    run.disabled = true;
    if (!runner.ready) status.textContent = "Starting Python...";
    runner.run(editor.value);
  }

  const runner = new Runner(stage, {
    title: "Your app, running",
    onDone(error, ms) {
      run.disabled = false;
      host.dataset.state = error ? "error" : "running";
      status.textContent = error ? "Error" : `Ran in ${Math.max(1, Math.round(ms))} ms`;
      if (error) print("error", `${error}\n`);
    },
    onFailed(error) {
      status.textContent = "Python couldn't start";
      print("error", error);
    },
    onPrint: print,
    onURL: (url) => (address.textContent = url),
  });

  // The docs build collects these from the fences marked `sample` (scripts/docs/live.py).
  const samples = await (await fetch(siteURL("scripts/samples.json"))).json();
  for (const [index, { name }] of samples.entries()) sample.add(new Option(name, index));

  let own = read();
  let code = null;
  let shared = false;
  let damaged = false;
  const packed = new URLSearchParams(location.hash.slice(1)).get("code");
  if (packed) {
    try {
      code = own = await decodeCode(packed);
      shared = true;
    } catch {
      damaged = true;
    }
  }
  if (current !== null || !host.isConnected) return runner.destroy(); // the reader has moved on

  // Your own code stays one choice away while you look at the examples.
  function showOwn() {
    if (sample.options[0].value !== "own") sample.add(new Option("Your code", "own"), 0);
    sample.value = "own";
  }

  code ??= own ?? samples[0].code;
  const editor = createEditor({
    parent: find(".wyb-ide__code"),
    doc: code,
    label: "Python code",
    onRun: start,
    onChange(text) {
      const index = samples.findIndex((item) => item.code.trim() === text.trim());
      if (index >= 0) return (sample.value = index);
      own = text;
      save(text);
      showOwn();
    },
  });
  const match = samples.findIndex((item) => item.code.trim() === code.trim());
  if (match < 0) showOwn();
  else sample.value = match;

  run.addEventListener("click", start);
  find("[data-clear]").addEventListener("click", () => output.replaceChildren());
  sample.addEventListener("change", () => {
    editor.value = sample.value === "own" ? own : samples[sample.value].code;
    history.replaceState(null, "", location.pathname);
    start();
  });
  share.addEventListener("click", async () => {
    const url = new URL(location.href);
    url.hash = `code=${await encodeCode(editor.value)}`;
    history.replaceState(null, "", url);
    const label = share.querySelector("span");
    try {
      await navigator.clipboard.writeText(url.href);
      label.textContent = "Copied";
    } catch {
      label.textContent = "Link is in the address bar";
    }
    setTimeout(() => (label.textContent = "Copy link"), 2200);
  });

  current = {
    host,
    destroy() {
      runner.destroy();
      editor.destroy();
      current = null;
    },
  };

  // Someone else's code waits for the reader to look at it first.
  if (shared) status.textContent = "This code came from a link. Run it when you're ready.";
  else start();
  if (damaged) print("error", "The code in this link is damaged, so here's an example instead.\n");
}

export function unmount() {
  current?.destroy();
}
