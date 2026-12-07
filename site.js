const pageViewCount = document.getElementById("page-view-count");
const { protocol, hostname, host, pathname } = window.location;
const publicHostname = /\.[a-z][a-z0-9-]*$/i.test(hostname) && !/\.(local|localhost)$/i.test(hostname);
const pagePath = pathname.replace(/(?:\/index\.html|\/)$/, "");
if ((protocol === "https:" || protocol === "http:") && publicHostname) {
  pageViewCount.addEventListener("load", () => {
    pageViewCount.hidden = false;
  }, { once: true });
  pageViewCount.src = `https://hits.sh/${host}${pagePath}.svg?label=Page%20views&color=674197&labelColor=575d72`;
}

for (const component of document.querySelectorAll("[data-tabs]")) {
  const tabList = component.querySelector(".tab-strip");
  const tabs = [...tabList.querySelectorAll("a")];
  const panels = tabs.map((tab) => document.getElementById(tab.hash.slice(1)));

  function activate(index) {
    tabs.forEach((tab, i) => {
      const active = i === index;
      tab.setAttribute("aria-selected", String(active));
      tab.tabIndex = active ? 0 : -1;
      panels[i].hidden = !active;
    });
  }

  function select(index) {
    activate(index);
    const hash = tabs[index].hash;
    if (window.location.hash !== hash) {
      window.history.replaceState(window.history.state, "", hash);
    }
  }

  function syncHash() {
    const index = tabs.findIndex((tab) => tab.hash === window.location.hash);
    if (index < 0) return false;

    const panel = panels[index];
    const wasHidden = panel.hidden;
    activate(index);
    if (wasHidden) panel.scrollIntoView({ block: "start" });
    return true;
  }

  tabList.setAttribute("role", "tablist");
  tabs.forEach((tab, index) => {
    const panel = panels[index];
    tab.setAttribute("role", "tab");
    tab.setAttribute("aria-controls", panel.id);
    panel.setAttribute("role", "tabpanel");
    panel.setAttribute("aria-labelledby", tab.id);
    panel.tabIndex = 0;
    tab.addEventListener("click", (event) => {
      event.preventDefault();
      select(index);
    });
  });

  tabList.addEventListener("keydown", (event) => {
    const current = tabs.indexOf(event.target);
    if (current < 0) return;

    const destinations = {
      ArrowLeft: (current + tabs.length - 1) % tabs.length,
      ArrowRight: (current + 1) % tabs.length,
      Home: 0,
      End: tabs.length - 1,
    };
    if (!Object.hasOwn(destinations, event.key)) return;
    event.preventDefault();
    const next = destinations[event.key];
    select(next);
    tabs[next].focus();
  });

  if (!syncHash()) activate(0);
  window.addEventListener("hashchange", syncHash);
}

const loopRange = document.getElementById("loop-range");
const loopReadout = document.getElementById("loop-readout");
const layerDepth = document.getElementById("layer-depth");
const animateLoops = document.getElementById("animate-loops");
const loopStep = document.getElementById("loop-step");
const loopGroups = [
  [document.getElementById("group-a"), "A"],
  [document.getElementById("group-b"), "B"],
];
let loopTimer = 0;

function stopLoopAnimation() {
  window.clearInterval(loopTimer);
  loopTimer = 0;
  animateLoops.textContent = "Play layer reuse";
}

function updateDepth() {
  stopLoopAnimation();
  const count = loopRange.valueAsNumber;
  loopReadout.value = `K = ${count}`;
  layerDepth.textContent = String(4 * count);
  loopStep.textContent = "Group A runs first, followed by Group B.";
  for (const [group, name] of loopGroups) {
    const steps = Array.from({ length: count }, () => {
      const step = document.createElement("i");
      step.textContent = name;
      return step;
    });
    group.replaceChildren(...steps);
  }
}

loopRange.addEventListener("input", updateDepth);
updateDepth();

animateLoops.hidden = false;
animateLoops.addEventListener("click", () => {
  if (loopTimer) {
    updateDepth();
    return;
  }

  const count = loopRange.valueAsNumber;
  const steps = loopGroups.flatMap(([group]) => [...group.children]);
  steps.forEach((cell) => cell.classList.remove("is-done"));
  let index = 0;

  function advance() {
    if (index > 0) {
      const previous = steps[index - 1];
      previous.classList.replace("is-active", "is-done");
    }
    if (index === steps.length) {
      stopLoopAnimation();
      loopStep.textContent = "Both groups complete. The layer parameters were reused.";
      return;
    }

    const [, group] = loopGroups[Math.floor(index / count)];
    const step = index % count + 1;
    steps[index].classList.add("is-active");
    loopStep.textContent = `Group ${group} · step ${step} of ${count} · LRM uses r/K = ${step}/${count}`;
    index += 1;
  }

  animateLoops.textContent = "Stop animation";
  loopTimer = window.setInterval(advance, 500);
  advance();
});

const film = document.getElementById("method-video");
const playFilm = document.getElementById("film-play");
const filmDetails = document.getElementById("film");

function openLinkedDetails() {
  const target = document.getElementById(window.location.hash.slice(1));
  if (target instanceof HTMLDetailsElement) target.open = true;
}

openLinkedDetails();
window.addEventListener("hashchange", openLinkedDetails);

if (film && playFilm && filmDetails) {
  filmDetails.addEventListener("toggle", () => {
    if (!filmDetails.open) film.pause();
  });

  playFilm.hidden = false;
  playFilm.addEventListener("click", async () => {
    try {
      await film.play();
      film.focus({ preventScroll: true });
    } catch {
      playFilm.hidden = true;
      film.focus({ preventScroll: true });
    }
  });
  film.addEventListener("play", () => { playFilm.hidden = true; });
  film.addEventListener("ended", () => { playFilm.hidden = false; });
}

const figureViewer = document.getElementById("figure-viewer");

if (typeof figureViewer.showModal === "function") {
  const figureContent = document.getElementById("figure-viewer-content");
  const figureImage = new Image();
  const figureOriginal = document.getElementById("figure-viewer-original");
  let figureLink;

  for (const link of document.querySelectorAll('a[href^="Figures/"]')) {
    link.addEventListener("click", (event) => {
      if (event.button !== 0 || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
      event.preventDefault();
      figureLink = link;
      figureImage.alt = link.closest("figure")?.querySelector("img")?.alt || "Original EtaEarth figure";
      figureImage.src = link.href;
      figureContent.replaceChildren(figureImage);
      figureOriginal.href = link.href;
      figureViewer.showModal();
    });
  }

  figureViewer.addEventListener("click", (event) => {
    if (event.target === figureViewer) figureViewer.close();
  });
  figureViewer.addEventListener("close", () => {
    figureLink?.focus({ preventScroll: true });
  });
}
