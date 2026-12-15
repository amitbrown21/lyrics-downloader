"use strict";

(function () {
  const $ = (id) => document.getElementById(id);

  const state = {
    view: "overview",
    status: null,
    fields: null,
    settingsDirty: false,
    logSeq: 0,
    pollTimer: null,
    library: null,
    libraryLoaded: false,
    wasBusy: false,
    refreshAfterWork: false,
    picker: { key: null, path: null, parent: null },
    dirtyFields: new Set(),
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

    const byKey = {};
    for (const field of state.fields || []) byKey[field.key] = field;
    $("s-music").textContent = byKey.music_dir ? byKey.music_dir.value : "—";
    $("s-interval").textContent = byKey.interval_hours ? fmtInterval(byKey.interval_hours.value) : "—";
    $("s-providers").textContent = byKey.providers ? byKey.providers.value.join(", ") : "—";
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

  // ---------- settings form --------------------------------------------------

  function buildControl(field, inputId) {
    let input;
    if (field.kind === "toggle") {
      input = document.createElement("input");
      input.type = "checkbox";
      input.checked = !!field.value;
    } else if (field.kind === "select") {
      input = document.createElement("select");
      for (const option of field.options || []) {
        const opt = document.createElement("option");
        opt.value = option;
        opt.textContent = option;
        if (option === field.value) opt.selected = true;
        input.appendChild(opt);
      }
    } else if (field.kind === "number") {
      input = document.createElement("input");
      input.type = "number";
      input.inputMode = "decimal";
      if (field.min != null) input.min = field.min;
      if (field.max != null) input.max = field.max;
      if (field.step != null) input.step = field.step;
      input.value = field.value;
    } else if (field.kind === "providers") {
      input = document.createElement("input");
      input.type = "text";
      input.autocomplete = "off";
      input.value = (field.value || []).join(", ");
    } else {
      input = document.createElement("input");
      input.type = "text";
      input.autocomplete = "off";
      input.value = field.value == null ? "" : field.value;
    }
    input.id = inputId;
    input.name = field.key;
    if (field.help) input.setAttribute("aria-describedby", inputId + "-help");
    input.addEventListener("input", () => markDirty(field.key));
    input.addEventListener("change", () => markDirty(field.key));
    return input;
  }

  function renderSettings(fields) {
    state.fields = fields;
    const host = $("settings-rows");
    host.replaceChildren();
    for (const field of fields) {
      const row = document.createElement("div");
      row.className = "set-row";

      const meta = document.createElement("div");
      meta.className = "set-meta";
      const label = document.createElement("label");
      label.className = "set-label";
      label.textContent = field.label;
      label.htmlFor = "set-" + field.key;
      meta.appendChild(label);
      if (field.help) {
        const help = document.createElement("span");
        help.className = "set-help";
        help.id = "set-" + field.key + "-help";
        help.textContent = field.help;
        meta.appendChild(help);
      }
      const source = document.createElement("span");
      source.className = "set-source" + (field.source === "saved" ? " is-saved" : "");
      source.textContent = field.source === "saved" ? "saved in console" : "from environment";
      meta.appendChild(source);

      const control = document.createElement("div");
      control.className = "set-control";
      control.appendChild(buildControl(field, "set-" + field.key));
      row.append(meta, control);
      if (field.key === "music_dir") {
        const browse = document.createElement("button");
        browse.type = "button";
        browse.className = "btn-quiet";
        browse.textContent = "Browse…";
        browse.addEventListener("click", () => togglePicker(field.key));
        control.appendChild(browse);
        const picker = document.createElement("div");
        picker.className = "picker";
        picker.id = "picker-" + field.key;
        picker.hidden = true;
        row.appendChild(picker);
      }
      host.appendChild(row);
    }
    state.picker.key = null;
    state.dirtyFields = new Set();
    state.settingsDirty = false;
    $("save-button").disabled = true;
  }

  function markDirty(key) {
    state.settingsDirty = true;
    if (key) state.dirtyFields.add(key);
    $("save-button").disabled = false;
    setNote("");
  }

  function setNote(text, tone) {
    const note = $("form-note");
    note.textContent = text;
    note.classList.remove("is-good", "is-bad");
    if (tone) note.classList.add(tone);
  }

  function collectSettings() {
    const updates = {};
    for (const field of state.fields || []) {
      if (!state.dirtyFields.has(field.key)) continue;
      const input = document.getElementById("set-" + field.key);
      if (!input) continue;
      if (field.kind === "toggle") updates[field.key] = input.checked;
      else if (field.kind === "number") updates[field.key] = Number(input.value);
      else updates[field.key] = input.value;
    }
    return updates;
  }

  async function saveSettings() {
    if (!state.settingsDirty) return;
    $("save-button").disabled = true;
    try {
      const response = await fetch("/api/settings", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(collectSettings()),
      });
      const payload = await response.json().catch(() => ({}));
      if (!response.ok) {
        setNote(payload.error || "Could not save settings", "is-bad");
        $("save-button").disabled = false;
        return;
      }
      renderSettings(payload.fields);
      setNote("Saved. Applies from the next cycle.", "is-good");
      pollStatus();
    } catch (err) {
      setNote("Could not reach the service.", "is-bad");
      $("save-button").disabled = false;
    }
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
        ". Pick a folder in Settings.";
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

  function togglePicker(fieldKey) {
    const panel = document.getElementById("picker-" + fieldKey);
    if (!panel) return;
    if (!panel.hidden && state.picker.key === fieldKey) {
      panel.hidden = true;
      state.picker.key = null;
      return;
    }
    closePickers();
    state.picker.key = fieldKey;
    panel.hidden = false;
    const input = document.getElementById("set-" + fieldKey);
    const start = (input && input.value) || "";
    loadPicker(fieldKey, start);
  }

  function closePickers() {
    for (const panel of document.querySelectorAll(".picker")) panel.hidden = true;
    state.picker.key = null;
  }

  async function loadPicker(fieldKey, path) {
    const panel = document.getElementById("picker-" + fieldKey);
    if (!panel) return;
    try {
      const response = await fetch("/api/fs?path=" + encodeURIComponent(path),
        { cache: "no-store" });
      const payload = await response.json().catch(() => ({}));
      if (!response.ok) {
        renderPickerError(panel, payload.error || "Could not read this folder");
        return;
      }
      renderPicker(fieldKey, panel, payload);
    } catch (err) {
      renderPickerError(panel, "Could not reach the service");
    }
  }

  function renderPickerError(panel, message) {
    const line = document.createElement("p");
    line.className = "picker-error";
    line.textContent = message;
    panel.replaceChildren(line);
  }

  function renderPicker(fieldKey, panel, listing) {
    state.picker.path = listing.path;
    state.picker.parent = listing.parent;
    panel.replaceChildren();

    const head = document.createElement("div");
    head.className = "picker-head";
    const pathLine = document.createElement("p");
    pathLine.className = "picker-path";
    pathLine.textContent = listing.path;
    const up = document.createElement("button");
    up.type = "button";
    up.className = "btn-quiet is-small";
    up.textContent = "Up";
    up.disabled = !listing.parent;
    up.addEventListener("click", () => loadPicker(fieldKey, listing.parent));
    const use = document.createElement("button");
    use.type = "button";
    use.className = "btn-quiet is-small";
    use.textContent = "Use this folder";
    use.addEventListener("click", () => chooseFolder(fieldKey));
    head.append(pathLine, up, use);
    panel.appendChild(head);

    const meta = document.createElement("p");
    meta.className = "picker-meta";
    const audioText = listing.audio_here === 0
      ? "No audio files here"
      : listing.audio_here + (listing.audio_here === 1 ? " audio file here" : " audio files here");
    meta.textContent = audioText + (listing.truncated ? " · list truncated" : "");
    panel.appendChild(meta);

    if (listing.dirs.length === 0) {
      const line = document.createElement("p");
      line.className = "picker-meta";
      line.textContent = "No subfolders";
      panel.appendChild(line);
      return;
    }
    const list = document.createElement("ul");
    list.className = "picker-list";
    for (const dir of listing.dirs) {
      const item = document.createElement("li");
      const button = document.createElement("button");
      button.type = "button";
      button.className = "picker-dir";
      const name = document.createElement("span");
      name.textContent = dir.name;
      const count = document.createElement("span");
      count.className = "count";
      const parts = [];
      if (dir.audio > 0) parts.push(dir.audio + (dir.audio === 1 ? " track" : " tracks"));
      if (dir.dirs > 0) parts.push(dir.dirs + (dir.dirs === 1 ? " folder" : " folders"));
      count.textContent = parts.length ? parts.join(" · ") : "empty";
      button.append(name, count);
      button.addEventListener("click", () => loadPicker(fieldKey, dir.path));
      item.appendChild(button);
      list.appendChild(item);
    }
    panel.appendChild(list);
  }

  function chooseFolder(fieldKey) {
    const input = document.getElementById("set-" + fieldKey);
    const panel = document.getElementById("picker-" + fieldKey);
    if (!input || !state.picker.path) return;
    input.value = state.picker.path;
    if (panel) panel.hidden = true;
    state.picker.key = null;
    markDirty(fieldKey);
    setNote("Folder chosen — save changes to apply.");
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

  async function loadSettings() {
    const response = await fetch("/api/settings", { cache: "no-store" });
    if (!response.ok) throw new Error("settings " + response.status);
    renderSettings((await response.json()).fields);
  }

  // ---------- views + start ---------------------------------------------------

  const VIEWS = ["overview", "library", "activity", "settings"];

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
    $("save-button").addEventListener("click", saveSettings);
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
    $("settings-form").addEventListener("keydown", (event) => {
      if (event.key === "Enter" && event.target.tagName === "INPUT" && state.settingsDirty) {
        event.preventDefault();
        saveSettings();
      }
    });
    for (const tab of document.querySelectorAll(".tab")) {
      tab.addEventListener("click", () => showView(tab.dataset.view));
    }
    const initial = (location.hash || "").replace("#", "");
    showView(VIEWS.includes(initial) ? initial : "overview");
    try {
      await loadSettings();
    } catch (err) {
      /* the status poll surfaces connectivity */
    }
    await pollStatus();
    if (state.view === "activity") await pollLogs();
    state.pollTimer = setInterval(() => { pollStatus(); }, 2000);
  }

  document.addEventListener("DOMContentLoaded", init);


})();
