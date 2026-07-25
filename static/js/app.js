/**
 * Video Captioner — Frontend Application
 * Handles file upload, job polling, caption preview, and downloads.
 */

// ── State ──────────────────────────────────────────────────────
let selectedFile = null;
let selectedMode = null;
let currentJobId = null;
let pollInterval = null;
let allSegments  = [];
let originalSegments = [];
const appearance = { style: "classic", font: "Inter", animation: "fade", size: "medium" };
const SIZE_KEYS = ["small", "medium", "large", "xlarge"];
const SIZE_LABELS = ["Small", "Medium", "Large", "Extra Large"];

// Ordered list of pipeline stages (matches backend JobStatus values)
const STAGES = [
  "extracting_audio",
  "transcribing",
  "correcting",
  "translating",
  "rendering_video",
];

// ── DOM refs ───────────────────────────────────────────────────
const dropZone      = document.getElementById("drop-zone");
const fileInput     = document.getElementById("file-input");
const filePreview   = document.getElementById("file-preview");
const fileName      = document.getElementById("file-name");
const fileSize      = document.getElementById("file-size");
const fileRemove    = document.getElementById("file-remove");
const modeGrid      = document.getElementById("mode-grid");
const submitBtn     = document.getElementById("submit-btn");
const submitLabel   = document.getElementById("submit-label");
const submitSpinner = document.getElementById("submit-spinner");

const idleState     = document.getElementById("idle-state");
const progressState = document.getElementById("progress-state");
const errorState    = document.getElementById("error-state");
const resultState   = document.getElementById("result-state");

const progressBar   = document.getElementById("progress-bar");
const progressPct   = document.getElementById("progress-pct");
const progressMsg   = document.getElementById("progress-msg");
const errorMsg      = document.getElementById("error-msg");
const retryBtn      = document.getElementById("retry-btn");
const newJobBtn     = document.getElementById("new-job-btn");

const dlVideo       = document.getElementById("dl-video");
const dlSrt         = document.getElementById("dl-srt");
const dlVtt         = document.getElementById("dl-vtt");

const captionTbody  = document.getElementById("caption-tbody");
const searchInput   = document.getElementById("preview-search");
const styleGrid     = document.getElementById("style-grid");
const captionFont   = document.getElementById("caption-font");
const captionAnimation = document.getElementById("caption-animation");
const captionSize   = document.getElementById("caption-size");
const previewCaption = document.getElementById("preview-caption");
const previewMeta   = document.getElementById("preview-meta");
const sizeValue     = document.getElementById("size-value");
const qualityNote   = document.getElementById("quality-note");
const saveEditsBtn  = document.getElementById("save-edits-btn");
const resetEditsBtn = document.getElementById("reset-edits-btn");
const editStatus    = document.getElementById("edit-status");

// ── Initialisation ─────────────────────────────────────────────
async function init() {
  await loadModes();
  setupDragDrop();
  setupFileInput();
  setupSearch();
  setupCaptionDesigner();
  retryBtn.addEventListener("click", resetToUpload);
  newJobBtn.addEventListener("click", resetToUpload);
  submitBtn.addEventListener("click", startJob);
  fileRemove.addEventListener("click", clearFile);
  saveEditsBtn.addEventListener("click", saveCaptionEdits);
  resetEditsBtn.addEventListener("click", resetCaptionEdits);
}

function setupCaptionDesigner() {
  styleGrid.addEventListener("click", event => {
    const button = event.target.closest("[data-style]");
    if (!button) return;
    appearance.style = button.dataset.style;
    document.querySelectorAll(".style-card").forEach(card => card.classList.toggle("selected", card === button));
    updateDesignerPreview();
  });
  captionFont.addEventListener("change", () => { appearance.font = captionFont.value; updateDesignerPreview(); });
  captionAnimation.addEventListener("change", () => { appearance.animation = captionAnimation.value; updateDesignerPreview(); });
  captionSize.addEventListener("input", () => {
    const index = Number(captionSize.value);
    appearance.size = SIZE_KEYS[index];
    sizeValue.textContent = SIZE_LABELS[index];
    updateDesignerPreview();
  });
  updateDesignerPreview();
}

function updateDesignerPreview() {
  const style = appearance.style;
  previewCaption.className = `preview-caption style-${style} animation-${appearance.animation} size-${appearance.size}`;
  previewCaption.style.fontFamily = `'${appearance.font}', Inter, sans-serif`;
  const labels = { classic: "Classic", studio: "Studio", creator: "Creator", neon: "Neon", minimal: "Minimal", fade: "Soft Fade", pop: "Pop In", rise: "Rise", none: "Static" };
  previewMeta.textContent = `${labels[style]} · ${appearance.font} · ${SIZE_LABELS[SIZE_KEYS.indexOf(appearance.size)]} · ${labels[appearance.animation]}`;
}

// ── Load caption modes from API ────────────────────────────────
async function loadModes() {
  try {
    const res  = await fetch("/api/v1/modes");
    const data = await res.json();
    modeGrid.innerHTML = "";

    data.modes.forEach(mode => {
      const card = document.createElement("div");
      card.className = "mode-card";
      card.dataset.id = mode.id;
      card.textContent = mode.label;
      card.addEventListener("click", () => selectMode(mode.id));
      modeGrid.appendChild(card);
    });
  } catch (e) {
    modeGrid.innerHTML = `<p style="color:var(--error);font-size:.85rem">Failed to load modes — is the server running?</p>`;
  }
}

function selectMode(modeId) {
  selectedMode = modeId;
  document.querySelectorAll(".mode-card").forEach(c => {
    c.classList.toggle("selected", c.dataset.id === modeId);
  });
  updateSubmitState();
}

// ── File handling ──────────────────────────────────────────────
function setupDragDrop() {
  dropZone.addEventListener("click", () => fileInput.click());

  ["dragenter", "dragover"].forEach(e => {
    dropZone.addEventListener(e, ev => {
      ev.preventDefault();
      dropZone.classList.add("drag-over");
    });
  });

  ["dragleave", "drop"].forEach(e => {
    dropZone.addEventListener(e, ev => {
      ev.preventDefault();
      dropZone.classList.remove("drag-over");
    });
  });

  dropZone.addEventListener("drop", ev => {
    const file = ev.dataTransfer.files[0];
    if (file) setFile(file);
  });
}

function setupFileInput() {
  fileInput.addEventListener("change", () => {
    if (fileInput.files[0]) setFile(fileInput.files[0]);
  });
}

function setFile(file) {
  selectedFile = file;
  fileName.textContent = file.name;
  fileSize.textContent = formatBytes(file.size);
  filePreview.classList.remove("hidden");
  dropZone.classList.add("hidden");
  updateSubmitState();
}

function clearFile() {
  selectedFile = null;
  fileInput.value = "";
  filePreview.classList.add("hidden");
  dropZone.classList.remove("hidden");
  updateSubmitState();
}

function updateSubmitState() {
  submitBtn.disabled = !(selectedFile && selectedMode);
}

// ── Job submission ─────────────────────────────────────────────
async function startJob() {
  if (!selectedFile || !selectedMode) return;

  submitLabel.textContent = "Uploading…";
  submitSpinner.classList.remove("hidden");
  submitBtn.disabled = true;

  const form = new FormData();
  form.append("file", selectedFile);
  form.append("caption_mode", selectedMode);
  form.append("caption_style", appearance.style);
  form.append("caption_font", appearance.font);
  form.append("caption_animation", appearance.animation);
  form.append("caption_size", appearance.size);

  try {
    const res  = await fetch("/api/v1/upload", { method: "POST", body: form });
    const data = await res.json();

    if (!res.ok) throw new Error(data.detail || "Upload failed");

    currentJobId = data.job_id;
    showProgress();
    startPolling();
  } catch (err) {
    submitLabel.textContent = "Generate Captions";
    submitSpinner.classList.add("hidden");
    submitBtn.disabled = false;
    showError(err.message);
  }
}

// ── Polling ────────────────────────────────────────────────────
function startPolling() {
  stopPolling();
  pollInterval = setInterval(pollJob, 2000);
}

function stopPolling() {
  if (pollInterval) {
    clearInterval(pollInterval);
    pollInterval = null;
  }
}

async function pollJob() {
  if (!currentJobId) return;
  try {
    const res  = await fetch(`/api/v1/jobs/${currentJobId}`);
    const data = await res.json();

    updateProgress(data);

    if (data.status === "completed") {
      stopPolling();
      showResult(data);
    } else if (data.status === "failed") {
      stopPolling();
      showError(data.error || "Unknown error");
    }
  } catch (e) {
    console.error("Poll error:", e);
  }
}

// ── UI state transitions ───────────────────────────────────────
function showProgress() {
  idleState.classList.add("hidden");
  errorState.classList.add("hidden");
  resultState.classList.add("hidden");
  progressState.classList.remove("hidden");
}

function updateProgress(data) {
  const pct = data.progress || 0;
  progressBar.style.width = pct + "%";
  progressPct.textContent = pct + "%";
  progressMsg.textContent = data.message || "";

  // Highlight active stage
  STAGES.forEach(stage => {
    const el = document.querySelector(`[data-stage="${stage}"]`);
    if (!el) return;
    const stageOrder  = STAGES.indexOf(stage);
    const activeOrder = STAGES.indexOf(data.status);
    if (stageOrder < activeOrder) {
      el.className = "stage done";
      el.querySelector(".stage-icon").textContent = "✅";
    } else if (stage === data.status) {
      el.className = "stage active";
    } else {
      el.className = "stage";
    }
  });
}

function showResult(data) {
  progressState.classList.add("hidden");
  resultState.classList.remove("hidden");

  // Download links
  dlVideo.href = `/api/v1/download/${data.id}/video`;
  dlSrt.href   = `/api/v1/download/${data.id}/srt`;
  dlVtt.href   = `/api/v1/download/${data.id}/vtt`;

  // Caption preview
  allSegments = data.preview_segments || [];
  originalSegments = JSON.parse(JSON.stringify(allSegments));
  renderCaptionTable(allSegments);
  renderQualityNote(data.quality_summary);
  updateEditStatus("You can edit the caption text before saving.");

  submitLabel.textContent = "Generate Captions";
  submitSpinner.classList.add("hidden");
}

function renderQualityNote(summary) {
  if (!qualityNote) return;
  if (!summary || !summary.has_warning) {
    qualityNote.classList.add("hidden");
    qualityNote.textContent = "";
    return;
  }

  const avg = summary.average_confidence == null ? "n/a" : `${summary.average_confidence}%`;
  const lowest = summary.lowest_confidence == null ? "n/a" : `${summary.lowest_confidence}%`;
  qualityNote.textContent = `Transcription quality note: average confidence ${avg}, lowest ${lowest}, ${summary.low_confidence_segments} segment(s) may need review.`;
  qualityNote.classList.remove("hidden");
}

function updateEditStatus(message, isError = false) {
  if (!editStatus) return;
  editStatus.textContent = message || "";
  editStatus.classList.toggle("hidden", !message);
  editStatus.style.color = isError ? "var(--error)" : "var(--text-muted)";
}

function showError(msg) {
  progressState.classList.add("hidden");
  resultState.classList.add("hidden");
  idleState.classList.add("hidden");
  errorState.classList.remove("hidden");
  errorMsg.textContent = msg;
}

function resetToUpload() {
  stopPolling();
  currentJobId = null;
  allSegments  = [];
  originalSegments = [];
  if (qualityNote) {
    qualityNote.classList.add("hidden");
    qualityNote.textContent = "";
  }
  updateEditStatus("");

  errorState.classList.add("hidden");
  resultState.classList.add("hidden");
  progressState.classList.add("hidden");
  idleState.classList.remove("hidden");

  submitLabel.textContent = "Generate Captions";
  submitSpinner.classList.add("hidden");
  submitBtn.disabled = false;

  clearFile();
}

// ── Caption table ──────────────────────────────────────────────
function renderCaptionTable(segments) {
  captionTbody.innerHTML = "";
  const query = (searchInput.value || "").toLowerCase();

  const indexed = segments.map((seg, index) => ({ seg, index }));
  const filtered = query
    ? indexed.filter(item => item.seg.text.toLowerCase().includes(query))
    : indexed;

  filtered.forEach((item, i) => {
    const seg = item.seg;
    const tr = document.createElement("tr");
    const textCell = document.createElement("td");
    const textarea = document.createElement("textarea");
    textarea.className = "caption-textarea";
    textarea.dataset.index = String(item.index);
    textarea.value = seg.text;
    textarea.addEventListener("input", () => {
      allSegments[item.index].text = textarea.value;
    });
    textCell.appendChild(textarea);

    tr.appendChild(makeCell("caption-idx", String(i + 1)));
    tr.appendChild(makeCell("ts", formatTime(seg.start)));
    tr.appendChild(makeCell("ts", formatTime(seg.end)));
    tr.appendChild(makeCell("ts", seg.speaker || "—"));
    tr.appendChild(textCell);
    captionTbody.appendChild(tr);
  });

  if (filtered.length === 0) {
    captionTbody.innerHTML = `<tr><td colspan="5" style="text-align:center;color:var(--text-muted);padding:20px">No results</td></tr>`;
  }
}

function setupSearch() {
  searchInput.addEventListener("input", () => renderCaptionTable(allSegments));
}

function makeCell(className, text) {
  const td = document.createElement("td");
  td.className = className;
  td.textContent = text;
  return td;
}

function collectEditedSegments() {
  return allSegments
    .map(seg => ({
      start: seg.start,
      end: seg.end,
      text: seg.text.trim(),
    }))
    .filter(seg => seg.text);
}

async function saveCaptionEdits() {
  if (!currentJobId) return;
  try {
    updateEditStatus("Saving edits and re-rendering the video…");
    saveEditsBtn.disabled = true;
    resetEditsBtn.disabled = true;
    const res = await fetch(`/api/v1/jobs/${currentJobId}/captions`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ segments: collectEditedSegments() }),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "Failed to save edits");
    updateEditStatus(data.message || "Edits saved.");
    startPolling();
  } catch (err) {
    updateEditStatus(err.message, true);
  } finally {
    saveEditsBtn.disabled = false;
    resetEditsBtn.disabled = false;
  }
}

function resetCaptionEdits() {
  if (!originalSegments.length) return;
  allSegments = JSON.parse(JSON.stringify(originalSegments));
  renderCaptionTable(allSegments);
  updateEditStatus("Changes reset.");
}

// ── Helpers ────────────────────────────────────────────────────
function formatBytes(bytes) {
  if (bytes < 1024) return bytes + " B";
  if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + " KB";
  return (bytes / (1024 * 1024)).toFixed(1) + " MB";
}

function formatTime(s) {
  const h   = Math.floor(s / 3600);
  const m   = Math.floor((s % 3600) / 60);
  const sec = Math.floor(s % 60);
  const ms  = Math.round((s % 1) * 1000);
  return `${pad(h)}:${pad(m)}:${pad(sec)},${pad(ms, 3)}`;
}

function pad(n, len = 2) { return String(n).padStart(len, "0"); }

function escapeHtml(str) {
  return str
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;");
}

// ── Boot ───────────────────────────────────────────────────────
init();
