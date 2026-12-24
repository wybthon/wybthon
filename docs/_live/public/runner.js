// The page side of the runner: messages between the example and the docs page
// that embeds it. app/main.py does the compiling and rendering.
(() => {
  "use strict";
  const send = (type, detail = {}) => parent.postMessage({ source: "wyb-live", type, ...detail }, location.origin);
  const root = document.documentElement;
  let run = null;
  let pending = null;
  let running = Promise.resolve();

  function setTheme(theme) {
    root.dataset.theme = theme === "dark" ? "dark" : "light";
  }
  setTheme(new URLSearchParams(location.search).get("theme"));
  if (new URLSearchParams(location.search).has("fill")) root.dataset.fill = "";

  const reportURL = () => send("url", { url: location.pathname + location.search + location.hash });
  for (const name of ["pushState", "replaceState"]) {
    const native = history[name];
    history[name] = function (...args) {
      const result = native.apply(this, args);
      reportURL();
      return result;
    };
  }
  addEventListener("popstate", reportURL);

  async function execute({ id, code }) {
    // Routed examples expect to start at the root of a site of their own.
    history.replaceState(null, "", "/");
    const started = performance.now();
    const error = (await run(code)) ?? null;
    send("done", { id, error, ms: performance.now() - started });
  }

  addEventListener("message", (event) => {
    if (event.source !== parent || event.origin !== location.origin || !event.data) return;
    const { type } = event.data;
    if (type === "theme") setTheme(event.data.theme);
    else if (type === "run") {
      if (run === null) pending = event.data;
      else running = running.then(() => execute(event.data));
    }
  });

  globalThis.wybRunner = {
    print: (stream, text) => send("print", { stream, text }),
    ready(callable) {
      run = callable;
      // The bootstrap still has to mount the (empty) runner view.
      addEventListener("wybthon:ready", () => {
        send("ready", { timings: { ...globalThis.__WYB.timings } });
        if (pending !== null) running = running.then(() => execute(pending));
      }, { once: true });
    },
  };

  addEventListener("DOMContentLoaded", () => {
    const app = document.getElementById("app");
    new ResizeObserver(() => send("size", { height: Math.ceil(app.getBoundingClientRect().height) })).observe(app);
  });

  // The bootstrap records a failed start instead of throwing.
  const watch = setInterval(() => {
    const status = globalThis.__WYB?.status;
    if (status === "error") send("failed", { error: globalThis.__WYB.error });
    if (status === "error" || status === "ready") clearInterval(watch);
  }, 200);
})();
