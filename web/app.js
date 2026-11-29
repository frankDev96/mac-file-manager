const folderInput = document.getElementById("folder");
const recursiveInput = document.getElementById("recursive");
const statusEl = document.getElementById("status");
const tbody = document.getElementById("files");
const selectAll = document.getElementById("select-all");
const selectionCount = document.getElementById("selection-count");
const prefixBtn = document.getElementById("prefix");
const thumbBtn = document.getElementById("thumbnail");
const lyricsBtn = document.getElementById("lyrics");

const MUSIC_EXT = new Set(["mp3", "m4a", "mp4", "flac", "ogg"]);

let files = [];            // rows from /api/files, already sorted by name
const selected = new Set(); // selected file paths

function setStatus(text, kind = "") {
  statusEl.textContent = text;
  statusEl.className = `status${kind ? ` ${kind}` : ""}`;
}

function formatSize(bytes) {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 ** 2) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / 1024 ** 2).toFixed(1)} MB`;
}

// Corrupt files are listed but can never be selected for an action.
function selectableFiles() {
  return files.filter((f) => !f.corrupt);
}

function selectedFiles() {
  return files.filter((f) => selected.has(f.path) && !f.corrupt);
}

function isMusic(f) {
  return MUSIC_EXT.has(f.extension);
}

function updateButtons() {
  const sel = selectedFiles();
  const n = sel.length;
  prefixBtn.disabled = n === 0;
  thumbBtn.disabled = !sel.some(isMusic);
  lyricsBtn.disabled = !(n === 1 && isMusic(sel[0]));
  selectionCount.textContent = n ? `${n} selected` : "";
  const selectable = selectableFiles().length;
  selectAll.checked = selectable > 0 && n === selectable;
  selectAll.indeterminate = n > 0 && n < selectable;
}

// Name sort, A to Z when sortAsc is true, Z to A otherwise. Applied on every render.
let sortAsc = true;
const sortBtn = document.getElementById("sort");

// Corrupt files always come first, then the normal files in the chosen name order.
function sortedFiles() {
  const dir = sortAsc ? 1 : -1;
  return [...files].sort((a, b) => {
    if (a.corrupt !== b.corrupt) return a.corrupt ? -1 : 1;
    return dir * a.name.localeCompare(b.name, undefined, { sensitivity: "base", numeric: true });
  });
}

function updateSortButton() {
  sortBtn.textContent = sortAsc ? "Sort A→Z" : "Sort Z→A";
}

function render() {
  tbody.innerHTML = "";
  for (const f of sortedFiles()) {
    const tr = document.createElement("tr");
    const cb = document.createElement("input");
    cb.type = "checkbox";
    cb.checked = selected.has(f.path) && !f.corrupt;
    cb.disabled = !!f.corrupt;
    tr.classList.toggle("is-corrupt", !!f.corrupt);
    if (f.corrupt) tr.title = "Corrupted file: cannot be used for actions";
    cb.addEventListener("change", () => {
      cb.checked ? selected.add(f.path) : selected.delete(f.path);
      tr.classList.toggle("is-selected", cb.checked);
      updateButtons();
    });
    tr.classList.toggle("is-selected", cb.checked);
    const tdCheck = document.createElement("td");
    tdCheck.className = "check-col";
    tdCheck.appendChild(cb);
    tr.appendChild(tdCheck);

    [f.name, f.extension || "-", formatSize(f.size), f.modified].forEach((text) => {
      const td = document.createElement("td");
      td.textContent = text;
      tr.appendChild(td);
    });
    tbody.appendChild(tr);
  }
  updateButtons();
}

selectAll.addEventListener("change", () => {
  selected.clear();
  if (selectAll.checked) selectableFiles().forEach((f) => selected.add(f.path));
  render();
});

const progressEl = document.getElementById("progress");
const progressFill = document.getElementById("progress-fill");

function showProgress(done, total) {
  progressEl.classList.remove("hidden");
  progressFill.style.width = total ? `${Math.round((done / total) * 100)}%` : "0%";
}

function hideProgress() {
  progressEl.classList.add("hidden");
  progressFill.style.width = "0%";
}

function showFiles(list) {
  files = list;
  const existing = new Set(files.map((f) => f.path));
  for (const p of [...selected]) if (!existing.has(p)) selected.delete(p);
  setStatus(`${files.length} files`);
  render();
}

// Scans the folder via /api/scan (Server-Sent Events). The progress bar fills as each file is checked.
// Resolves when the list is shown (or the scan failed).
function loadFolder() {
  const folder = folderInput.value.trim();
  if (!folder) return Promise.resolve();
  const params = new URLSearchParams({ folder, recursive: recursiveInput.checked ? "1" : "0" });
  setStatus("Scanning...");
  showProgress(0, 0);
  return new Promise((resolve) => {
    const es = new EventSource(`/api/scan?${params}`);
    const finish = () => { es.close(); resolve(); };
    es.onmessage = (ev) => {
      const data = JSON.parse(ev.data);
      if (data.error) {
        hideProgress();
        setStatus(data.error, "error");
        files = [];
        selected.clear();
        render();
        return finish();
      }
      if (data.files) {
        hideProgress();
        showFiles(data.files);
        return finish();
      }
      showProgress(data.done, data.total);
      setStatus(`Scanning ${data.done} of ${data.total} files...`);
    };
    es.onerror = () => {
      hideProgress();
      setStatus("Scan failed", "error");
      finish();
    };
  });
}

// Opens the typed folder in Finder and shows it in the read-only box.
// Shows the Finder folder picker; the chosen folder fills the path box and the read-only box, then loads.
async function openFolder() {
  const res = await fetch("/api/choose-folder", { method: "POST" });
  const data = await res.json();
  if (!res.ok) {
    setStatus(data.error || "Could not open folder picker", "error");
    return;
  }
  if (data.cancelled || !data.folder) return;
  folderInput.value = data.folder;
  document.getElementById("opened-folder").value = data.folder;
  await loadFolder();
}

// ---------- Confirm dialog ----------

const CONFIRM_PAGE_SIZE = 10;

// Paged confirm popup. items: [{old, new}]. Continue appears only on the last page.
function confirmAction({ title, summary, items = [], note = "", canConfirm = true }) {
  return new Promise((resolve) => {
    const modal = document.getElementById("confirm-modal");
    const list = document.getElementById("confirm-list");
    const pageLabel = document.getElementById("confirm-page");
    const prevBtn = document.getElementById("confirm-prev");
    const nextBtn = document.getElementById("confirm-next");
    const okBtn = document.getElementById("confirm-ok");
    const cancelBtn = document.getElementById("confirm-cancel");
    const pager = document.querySelector(".pager");
    const pages = Math.max(1, Math.ceil(items.length / CONFIRM_PAGE_SIZE));
    let page = 0;

    document.getElementById("confirm-title").textContent = title;
    document.getElementById("confirm-summary").textContent = summary;
    document.getElementById("confirm-note").textContent = note;

    const draw = () => {
      list.innerHTML = "";
      if (!items.length) {
        const li = document.createElement("li");
        li.textContent = note ? "No files to rename." : "Nothing to change.";
        list.appendChild(li);
      }
      for (const it of items.slice(page * CONFIRM_PAGE_SIZE, (page + 1) * CONFIRM_PAGE_SIZE)) {
        const li = document.createElement("li");
        li.textContent = `${it.old}  →  ${it.new}`;
        list.appendChild(li);
      }
      pager.classList.toggle("hidden", pages <= 1);
      pageLabel.textContent = `Page ${page + 1} of ${pages}`;
      prevBtn.disabled = page === 0;
      nextBtn.disabled = page >= pages - 1;
      okBtn.classList.toggle("hidden", page < pages - 1 || !canConfirm);
    };

    const finish = (ok) => {
      modal.classList.add("hidden");
      resolve(ok);
    };
    prevBtn.onclick = () => { if (page > 0) { page--; draw(); } };
    nextBtn.onclick = () => { if (page < pages - 1) { page++; draw(); } };
    okBtn.onclick = () => finish(true);
    cancelBtn.onclick = () => finish(false);

    draw();
    modal.classList.remove("hidden");
  });
}

async function preview(action, extra = {}) {
  const res = await fetch("/api/preview", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ action, paths: selectedFiles().map((f) => f.path), ...extra }),
  });
  return res.json();
}

async function askConfirm(action, title, extra) {
  const p = await preview(action, extra);
  if (p.error) {
    setStatus(p.error, "error");
    return false;
  }
  const skippedList = p.skipped || [];
  const unchangedList = p.unchanged || [];
  const note = skippedList.length
    ? action === "thumbnail"
      ? `${skippedList.length} not supported (OGG): ${skippedList.join(", ")}`
      : `${skippedList.length} skipped (no number in name): ${skippedList.join(", ")}`
    : "";
  // Every selected file is listed: changes first, then already-named files marked as such.
  const items = [
    ...(p.items || []),
    ...unchangedList.map((name) => ({ old: name, new: "(already named)" })),
  ];
  const summary = action === "prefix"
    ? (p.count === 0
      ? "Nothing to change."
      : `${p.selected} selected: ${p.count} will change, ${unchangedList.length} already named, ${skippedList.length} skipped`)
    : `This will change ${p.count} file(s).`;
  return confirmAction({
    title,
    summary,
    items,
    note,
    canConfirm: p.count > 0,
  });
}

// ---------- Actions ----------

async function prefixFiles() {
  if (!selected.size) return;
  if (!(await askConfirm("prefix", "Rename selected files?"))) return;
  setStatus("Renaming...");
  const res = await fetch("/api/prefix", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ paths: selectedFiles().map((f) => f.path) }),
  });
  const data = await res.json();
  await loadFolder();
  if (res.ok) {
    let text = `Renamed ${data.renamed} files`;
    if (data.skipped?.length) text += `, ${data.skipped.length} skipped (no number in name)`;
    if (data.warning) text += `. ${data.warning}`;
    setStatus(text, data.warning ? "" : "success");
  } else if (data.renamed) {
    setStatus(`${data.error} (${data.renamed} renamed)`, "error");
  } else {
    setStatus(data.error, "error");
  }
}

async function removeThumbnails() {
  if (!(await askConfirm("thumbnail", "Remove embedded thumbnails?"))) return;
  setStatus("Removing thumbnails...");
  const res = await fetch("/api/music/remove-thumbnail", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ paths: selectedFiles().map((f) => f.path) }),
  });
  const data = await res.json();
  if (!res.ok) {
    const names = (data.failed || []).map((f) => `${f.name} (${f.error})`).join("; ");
    setStatus(`${data.error}${names ? `: ${names}` : ""}`, "error");
  } else {
    setStatus(`Removed cover art from ${data.removed} file(s)`, "success");
  }
  await loadFolder();
}

function openLyrics() {
  const [f] = selectedFiles();
  if (!f) return;
  document.getElementById("lyrics-file").textContent = f.name;
  document.getElementById("lyrics-text").value = "";
  document.getElementById("lyrics-modal").classList.remove("hidden");
}

function closeLyrics() {
  document.getElementById("lyrics-modal").classList.add("hidden");
}

async function saveLyrics() {
  const [f] = selectedFiles();
  if (!f) return;
  const text = document.getElementById("lyrics-text").value;
  const ok = await askConfirm("lyrics", "Embed lyrics?", { text });
  if (!ok) return;
  const res = await fetch("/api/music/lyrics", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ paths: [f.path], text }),
  });
  const data = await res.json();
  if (!res.ok) {
    setStatus(data.error, "error");
    return;
  }
  closeLyrics();
  setStatus(`Lyrics saved to ${f.name}`, "success");
}

// ---------- History ----------

async function openHistory() {
  const res = await fetch("/api/history");
  const ops = await res.json();
  const list = document.getElementById("history-list");
  list.innerHTML = "";
  if (!ops.length) {
    list.innerHTML = '<li class="status">No history yet.</li>';
  }
  for (const op of ops) {
    const li = document.createElement("li");
    const info = document.createElement("span");
    info.textContent = `${op.time} · ${op.label} (${op.count})`;
    li.appendChild(info);
    const btn = document.createElement("button");
    btn.textContent = op.reverted ? "Reverted" : "Revert";
    btn.disabled = op.reverted;
    btn.addEventListener("click", () => confirmRevert(op));
    li.appendChild(btn);
    list.appendChild(li);
  }
  document.getElementById("history-modal").classList.remove("hidden");
}

// Shows every change the revert will make (paged), and reverts only after Continue.
async function confirmRevert(op) {
  const res = await fetch(`/api/history/${op.id}/changes`);
  const items = await res.json();
  if (!res.ok) {
    setStatus(items.error, "error");
    return;
  }
  const ok = await confirmAction({
    title: `Revert "${op.label}"?`,
    summary: `This will undo ${items.length} change(s).`,
    items,
  });
  if (ok) await revertOp(op.id);
}

async function revertOp(id) {
  const res = await fetch(`/api/history/${id}/revert`, { method: "POST" });
  const data = await res.json();
  if (!res.ok) {
    setStatus(data.error, "error");
    return;
  }
  setStatus("Reverted", "success");
  await loadFolder();
  await openHistory();
}

// ---------- Wiring ----------

document.getElementById("load").addEventListener("click", loadFolder);
document.getElementById("open-folder").addEventListener("click", openFolder);
sortBtn.addEventListener("click", () => {
  sortAsc = !sortAsc;
  updateSortButton();
  render();
});
updateSortButton();
prefixBtn.addEventListener("click", prefixFiles);
thumbBtn.addEventListener("click", removeThumbnails);
lyricsBtn.addEventListener("click", openLyrics);
document.getElementById("lyrics-cancel").addEventListener("click", closeLyrics);
document.getElementById("lyrics-save").addEventListener("click", saveLyrics);
document.getElementById("history-btn").addEventListener("click", openHistory);
document.getElementById("history-close").addEventListener("click", () =>
  document.getElementById("history-modal").classList.add("hidden")
);
folderInput.addEventListener("keydown", (e) => {
  if (e.key === "Enter") loadFolder();
});
updateButtons();
