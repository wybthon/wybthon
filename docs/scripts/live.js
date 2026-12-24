// Live examples: shows each one's prerendered HTML, and runs it on request.
import { currentTheme, encodeCode, Runner, siteURL } from "./runner.js";

const sourceOf = (example) => example.querySelector(".highlight code").textContent;

function preview(view) {
  const template = view.querySelector("template[data-live-preview]");
  if (!template) return;
  // A shadow root keeps the preview's plain HTML clear of the docs' own styles.
  const host = document.createElement("div");
  host.className = "wyb-live__preview";
  host.dataset.theme = currentTheme();
  const root = host.attachShadow({ mode: "open" });
  const style = document.createElement("link");
  style.rel = "stylesheet";
  style.href = siteURL("live/runner.css");
  const app = document.createElement("div");
  app.id = "app";
  app.append(template.content.cloneNode(true));
  root.append(style, app);
  // The preview is a picture of the example: reachable only once it runs.
  app.inert = true;
  template.replaceWith(host);
}

function enhance(example) {
  if (example.dataset.live === "ready") return;
  example.dataset.live = "ready";
  const find = (name) => example.querySelector(`[data-live-${name}]`);
  const [view, button, status, address, edit] = ["view", "run", "status", "address", "edit"].map(find);
  const label = button.querySelector("span");
  let runner = null;
  let errors = "";
  preview(view);

  function fail(text) {
    let output = view.querySelector(".wyb-live__error");
    if (!text) return output?.remove();
    if (!output) {
      output = document.createElement("pre");
      output.className = "wyb-live__error";
      view.append(output);
    }
    output.textContent = text;
  }

  function start() {
    errors = "";
    fail("");
    button.disabled = true;
    if (!runner) {
      status.textContent = "Starting Python...";
      example.dataset.state = "starting";
      runner = new Runner(view, {
        title: `${example.getAttribute("aria-label")}, running`,
        onDone(error) {
          example.dataset.state = "running";
          status.textContent = error ? "Error" : "Running";
          label.textContent = "Restart";
          button.disabled = false;
          fail(error);
        },
        onFailed(error) {
          example.dataset.state = "failed";
          status.textContent = "Python couldn't start";
          button.disabled = false;
          console.error(error);
          runner.destroy();
          runner = null;
        },
        onPrint(stream, text) {
          if (stream === "error") fail((errors += text));
        },
        onURL(url) {
          if (address) address.textContent = url;
        },
        onSize(height) {
          runner.frame.style.height = `${height}px`;
        },
      });
    }
    runner.run(sourceOf(example));
  }

  button.addEventListener("click", start);
  // Clicking the picture is a wish to use it.
  view.addEventListener("click", () => example.dataset.state || start());
  const link = async () => {
    edit.href = siteURL(`playground/#code=${await encodeCode(sourceOf(example))}`);
  };
  link();
}

new MutationObserver(() => {
  for (const host of document.querySelectorAll(".wyb-live__preview")) host.dataset.theme = currentTheme();
}).observe(document.body, { attributes: true, attributeFilter: ["data-md-color-scheme"] });

// Large tables and code scroll, so the keyboard has to reach them. Sizes change
// with the window, and a tab's content has none until it's shown.
const scrollers = new ResizeObserver((entries) => {
  for (const { target } of entries) {
    const scrolls = target.scrollWidth > target.clientWidth || target.scrollHeight > target.clientHeight;
    if (scrolls) target.tabIndex = 0;
    else target.removeAttribute("tabindex");
  }
});

let leavePlayground = null;

function mount() {
  for (const example of document.querySelectorAll("[data-live]")) enhance(example);
  scrollers.disconnect();
  for (const box of document.querySelectorAll(".md-typeset__scrollwrap, .md-code__content")) scrollers.observe(box);
  for (const thumb of document.querySelectorAll(".wyb-thumb")) preview(thumb);
  leavePlayground?.();
  leavePlayground = null;
  const playground = document.getElementById("wyb-playground");
  if (!playground) return;
  import("./playground.js").then(({ mount, unmount }) => {
    leavePlayground = unmount;
    return mount(playground);
  });
}

// Material swaps pages in place; `document$` emits after each swap.
if (globalThis.document$) document$.subscribe(mount);
else mount();
