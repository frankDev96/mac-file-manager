const folderInput = document.getElementById("folder");
const recursiveInput = document.getElementById("recursive");
const statusEl = document.getElementById("status");
const tbody = document.getElementById("files");

function formatSize(bytes) {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 ** 2) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / 1024 ** 2).toFixed(1)} MB`;
}

async function loadFolder() {
  const folder = folderInput.value.trim();
  if (!folder) return;
  const params = new URLSearchParams({ folder, recursive: recursiveInput.checked ? "1" : "0" });
  statusEl.textContent = "Loading...";
  const res = await fetch(`/api/files?${params}`);
  const data = await res.json();
  if (!res.ok) {
    statusEl.textContent = data.error;
    tbody.innerHTML = "";
    return;
  }
  statusEl.textContent = `${data.length} files`;
  tbody.innerHTML = "";
  for (const f of data) {
    const tr = document.createElement("tr");
    [f.name, f.extension || "-", formatSize(f.size), f.modified].forEach((text) => {
      const td = document.createElement("td");
      td.textContent = text;
      tr.appendChild(td);
    });
    tbody.appendChild(tr);
  }
}

document.getElementById("load").addEventListener("click", loadFolder);
folderInput.addEventListener("keydown", (e) => {
  if (e.key === "Enter") loadFolder();
});
