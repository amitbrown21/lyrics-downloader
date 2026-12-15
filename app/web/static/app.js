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
    input.addEventListener("input", markDirty);
    input.addEventListener("change", markDirty);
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
      host.appendChild(row);
    }
    state.settingsDirty = false;
    $("save-button").disabled = true;
  }

  function markDirty() {
    state.settingsDirty = true;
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

  const VIEWS = ["overview", "activity", "settings"];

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
  }

  async function init() {
    $("run-button").addEventListener("click", requestRun);
    $("save-button").addEventListener("click", saveSettings);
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
