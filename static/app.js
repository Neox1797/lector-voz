const state = {
  doc: null,
  currentIndex: 0,
  isPlaying: false,
  voices: [],
  selectedVoice: localStorage.getItem("lectorvoz_voice") || "",
  speed: parseFloat(localStorage.getItem("lectorvoz_speed") || "1"),
  theme: localStorage.getItem("lectorvoz_theme") || "dark",
  fontSize: parseInt(localStorage.getItem("lectorvoz_font_size") || "18", 10),
  audio: new Audio(),
  audioCache: new Map(),
  prefetching: new Set(),
  playToken: 0,
};

// Elementos del DOM
const fileInput = document.getElementById("fileInput");
const dropFileInput = document.getElementById("dropFileInput");
const dropzone = document.getElementById("dropzone");
const uploadStatus = document.getElementById("uploadStatus");
const readerSection = document.getElementById("readerSection");
const docTitle = document.getElementById("docTitle");
const docMeta = document.getElementById("docMeta");
const chunksContainer = document.getElementById("chunksContainer");
const jumpPageInput = document.getElementById("jumpPageInput");
const jumpPageBtn = document.getElementById("jumpPageBtn");

const tabFileBtn = document.getElementById("tabFileBtn");
const tabPasteBtn = document.getElementById("tabPasteBtn");
const panelFile = document.getElementById("panelFile");
const panelPaste = document.getElementById("panelPaste");
const inlineTitleInput = document.getElementById("inlineTitleInput");
const inlinePasteInput = document.getElementById("inlinePasteInput");
const inlineCharCount = document.getElementById("inlineCharCount");
const inlinePasteBtn = document.getElementById("inlinePasteBtn");

const fontDecBtn = document.getElementById("fontDecBtn");
const fontIncBtn = document.getElementById("fontIncBtn");
const themeButtons = document.querySelectorAll(".theme-btn");

const playerBar = document.getElementById("playerBar");
const progressSlider = document.getElementById("progressSlider");
const playerStatusBadge = document.getElementById("playerStatusBadge");
const playerStatusText = document.getElementById("playerStatusText");
const eqBars = document.getElementById("eqBars");
const playerLocation = document.getElementById("playerLocation");
const playerPct = document.getElementById("playerPct");
const playPauseBtn = document.getElementById("playPauseBtn");
const prevBtn = document.getElementById("prevBtn");
const nextBtn = document.getElementById("nextBtn");
const speedSelect = document.getElementById("speedSelect");

const voiceSelect = document.getElementById("voiceSelect");
const openVoicesBtn = document.getElementById("openVoicesBtn");
const closeVoicesBtn = document.getElementById("closeVoicesBtn");
const voicesModal = document.getElementById("voicesModal");
const voicesList = document.getElementById("voicesList");

const openExportBtn = document.getElementById("openExportBtn");
const closeExportBtn = document.getElementById("closeExportBtn");
const exportModal = document.getElementById("exportModal");
const exportStart = document.getElementById("exportStart");
const exportEnd = document.getElementById("exportEnd");
const exportHint = document.getElementById("exportHint");
const confirmExportBtn = document.getElementById("confirmExportBtn");
const exportStatus = document.getElementById("exportStatus");

const openPasteBtn = document.getElementById("openPasteBtn");
const closePasteBtn = document.getElementById("closePasteBtn");
const pasteModal = document.getElementById("pasteModal");
const pasteTitleInput = document.getElementById("pasteTitleInput");
const modalPasteInput = document.getElementById("modalPasteInput");
const confirmPasteBtn = document.getElementById("confirmPasteBtn");
const pasteStatus = document.getElementById("pasteStatus");

const homeBtn = document.getElementById("homeBtn");
const brandHomeBtn = document.getElementById("brandHomeBtn");

// Inicialización
speedSelect.value = String(state.speed);
applyTheme(state.theme);
applyFontSize(state.fontSize);
loadVoices();

function applyTheme(theme) {
  state.theme = theme;
  document.documentElement.setAttribute("data-theme", theme);
  localStorage.setItem("lectorvoz_theme", theme);
  themeButtons.forEach((btn) => {
    btn.classList.toggle("active", btn.dataset.theme === theme);
  });
}

function applyFontSize(size) {
  state.fontSize = Math.max(14, Math.min(26, size));
  chunksContainer.style.setProperty("--reader-font-size", `${state.fontSize}px`);
  localStorage.setItem("lectorvoz_font_size", String(state.fontSize));
}

themeButtons.forEach((btn) => {
  btn.addEventListener("click", () => applyTheme(btn.dataset.theme));
});

fontDecBtn.addEventListener("click", () => applyFontSize(state.fontSize - 1));
fontIncBtn.addEventListener("click", () => applyFontSize(state.fontSize + 1));

// Tabs pantalla inicial
tabFileBtn.addEventListener("click", () => {
  tabFileBtn.classList.add("active");
  tabPasteBtn.classList.remove("active");
  panelFile.classList.remove("hidden");
  panelPaste.classList.add("hidden");
});

tabPasteBtn.addEventListener("click", () => {
  tabPasteBtn.classList.add("active");
  tabFileBtn.classList.remove("active");
  panelPaste.classList.remove("hidden");
  panelFile.classList.add("hidden");
  inlinePasteInput.focus();
});

inlinePasteInput.addEventListener("input", () => {
  const len = inlinePasteInput.value.length;
  inlineCharCount.textContent = `${len.toLocaleString("es-MX")} caracteres`;
});

// Voces
async function loadVoices() {
  try {
    const res = await fetch("/api/voices");
    const data = await res.json();
    state.voices = data.voices || [];
    renderVoiceSelect();
    renderVoicesModal();
  } catch (err) {
    console.error("Error cargando voces:", err);
  }
}

function renderVoiceSelect() {
  voiceSelect.innerHTML = "";
  const available = state.voices.filter((v) => v.downloaded);

  if (available.length === 0) {
    const opt = document.createElement("option");
    opt.value = "";
    opt.textContent = "⚠️ Descarga una voz primero";
    voiceSelect.appendChild(opt);
    state.selectedVoice = "";
    return;
  }

  const edgeVoices = available.filter((v) => v.engine === "edge");
  const piperVoices = available.filter((v) => v.engine !== "edge");

  if (edgeVoices.length > 0) {
    const group = document.createElement("optgroup");
    group.label = "🌐 Naturales (Online)";
    edgeVoices.forEach((v) => {
      const opt = document.createElement("option");
      opt.value = v.id;
      opt.textContent = `${v.lang_label} · ${v.name}`;
      group.appendChild(opt);
    });
    voiceSelect.appendChild(group);
  }

  if (piperVoices.length > 0) {
    const group = document.createElement("optgroup");
    group.label = "💾 Offline (Piper)";
    piperVoices.forEach((v) => {
      const opt = document.createElement("option");
      opt.value = v.id;
      opt.textContent = `${v.lang_label} · ${v.name}`;
      group.appendChild(opt);
    });
    voiceSelect.appendChild(group);
  }

  if (available.some((v) => v.id === state.selectedVoice)) {
    voiceSelect.value = state.selectedVoice;
  } else {
    state.selectedVoice = available[0].id;
    voiceSelect.value = state.selectedVoice;
    localStorage.setItem("lectorvoz_voice", state.selectedVoice);
  }
}

function renderVoicesModal() {
  voicesList.innerHTML = "";
  state.voices.forEach((v) => {
    const row = document.createElement("div");
    row.className = "voice-row";

    const info = document.createElement("div");
    info.innerHTML = `
      <div class="voice-row-title">${v.name}</div>
      <div class="voice-row-meta">${v.lang_label} · ${v.quality}</div>
    `;

    const action = document.createElement("div");
    if (v.engine === "edge") {
      action.innerHTML = `<span class="voice-ready">✓ Lista (Online)</span>`;
    } else if (v.downloaded) {
      action.innerHTML = `<span class="voice-ready">✓ Lista offline</span>`;
    } else {
      const btn = document.createElement("button");
      btn.className = "btn btn-small";
      btn.textContent = "Descargar";
      btn.onclick = () => downloadVoice(v.id, btn);
      action.appendChild(btn);
    }

    row.appendChild(info);
    row.appendChild(action);
    voicesList.appendChild(row);
  });
}

async function downloadVoice(voiceId, btn) {
  btn.disabled = true;
  btn.textContent = "Descargando...";
  try {
    const res = await fetch(`/api/voices/${encodeURIComponent(voiceId)}/download`, {
      method: "POST",
    });
    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail || "Error al descargar");
    }
    state.selectedVoice = voiceId;
    localStorage.setItem("lectorvoz_voice", voiceId);
    await loadVoices();
  } catch (err) {
    alert(`No se pudo descargar la voz: ${err.message}`);
    btn.disabled = false;
    btn.textContent = "Reintentar";
  }
}

// Subida de archivos
fileInput.addEventListener("change", (e) => {
  if (e.target.files[0]) uploadFile(e.target.files[0]);
});
dropFileInput.addEventListener("change", (e) => {
  if (e.target.files[0]) uploadFile(e.target.files[0]);
});

["dragenter", "dragover"].forEach((evt) => {
  dropzone.addEventListener(evt, (e) => {
    e.preventDefault();
    dropzone.classList.add("dragover");
  });
});
["dragleave", "drop"].forEach((evt) => {
  dropzone.addEventListener(evt, (e) => {
    e.preventDefault();
    dropzone.classList.remove("dragover");
  });
});
dropzone.addEventListener("drop", (e) => {
  const file = e.dataTransfer.files[0];
  if (file) uploadFile(file);
});

async function uploadFile(file) {
  stopPlayback();
  clearAudioCache();
  uploadStatus.textContent = `Procesando "${file.name}"...`;

  const formData = new FormData();
  formData.append("file", file);

  try {
    const res = await fetch("/api/upload", { method: "POST", body: formData });
    const data = await res.json();
    if (!res.ok) {
      throw new Error(data.detail || "No se pudo procesar el archivo.");
    }

    state.doc = data;
    const savedKey = getProgressKey(data);
    const savedIndex = parseInt(localStorage.getItem(savedKey) || "0", 10);
    state.currentIndex =
      Number.isFinite(savedIndex) && savedIndex < data.total_chunks ? savedIndex : 0;

    renderDocument();
    uploadStatus.textContent = "";
  } catch (err) {
    uploadStatus.textContent = `❌ ${err.message}`;
  }
}

function getProgressKey(doc) {
  return `lectorvoz_pos_${doc.filename}_${doc.size}`;
}

function renderDocument() {
  const doc = state.doc;
  dropzone.classList.add("hidden");
  readerSection.classList.remove("hidden");
  playerBar.classList.remove("hidden");
  homeBtn.classList.remove("hidden");
  openExportBtn.disabled = false;

  docTitle.textContent = doc.filename;
  const estMinutes = Math.max(1, Math.round(doc.total_chars / 900));
  docMeta.textContent = `${doc.total_pages} pág(s) · ${doc.total_chunks} fragmentos · ~${estMinutes} min de lectura`;
  jumpPageInput.max = doc.total_pages;

  chunksContainer.innerHTML = "";
  let lastPage = null;

  const frag = document.createDocumentFragment();
  doc.chunks.forEach((chunk) => {
    if (doc.total_pages > 1 && chunk.page !== lastPage) {
      lastPage = chunk.page;
      const divider = document.createElement("div");
      divider.className = "page-divider";
      divider.textContent = `Página ${chunk.page}`;
      divider.dataset.page = chunk.page;
      frag.appendChild(divider);
    }

    const p = document.createElement("div");
    p.className = "chunk-item";
    p.id = `chunk-${chunk.index}`;
    p.textContent = chunk.text;
    p.onclick = () => {
      state.currentIndex = chunk.index;
      startPlayback();
    };
    frag.appendChild(p);
  });

  chunksContainer.appendChild(frag);
  progressSlider.max = Math.max(0, doc.total_chunks - 1);
  highlightCurrentChunk(true);
}

function highlightCurrentChunk(scroll = false) {
  if (!state.doc) return;
  const items = chunksContainer.querySelectorAll(".chunk-item");
  items.forEach((el, idx) => {
    el.classList.toggle("active", idx === state.currentIndex);
    el.classList.toggle("past", idx < state.currentIndex);
  });

  const activeEl = document.getElementById(`chunk-${state.currentIndex}`);
  if (activeEl && scroll) {
    activeEl.scrollIntoView({ behavior: "smooth", block: "center" });
  }

  const chunk = state.doc.chunks[state.currentIndex];
  const total = state.doc.total_chunks;
  const pct = total > 1 ? Math.round((state.currentIndex / (total - 1)) * 100) : 100;

  progressSlider.value = state.currentIndex;
  playerLocation.textContent = `${state.currentIndex + 1} / ${total} · Pág. ${chunk.page}`;
  playerPct.textContent = `${pct}%`;
  localStorage.setItem(getProgressKey(state.doc), String(state.currentIndex));
}

function cacheKey(index, voiceId, speed) {
  return `${index}|${voiceId}|${speed}`;
}

function clearAudioCache() {
  for (const url of state.audioCache.values()) {
    URL.revokeObjectURL(url);
  }
  state.audioCache.clear();
  state.prefetching.clear();
}

async function fetchChunkAudio(index, voiceId, speed) {
  const key = cacheKey(index, voiceId, speed);
  if (state.audioCache.has(key)) {
    return state.audioCache.get(key);
  }

  const chunk = state.doc.chunks[index];
  const res = await fetch("/api/tts", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      text: chunk.text,
      voice_id: voiceId,
      speed,
    }),
  });

  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || "Error generando audio");
  }

  const blob = await res.blob();
  const url = URL.createObjectURL(blob);
  state.audioCache.set(key, url);
  return url;
}

function prefetchNext(fromIndex, voiceId, speed) {
  for (let offset = 1; offset <= 2; offset++) {
    const idx = fromIndex + offset;
    if (!state.doc || idx >= state.doc.total_chunks) break;
    const key = cacheKey(idx, voiceId, speed);
    if (state.audioCache.has(key) || state.prefetching.has(key)) continue;

    state.prefetching.add(key);
    fetchChunkAudio(idx, voiceId, speed)
      .catch(() => {})
      .finally(() => state.prefetching.delete(key));
  }
}

async function startPlayback() {
  if (!state.doc) return;
  if (!state.selectedVoice) {
    voicesModal.classList.remove("hidden");
    return;
  }

  const token = ++state.playToken;
  state.isPlaying = true;
  playPauseBtn.textContent = "⏸";
  setStatus("Generando...", false);
  highlightCurrentChunk(true);

  try {
    const url = await fetchChunkAudio(
      state.currentIndex,
      state.selectedVoice,
      state.speed
    );
    if (token !== state.playToken || !state.isPlaying) return;

    state.audio.src = url;
    await state.audio.play();
    setStatus("Reproduciendo", true);

    prefetchNext(state.currentIndex, state.selectedVoice, state.speed);
  } catch (err) {
    if (token !== state.playToken) return;
    console.error(err);
    pausePlayback();
    setStatus("Error", false);
    alert(err.message);
  }
}

function pausePlayback() {
  state.playToken++;
  state.isPlaying = false;
  state.audio.pause();
  playPauseBtn.textContent = "▶";
  setStatus("Pausado", false);
}

function stopPlayback() {
  pausePlayback();
  state.audio.src = "";
  setStatus("Listo", false);
}

function setStatus(text, isPlaying) {
  playerStatusText.textContent = text;
  playerStatusBadge.classList.toggle("playing", isPlaying);
  eqBars.classList.toggle("hidden", !isPlaying);
}

state.audio.addEventListener("ended", () => {
  if (!state.isPlaying || !state.doc) return;
  if (state.currentIndex + 1 < state.doc.total_chunks) {
    state.currentIndex++;
    startPlayback();
  } else {
    stopPlayback();
    setStatus("Finalizado", false);
  }
});

// Controles del reproductor
playPauseBtn.addEventListener("click", () => {
  if (state.isPlaying) pausePlayback();
  else startPlayback();
});

prevBtn.addEventListener("click", () => {
  if (!state.doc) return;
  state.currentIndex = Math.max(0, state.currentIndex - 1);
  if (state.isPlaying) startPlayback();
  else highlightCurrentChunk(true);
});

nextBtn.addEventListener("click", () => {
  if (!state.doc) return;
  state.currentIndex = Math.min(state.doc.total_chunks - 1, state.currentIndex + 1);
  if (state.isPlaying) startPlayback();
  else highlightCurrentChunk(true);
});

progressSlider.addEventListener("input", (e) => {
  if (!state.doc) return;
  state.currentIndex = parseInt(e.target.value, 10);
  highlightCurrentChunk(true);
});

progressSlider.addEventListener("change", () => {
  if (state.isPlaying) startPlayback();
});

voiceSelect.addEventListener("change", (e) => {
  state.selectedVoice = e.target.value;
  localStorage.setItem("lectorvoz_voice", state.selectedVoice);
  if (state.isPlaying) startPlayback();
});

speedSelect.addEventListener("change", (e) => {
  state.speed = parseFloat(e.target.value);
  localStorage.setItem("lectorvoz_speed", String(state.speed));
  if (state.isPlaying) startPlayback();
});

jumpPageBtn.addEventListener("click", () => {
  if (!state.doc) return;
  const targetPage = parseInt(jumpPageInput.value, 10);
  const found = state.doc.chunks.find((c) => c.page >= targetPage);
  if (found) {
    state.currentIndex = found.index;
    if (state.isPlaying) startPlayback();
    else highlightCurrentChunk(true);
  }
});

// Atajos de teclado
document.addEventListener("keydown", (e) => {
  if (!state.doc) return;
  if (["INPUT", "SELECT", "TEXTAREA"].includes(document.activeElement.tagName)) return;

  if (e.code === "Space") {
    e.preventDefault();
    if (state.isPlaying) pausePlayback();
    else startPlayback();
  } else if (e.code === "ArrowRight") {
    nextBtn.click();
  } else if (e.code === "ArrowLeft") {
    prevBtn.click();
  }
});

// Modales
openVoicesBtn.addEventListener("click", () => voicesModal.classList.remove("hidden"));
closeVoicesBtn.addEventListener("click", () => voicesModal.classList.add("hidden"));
voicesModal.addEventListener("click", (e) => {
  if (e.target === voicesModal) voicesModal.classList.add("hidden");
});

openExportBtn.addEventListener("click", () => {
  if (!state.doc) return;
  exportStart.value = state.currentIndex + 1;
  exportEnd.value = Math.min(state.doc.total_chunks, state.currentIndex + 25);
  exportStart.max = state.doc.total_chunks;
  exportEnd.max = state.doc.total_chunks;
  exportHint.textContent = `Total en este documento: ${state.doc.total_chunks} fragmentos.`;
  exportStatus.textContent = "";
  exportModal.classList.remove("hidden");
});

closeExportBtn.addEventListener("click", () => exportModal.classList.add("hidden"));
exportModal.addEventListener("click", (e) => {
  if (e.target === exportModal) exportModal.classList.add("hidden");
});

confirmExportBtn.addEventListener("click", async () => {
  if (!state.doc || !state.selectedVoice) {
    alert("Selecciona una voz primero.");
    return;
  }
  const start = parseInt(exportStart.value, 10) - 1;
  const end = parseInt(exportEnd.value, 10) - 1;

  confirmExportBtn.disabled = true;
  exportStatus.textContent = "Generando audio, espera un momento...";

  try {
    const res = await fetch("/api/export", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        doc_id: state.doc.doc_id,
        start_index: start,
        end_index: end,
        voice_id: state.selectedVoice,
        speed: state.speed,
      }),
    });

    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || "No se pudo exportar el audio");
    }

    const blob = await res.blob();
    const ext = blob.type.includes("mpeg") ? "mp3" : "wav";
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `${state.doc.filename}_p${start + 1}-${end + 1}.${ext}`;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
    exportStatus.textContent = "✅ Audio descargado.";
  } catch (err) {
    exportStatus.textContent = `❌ ${err.message}`;
  } finally {
    confirmExportBtn.disabled = false;
  }
});

// Pegar texto
async function submitPastedText(text, title, statusEl) {
  if (!text || !text.trim()) {
    statusEl.textContent = "⚠️ Pega algo de texto primero.";
    return false;
  }
  stopPlayback();
  clearAudioCache();
  statusEl.textContent = "Procesando texto...";

  try {
    const res = await fetch("/api/text", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text, title: title || "Texto pegado" }),
    });
    const data = await res.json();
    if (!res.ok) {
      throw new Error(data.detail || "No se pudo procesar el texto.");
    }
    state.doc = data;
    state.currentIndex = 0;
    renderDocument();
    statusEl.textContent = "";
    return true;
  } catch (err) {
    statusEl.textContent = `❌ ${err.message}`;
    return false;
  }
}

inlinePasteBtn.addEventListener("click", () => {
  submitPastedText(inlinePasteInput.value, inlineTitleInput.value, uploadStatus);
});

openPasteBtn.addEventListener("click", () => {
  pasteStatus.textContent = "";
  pasteModal.classList.remove("hidden");
  modalPasteInput.focus();
});

closePasteBtn.addEventListener("click", () => pasteModal.classList.add("hidden"));
pasteModal.addEventListener("click", (e) => {
  if (e.target === pasteModal) pasteModal.classList.add("hidden");
});

confirmPasteBtn.addEventListener("click", async () => {
  const ok = await submitPastedText(
    modalPasteInput.value,
    pasteTitleInput.value,
    pasteStatus
  );
  if (ok) {
    pasteModal.classList.add("hidden");
  }
});

function goHome() {
  stopPlayback();
  clearAudioCache();
  state.doc = null;
  state.currentIndex = 0;
  readerSection.classList.add("hidden");
  playerBar.classList.add("hidden");
  homeBtn.classList.add("hidden");
  dropzone.classList.remove("hidden");
  openExportBtn.disabled = true;
  uploadStatus.textContent = "";
}

homeBtn.addEventListener("click", goHome);
brandHomeBtn.addEventListener("click", () => {
  if (state.doc) goHome();
});
