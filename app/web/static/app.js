"use strict";

(function () {
  const $ = (id) => document.getElementById(id);

  const state = {
    view: "overview",
    status: null,
    logSeq: 0,
    pollTimer: null,
    library: null,
    libraryLoaded: false,
    wasBusy: false,
    refreshAfterWork: false,
  };

  // ---------- formatting ---------------------------------------------------

  function fmtWhen(iso) {
    if (!iso) return "—";
    const date = new Date(iso);
    if (isNaN(date.getTime())) return "—";
    return new Intl.DateTimeFormat("en-GB", {
      day: "numeric", month: "short", hour: "2-digit", minute: "2-digit",
      hour12: false,
    }).format(date);
  }

  function fmtUptime(seconds) {
    if (seconds == null) return "—";
    const total = Math.max(0, Math.floor(seconds));
    const days = Math.floor(total / 86400);
    const hours = Math.floor((total % 86400) / 3600);
    const minutes = Math.floor((total % 3600) / 60);
    if (days > 0) return days + "d " + hours + "h";
    if (hours > 0) return hours + "h " + minutes + "m";
    if (minutes > 0) return minutes + "m";
    return total + "s";
  }

  function fmtInterval(hours) {
    return hours == null ? "—" : hours + " h";
  }

  function fmtClock(iso) {
    if (!iso) return "—";
    const date = new Date(iso);
    if (isNaN(date.getTime())) return "—";
    return new Intl.DateTimeFormat("en-GB", {
      hour: "2-digit", minute: "2-digit", hour12: false,
    }).format(date);
  }

  function setFigure(id, value, tone) {
    const el = $(id);
    el.textContent = String(value == null ? 0 : value);
    el.classList.remove("is-good", "is-bad");
    if (tone) el.classList.add(tone);
  }

  // ---------- status + traveler --------------------------------------------

  function renderTraveler(snapshot) {
    const receipt = snapshot.last_run;
    const steps = {
      scan: ["", "waiting"],
      search: ["", "waiting"],
      stamp: ["", "waiting"],
      filed: ["", "waiting"],
    };
    if (snapshot.phase === "scanning") {
      steps.scan = ["active", "scanning the library"];
    } else if (snapshot.phase === "downloading") {
      const progress = snapshot.progress || {};
      steps.scan = ["done", ""];
      steps.search = ["active", (progress.done || 0) + "/" + (progress.total || 0) + " tracks"];
    } else if (receipt) {
      steps.scan = ["done", ""];
      steps.search = ["done", ""];
      steps.stamp = ["done", ""];
      steps.filed = ["done", fmtWhen(receipt.finished_at_utc)];
    }
    for (const name of Object.keys(steps)) {
      const el = document.querySelector('.step[data-step="' + name + '"]');
      const spec = steps[name];
      el.classList.toggle("is-done", spec[0] === "done");
      el.classList.toggle("is-active", spec[0] === "active");
      el.querySelector(".step-note").textContent = spec[1];
    }
  }

  function renderStatus(snapshot) {
    state.status = snapshot;
    $("ticket-meta").textContent = "lyrics-sync · TRL-" + snapshot.version;

    const receipt = snapshot.last_run;
    const busy = snapshot.phase !== "idle";
    const showReceipt = !!receipt || busy;

    $("receipt").hidden = !showReceipt;
    $("receipt-empty").hidden = showReceipt;

    if (receipt) {
      $("r-finished").textContent = fmtWhen(receipt.finished_at_utc);
      setFigure("r-succeeded", receipt.succeeded, receipt.succeeded > 0 ? "is-good" : "");
      setFigure("r-failed", receipt.failed, receipt.failed > 0 ? "is-bad" : "");
      setFigure("r-total", receipt.total, "");
      setFigure("r-artists", (receipt.artists || []).length, "");
    } else {
      $("r-finished").textContent = "—";
      setFigure("r-succeeded", 0, "");
      setFigure("r-failed", 0, "");
      setFigure("r-total", 0, "");
      setFigure("r-artists", 0, "");
    }
    $("void-stamp").hidden = !(receipt && receipt.cancelled);
    renderTraveler(snapshot);

    const cfg = snapshot.config || {};
    $("s-music").textContent = cfg.music_dir || "—";
    $("s-interval").textContent = cfg.interval_hours == null ? "—" : fmtInterval(cfg.interval_hours);
    $("s-providers").textContent = (cfg.providers || []).join(", ") || "—";
    $("s-next").textContent = busy || snapshot.run_requested
      ? "after this scan"
      : fmtWhen(snapshot.next_run_at);
    $("s-uptime").textContent = fmtUptime(snapshot.uptime_seconds);

    const button = $("run-button");
    if (busy) {
      button.disabled = true;
      button.textContent = "Scan running";
    } else if (snapshot.run_requested) {
      button.disabled = true;
      button.textContent = "Scan queued";
    } else {
      button.disabled = false;
      button.textContent = "Run scan now";
    }
  }

  // ---------- activity log --------------------------------------------------

  function appendLogs(payload) {
    const body = $("log-body");
    const scroller = $("log-scroll");
    const nearBottom =
      scroller.scrollHeight - scroller.scrollTop - scroller.clientHeight < 48;
    for (const line of payload.lines) {
      const row = document.createElement("tr");
      const time = document.createElement("td");
      time.className = "col-time";
      time.textContent = line.ts;
      const level = document.createElement("td");
      level.className = "col-level lvl-" + line.level;
      level.textContent = line.level;
      const source = document.createElement("td");
      source.className = "col-logger";
      source.textContent = line.logger;
      const message = document.createElement("td");
      message.className = "msg";
      message.textContent = line.message;
      row.append(time, level, source, message);
      body.appendChild(row);
    }
    while (body.children.length > 400) body.removeChild(body.firstChild);
    state.logSeq = payload.next;
    if (payload.lines.length || body.children.length) $("log-empty").hidden = true;
    if (nearBottom) scroller.scrollTop = scroller.scrollHeight;
  }

  // ---------- library ---------------------------------------------------------

  function countText(counts) {
    const parts = [counts.tracks + (counts.tracks === 1 ? " track" : " tracks")];
    if (counts.missing > 0) parts.push(counts.missing + " missing");
    return parts.join(" · ");
  }

  function makeStampBox(filled) {
    const box = document.createElement("span");
    box.className = "stampbox" + (filled ? " is-filled" : "");
    box.setAttribute("aria-hidden", "true");
    return box;
  }

  function albumMissingPaths(album) {
    return album.tracks.filter((t) => t.state === "missing").map((t) => t.path);
  }

  function artistMissingPaths(artist) {
    const paths = [];
    for (const album of artist.albums) paths.push(...albumMissingPaths(album));
    return paths;
  }

  function makeFetchButton(paths, label) {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "btn-quiet is-small lib-fetch";
    button.textContent = label;
    button.addEventListener("click", (event) => {
      event.preventDefault();
      event.stopPropagation();
      fetchTracks(paths);
    });
    return button;
  }

  const BUSY_NOTE = "A scan or fetch is running…";

  function syncLibraryButtons(busyNow) {
    if (!state.libraryLoaded) return;
    const disable = busyNow === undefined
      ? (state.status !== null && (state.status.phase !== "idle" || state.status.pending_jobs > 0))
      : busyNow;
    $("rescan-button").disabled = disable;
    const missing = state.library ? state.library.counts.missing : 0;
    const all = $("fetch-all-button");
    all.disabled = disable || missing === 0;
    all.textContent = "Fetch all missing";
    for (const button of document.querySelectorAll(".lib-fetch")) {
      button.disabled = disable;
    }
    const note = $("library-note");
    if (disable) {
      if (!note.textContent) note.textContent = BUSY_NOTE;
    } else if (note.textContent === BUSY_NOTE) {
      note.textContent = "";
    }
  }

  function renderLibrary(payload) {
    state.library = payload;
    state.libraryLoaded = true;
    const counts = payload.counts;
    $("l-tracks").textContent = String(counts.tracks);
    setFigure("l-synced", counts.synced, counts.synced > 0 ? "is-good" : "");
    setFigure("l-partial", counts.plain + counts.incomplete, "");
    setFigure("l-missing", counts.missing, counts.missing > 0 ? "is-bad" : "");

    const empty = $("library-empty");
    const body = $("library-body");
    const pathLine = $("library-path");
    if (!payload.exists) {
      pathLine.textContent = payload.music_dir;
      empty.textContent = "Music folder not found: " + payload.music_dir +
        ". Check MUSIC_DIR.";
      empty.hidden = false;
      body.hidden = true;
      syncLibraryButtons();
      return;
    }
    pathLine.textContent = payload.music_dir + " · scanned " + fmtClock(payload.scanned_at);
    if (counts.tracks === 0) {
      empty.textContent = "No .mp3 or .flac tracks found under " + payload.music_dir + ".";
      empty.hidden = false;
      body.hidden = true;
      syncLibraryButtons();
      return;
    }
    empty.hidden = true;
    body.hidden = false;

    const tree = $("library-tree");
    tree.replaceChildren();
    for (const artist of payload.artists) {
      const details = document.createElement("details");
      details.className = "lib-artist";
      details.appendChild(buildSummaryRow(artist,
        artist.counts.synced === artist.counts.tracks,
        artist.counts.missing > 0
          ? makeFetchButton(artistMissingPaths(artist), "Fetch missing")
          : null));
      for (const album of artist.albums) {
        const albumDetails = document.createElement("details");
        albumDetails.className = "lib-album";
        albumDetails.appendChild(buildSummaryRow(album,
          album.counts.synced === album.counts.tracks,
          album.counts.missing > 0
            ? makeFetchButton(albumMissingPaths(album), "Fetch missing")
            : null));
        const list = document.createElement("ul");
        list.className = "lib-tracks";
        for (const track of album.tracks) {
          const item = document.createElement("li");
          item.className = "lib-track";
          item.appendChild(makeStampBox(track.state === "synced"));
          const trackName = document.createElement("span");
          trackName.className = "lib-name";
          trackName.textContent = track.name;
          item.appendChild(trackName);
          const stateLabel = document.createElement("span");
          stateLabel.className = "lib-state" + (track.state === "missing" ? " is-missing" : "");
          stateLabel.textContent = track.state;
          item.appendChild(stateLabel);
          const action = document.createElement("span");
          action.className = "lib-action";
          if (track.state === "missing") {
            action.appendChild(makeFetchButton([track.path], "Fetch"));
          }
          item.appendChild(action);
          list.appendChild(item);
        }
        albumDetails.appendChild(list);
        details.appendChild(albumDetails);
      }
      tree.appendChild(details);
    }
    syncLibraryButtons();
  }

  function buildSummaryRow(entry, filled, fetchButton) {
    const summary = document.createElement("summary");
    summary.className = "lib-row";
    summary.appendChild(makeStampBox(filled));
    const name = document.createElement("span");
    name.className = "lib-name";
    name.textContent = entry.name;
    summary.appendChild(name);
    const count = document.createElement("span");
    count.className = "lib-count";
    count.textContent = countText(entry.counts);
    summary.appendChild(count);
    if (fetchButton) summary.appendChild(fetchButton);
    return summary;
  }

  async function loadLibrary() {
    try {
      const response = await fetch("/api/library", { cache: "no-store" });
      if (!response.ok) throw new Error("library " + response.status);
      renderLibrary(await response.json());
      if ($("library-note").textContent === "Scanning the library…") {
        $("library-note").textContent = "";
      }
    } catch (err) {
      $("library-path").textContent = "—";
      $("library-empty").textContent = "Could not read the library from the service.";
      $("library-empty").hidden = false;
      $("library-body").hidden = true;
    }
  }

  async function fetchTracks(paths) {
    if (!paths.length) return;
    $("library-note").textContent = "";
    try {
      const response = await fetch("/api/download", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ paths }),
      });
      const payload = await response.json().catch(() => ({}));
      if (response.status === 202) {
        $("library-note").textContent = "Fetch requested (" + payload.queued +
          (payload.queued === 1 ? " track)" : " tracks)");
        state.refreshAfterWork = true;
        pollStatus();
      } else {
        $("library-note").textContent = payload.error || "Could not queue the fetch";
      }
    } catch (err) {
      $("library-note").textContent = "Could not reach the service";
    }
  }

  // ---------- actions + polling ---------------------------------------------

  async function requestRun() {
    $("run-note").textContent = "";
    $("run-button").disabled = true;
    try {
      const response = await fetch("/api/run", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: "{}",
      });
      const payload = await response.json().catch(() => ({}));
      if (response.status === 202) {
        $("run-note").textContent = "Scan requested";
        state.refreshAfterWork = true;
      } else if (response.status === 409) {
        $("run-note").textContent = "A scan is already running";
      } else {
        $("run-note").textContent = payload.error || "Could not request a scan";
        $("run-button").disabled = false;
      }
      pollStatus();
    } catch (err) {
      $("run-note").textContent = "Could not reach the service";
      $("run-button").disabled = false;
    }
  }

  async function pollStatus() {
    try {
      const response = await fetch("/api/status", { cache: "no-store" });
      if (!response.ok) throw new Error("status " + response.status);
      const snapshot = await response.json();
      $("conn-note").hidden = true;
      renderStatus(snapshot);
      const busyNow = snapshot.phase !== "idle" || (snapshot.pending_jobs || 0) > 0;
      syncLibraryButtons(busyNow);
      const finished = state.wasBusy && !busyNow;
      state.wasBusy = busyNow;
      if ((finished || state.refreshAfterWork) && !busyNow) {
        state.refreshAfterWork = false;
        if (state.libraryLoaded) {
          $("library-note").textContent = "";
          loadLibrary();
        }
      }
      if (state.view === "activity") pollLogs();
    } catch (err) {
      $("conn-note").hidden = false;
    }
  }

  async function pollLogs() {
    try {
      const response = await fetch("/api/logs?after=" + state.logSeq, { cache: "no-store" });
      if (!response.ok) return;
      appendLogs(await response.json());
    } catch (err) {
      /* conn-note is driven by pollStatus */
    }
  }

  // ---------- views + start ---------------------------------------------------

  const VIEWS = ["overview", "library", "activity"];

  function showView(name) {
    if (!VIEWS.includes(name)) name = "overview";
    state.view = name;
    for (const view of VIEWS) {
      $("view-" + view).hidden = view !== name;
      const tab = document.querySelector('.tab[data-view="' + view + '"]');
      if (view === name) tab.setAttribute("aria-current", "page");
      else tab.removeAttribute("aria-current");
    }
    history.replaceState(null, "", "#" + name);
    if (name === "activity") pollLogs();
    if (name === "library") {
      $("library-note").textContent = "Scanning the library…";
      loadLibrary();
    }
  }

  async function init() {
    $("run-button").addEventListener("click", requestRun);
    $("rescan-button").addEventListener("click", () => {
      $("library-note").textContent = "Scanning the library…";
      loadLibrary();
    });
    $("fetch-all-button").addEventListener("click", () => {
      if (!state.library) return;
      const paths = [];
      for (const artist of state.library.artists) paths.push(...artistMissingPaths(artist));
      fetchTracks(paths);
    });
    for (const tab of document.querySelectorAll(".tab")) {
      tab.addEventListener("click", () => showView(tab.dataset.view));
    }
    const initial = (location.hash || "").replace("#", "");
    showView(VIEWS.includes(initial) ? initial : "overview");
    await pollStatus();
    if (state.view === "activity") await pollLogs();
    state.pollTimer = setInterval(() => { pollStatus(); }, 2000);
  }

  document.addEventListener("DOMContentLoaded", init);


})();
