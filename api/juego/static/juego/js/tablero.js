/* Tablero jugable - Integrante 04: 
 * El servidor Django es la única autoridad sobre minas, victoria y tiempo.
 */
(() => {
  "use strict";
  const root = document.getElementById("bmGame");
  if (!root) return;

  const $ = (id) => document.getElementById(id);
  const board = $("bmBoard");
  const message = $("bmMessage");
  const csrf = root.querySelector("input[name=csrfmiddlewaretoken]")?.value || getCookie("csrftoken");
  const placeholder = "00000000-0000-0000-0000-000000000000";
  const urls = {
    nueva: root.dataset.nuevaUrl,
    estado: root.dataset.estadoUrl,
    accion: root.dataset.accionUrl,
    abandonar: root.dataset.abandonarUrl
  };
  const storageKey = `buscaminas:partida:${root.dataset.usuario || "jugador"}`;
  const levels = {
    FACIL: { label: "Fácil", rows: 8, cols: 8, mines: 10, seconds: 240 },
    NORMAL: { label: "Normal", rows: 10, cols: 10, mines: 18, seconds: 360 },
    DIFICIL: { label: "Difícil", rows: 12, cols: 12, mines: 30, seconds: 480 }
  };
  let state = null;
  const initialLevel = (root.dataset.nivelInicial || "NORMAL").toUpperCase();
  let selectedLevel = initialLevel;
  let flagMode = false;
  let busy = false;
  let pollHandle = null;
  let pressHandle = null;
  let longPressTriggered = false;
  let focusedIndex = 0;
  let resultTimer = null;

  function getCookie(name) {
    const match = document.cookie.match(new RegExp(`(?:^|; )${name}=([^;]*)`));
    return match ? decodeURIComponent(match[1]) : "";
  }
  function endpoint(template, id) { return template.replace(placeholder, encodeURIComponent(id)); }
  function formatTime(seconds) {
    const n = Math.max(0, Number(seconds) || 0);
    return `${String(Math.floor(n / 60)).padStart(2, "0")}:${String(n % 60).padStart(2, "0")}`;
  }
  function say(text, kind = "info") {
    message.textContent = text;
    message.dataset.kind = kind;
  }
  async function request(url, options = {}) {
    const headers = { "Accept": "application/json", ...(options.headers || {}) };
    if (options.method && options.method !== "GET") {
      headers["Content-Type"] = "application/json";
      if (csrf) headers["X-CSRFToken"] = csrf;
    }
    const response = await fetch(url, { credentials: "same-origin", ...options, headers });
    let data;
    try { data = await response.json(); } catch (_) { data = {}; }
    if (!response.ok || response.redirected) {
      const error = new Error(data.error || `Error del servidor (${response.status})`);
      error.status = response.status;
      error.data = data;
      throw error;
    }
    return { data, status: response.status };
  }
  function saveSession() {
    if (!state?.partida_id) return;
    try { localStorage.setItem(storageKey, JSON.stringify({ id: state.partida_id, nivel: state.dificultad || selectedLevel })); } catch (_) { /* almacenamiento opcional */ }
  }
  function clearSession() {
    try { localStorage.removeItem(storageKey); } catch (_) { /* almacenamiento opcional */ }
  }
  function stopPolling() {
    if (pollHandle) window.clearInterval(pollHandle);
    pollHandle = null;
  }
  function startPolling() {
    stopPolling();
    pollHandle = window.setInterval(() => {
      if (state?.partida_id && !busy && state.estado === "EN_CURSO") syncState();
    }, 1000);
  }
  function isFinished() { return !state || state.estado !== "EN_CURSO"; }
  let audioPartida = null, audioFinal = false, audioSegundo = null;
  function audioEstado() {
    if (!state) return;
    if (audioPartida !== state.partida_id) {
      audioPartida = state.partida_id; audioFinal = false; audioSegundo = null;
    }
    const t = Number(state.segundos_restantes);
    if (state.estado === "EN_CURSO" && t > 0 && t <= 10 && t !== audioSegundo) {
      audioSegundo = t; window.bmAudio?.play("alerta");
    }
    if (!audioFinal && ["GANADA", "PERDIDA", "TIEMPO_AGOTADO"].includes(state.estado)) {
      audioFinal = true;
      window.bmAudio?.play(state.estado === "GANADA" ? "victoria" : "derrota");
    }
  }
  function render() {
    if (!state) return;
    audioEstado();
    const matrix = Array.isArray(state.tablero) ? state.tablero : [];
    const rows = matrix.length || Number(state.filas) || levels[selectedLevel].rows;
    const cols = matrix[0]?.length || Number(state.columnas) || levels[selectedLevel].cols;
    const cfg = levels[(state.dificultad || selectedLevel).toUpperCase()] || levels.NORMAL;
    const totalMines = Number(state.minas ?? cfg.mines);
    const flags = Number(state.banderas || 0);
    const revealedSafe = matrix.flat().filter(v => typeof v === "number" && v >= 0).length;
    const safeTotal = rows * cols - totalMines;
    const remaining = Math.max(0, Number(state.segundos_restantes ?? cfg.seconds));
    const elapsed = Math.max(0, cfg.seconds - remaining);
    $("bmLevelName").textContent = cfg.label;
    $("bmMineCount").textContent = totalMines;
    $("bmFlagCount").textContent = flags;
    $("bmTimer").textContent = formatTime(remaining);
    $("bmElapsed").textContent = formatTime(elapsed);
    $("bmProgress").textContent = `${revealedSafe} / ${safeTotal}`;
    $("bmMoves").textContent = Number(state.movimientos || 0);
    $("bmRemaining").textContent = Math.max(0, totalMines - flags);
    $("bmStatus").textContent = state.estado || "EN_CURSO";
    board.style.setProperty("--bm-cols", cols);
    board.setAttribute("aria-label", `Tablero ${rows} por ${cols}`);
    const restoreFocus = board.contains(document.activeElement);
    focusedIndex = Math.min(focusedIndex, rows * cols - 1);
    board.replaceChildren();

    matrix.forEach((row, f) => row.forEach((value, c) => {
      const cell = document.createElement("button");
      const index = f * cols + c;
      cell.type = "button";
      cell.className = "bm-cell";
      cell.dataset.row = f;
      cell.dataset.col = c;
      cell.dataset.index = index;
      cell.tabIndex = index === focusedIndex ? 0 : -1;
      cell.setAttribute("aria-label", cellLabel(value, f, c));
      if (value === "B") {
        cell.textContent = "🚩";
        cell.classList.add("is-flag");
      } else if (value === -1) {
        cell.textContent = "💣";
        cell.classList.add("is-open", "is-mine");
      } else if (typeof value === "number") {
        cell.textContent = value === 0 ? "" : String(value);
        cell.classList.add("is-open");
        cell.dataset.number = value;
        if (value === 0) cell.setAttribute("aria-label", `Fila ${f + 1}, columna ${c + 1}, casilla vacía descubierta`);
      }
      cell.disabled = isFinished();
      if (typeof value === "number") cell.setAttribute("aria-disabled", "true");
      if (state.estado === "PERDIDA" && value === -1) cell.classList.add("is-exploded");
      board.appendChild(cell);
    }));

    if (restoreFocus && !isFinished()) board.children[focusedIndex]?.focus({ preventScroll: true });

    document.querySelectorAll("[data-level]").forEach(button => {
      const active = (button.dataset.level || "").toUpperCase() === (state.dificultad || selectedLevel).toUpperCase();
      button.classList.toggle("is-active", active);
      button.setAttribute("aria-pressed", String(active));
    });
    $("bmFlagMode").setAttribute("aria-pressed", String(flagMode));
    $("bmNewGame").disabled = busy;
    $("bmAbandon").disabled = busy || isFinished();
    $("bmFlagMode").disabled = isFinished();
    if (isFinished()) {
      stopPolling();
      if (state.resultado_url) {
        clearSession();
        say(resultMessage(state.estado), state.estado);
        // El usuario puede ver el tablero final unos instantes antes de ir al resumen.
        if (resultTimer === null) {
          const resultado = state.resultado_url;
          resultTimer = window.setTimeout(() => window.location.replace(resultado), 2600);
        }
      } else {
        say(resultMessage(state.estado), state.estado);
      }
    }
  }
  function cellLabel(value, f, c) {
    const pos = `Fila ${f + 1}, columna ${c + 1}`;
    if (value === "B") return `${pos}, bandera`;
    if (value === -1) return `${pos}, mina`;
    if (typeof value === "number") return `${pos}, ${value ? `${value} minas cercanas` : "sin minas cercanas"}`;
    return `${pos}, oculta`;
  }
  function resultMessage(status) {
    return ({ GANADA: "¡Felicidades! Has ganado la partida.", PERDIDA: "Has encontrado una mina. Fin de la partida.", TIEMPO_AGOTADO: "Se agotó el tiempo de la partida.", ABANDONADA: "Has abandonado la partida." })[status] || "La partida ha finalizado.";
  }
  async function createGame(level = selectedLevel, replace = false) {
    if (busy || resultTimer !== null) return;
    busy = true;
    stopPolling();
    selectedLevel = levels[level] ? level : "NORMAL";
    say("Preparando la partida…");
    try {
      const { data } = await request(urls.nueva, {
        method: "POST",
        body: JSON.stringify({ nivel: selectedLevel, reemplazar: replace }),
      });
      state = data;
      selectedLevel = data.dificultad;
      flagMode = false;
      focusedIndex = 0;
      saveSession();
      say("Partida en curso. El primer descubrimiento es seguro.");
    } catch (error) {
      say(error.message, "error");
    } finally {
      busy = false;
      renderIfReady();
      if (!isFinished()) startPolling();
    }
  }
  function renderIfReady() {
    if (state) render();
    $("bmNewGame").disabled = busy || resultTimer !== null;
  }
  async function restoreOrCreate() {
    if (busy || resultTimer !== null) return;
    const navigation = performance.getEntriesByType("navigation")[0]?.type;
    const revisita = navigation === "back_forward" || navigation === "reload" || history.state?.bmVisited === true;
    const explicitLevel = new URLSearchParams(location.search).has("nivel") && !revisita;
    history.replaceState({ ...history.state, bmVisited: true }, "");
    let saved = null;
    try { saved = JSON.parse(localStorage.getItem(storageKey) || "null"); } catch (_) {}
    selectedLevel = initialLevel;
    if (saved?.id) {
      try {
        const { data } = await request(endpoint(urls.estado, saved.id), { method: "GET" });
        if (data.estado === "EN_CURSO") {
          state = data;
          selectedLevel = String(data.dificultad).toUpperCase();
          if (explicitLevel && selectedLevel !== initialLevel) {
            await createGame(initialLevel, true);
          } else {
            saveSession(); render(); startPolling();
          }
          return;
        }
        clearSession();
      } catch (error) {
        if (error.status !== 404) { say(error.message, "error"); return; }
        clearSession();
      }
    }
    state = null;
    if (revisita) {
      say("No hay una partida guardada. Pulsa Nueva partida para comenzar.");
      $("bmNewGame").disabled = false;
      return;
    }
    await createGame(initialLevel, false);
    if (explicitLevel && state?.estado === "EN_CURSO" && String(state.dificultad).toUpperCase() !== initialLevel) {
      await createGame(initialLevel, true);
    }
  }
  async function refreshState(silent = false) {
    if (!state?.partida_id) return;
    try {
      const { data } = await request(endpoint(urls.estado, state.partida_id), { method: "GET" });
      state = { ...state, ...data };
      saveSession(); render();
    } catch (error) {
      if (!silent) say(`No se pudo recuperar el estado: ${error.message}`, "error");
      throw error;
    }
  }
  async function syncState() {
    if (busy || isFinished()) return;
    busy = true;
    try { await refreshState(true); }
    catch (_) { say("Se perdió la conexión. El reloj sigue en el servidor.", "error"); }
    finally { busy = false; renderIfReady(); }
  }
  async function performAction(f, c, type) {
    if (!state?.partida_id || busy || isFinished()) return;
    const row = state.tablero?.[f];
    const current = row?.[c];
    if (type === "DESCUBRIR" && current !== null && current !== undefined) return;
    if (type === "BANDERA" && typeof current === "number") return;
    busy = true;
    const number = Number(state.movimientos || 0) + 1;
    const payload = { numero: number, tipo: type, f, c };
    const antes = state.tablero.flat().filter(v => typeof v === "number" && v >= 0).length;
    try {
      // El mismo número y payload se conservan si hay un fallo de red: el endpoint es idempotente.
      const { data } = await request(endpoint(urls.accion, state.partida_id), { method: "POST", body: JSON.stringify(payload) });
      state = { ...state, ...data };
      const despues = state.tablero.flat().filter(v => typeof v === "number" && v >= 0).length;
      if (state.estado === "PERDIDA") window.bmAudio?.play("mina");
      else if (type === "BANDERA") window.bmAudio?.play("bandera");
      else if (despues > antes) window.bmAudio?.play(despues - antes > 1 ? "cascada" : "casilla");
      saveSession(); render();
      if (state.estado === "EN_CURSO") say(type === "BANDERA" ? "Bandera actualizada." : "Casilla descubierta.");
    } catch (error) {
      say(error.message || "No se pudo registrar el movimiento.", "error");
      if (!error.status || error.status === 409 || error.status >= 500) {
        // Reconciliar con el servidor antes de aceptar otra jugada.
        try { await refreshState(true); } catch (_) { /* se conserva la sesión para reintentar */ }
      }
    } finally { busy = false; renderIfReady(); }
  }

function confirmarAccion(titulo, mensaje, textoBoton) {
    return new Promise(resolve => {
        const dialog = document.getElementById("bmConfirmDialog");
        const aceptar = document.getElementById("bmConfirmAccept");
        const cancelar = document.getElementById("bmConfirmCancel");

        document.getElementById("bmConfirmTitle").textContent = titulo;
        document.getElementById("bmConfirmMessage").textContent = mensaje;
        aceptar.textContent = textoBoton;

        if (dialog.open) { resolve(false); return; }
        dialog.returnValue = "cancelar";

        aceptar.onclick = () => dialog.close("aceptar");
        cancelar.onclick = () => dialog.close("cancelar");

        dialog.addEventListener("close", () => {
            resolve(dialog.returnValue === "aceptar");
        }, { once: true });

        dialog.showModal();
    });
}

  async function abandonGame() {
    if (!state?.partida_id || busy || isFinished()) return;
      if (!(await confirmarAccion(
        "¿Abandonar partida?",
        "La partida actual finalizará y perderás tu progreso.",
        "Abandonar"
    ))) return;
    busy = true;
    try {
      const { data } = await request(endpoint(urls.abandonar, state.partida_id), { method: "POST", body: "{}" });
      state = { ...state, ...data }; clearSession(); render();
    } catch (error) { say(error.message, "error"); }
    finally { busy = false; renderIfReady(); }
  }
  function toggleFlagMode() {
    flagMode = !flagMode;
    $("bmFlagMode").setAttribute("aria-pressed", String(flagMode));
    say(flagMode ? "Modo bandera activado. Selecciona una casilla." : "Modo bandera desactivado.");
  }
  function coordsFrom(target) {
    const cell = target.closest(".bm-cell");
    if (!cell || !board.contains(cell)) return null;
    return { f: Number(cell.dataset.row), c: Number(cell.dataset.col), cell };
  }
  board.addEventListener("click", event => {
    const pos = coordsFrom(event.target); if (!pos) return;
    if (longPressTriggered) { longPressTriggered = false; event.preventDefault(); return; }
    performAction(pos.f, pos.c, flagMode ? "BANDERA" : "DESCUBRIR");
  });
  board.addEventListener("contextmenu", event => {
    const pos = coordsFrom(event.target); if (!pos) return;
    event.preventDefault();
    if (!longPressTriggered && (!event.pointerType || event.pointerType === "mouse")) {
      performAction(pos.f, pos.c, "BANDERA");
    }
  });
  board.addEventListener("pointerdown", event => {
    const pos = coordsFrom(event.target);
    longPressTriggered = false;
    if (!pos || event.pointerType === "mouse" || event.button !== 0) return;
    pressHandle = window.setTimeout(() => {
      longPressTriggered = true;
      performAction(pos.f, pos.c, "BANDERA");
    }, 500);
  });
  ["pointerup", "pointerleave", "pointercancel"].forEach(name => board.addEventListener(name, () => {
    if (pressHandle) window.clearTimeout(pressHandle);
    pressHandle = null;
  }));
  board.addEventListener("focusin", event => {
    const pos = coordsFrom(event.target);
    if (!pos) return;
    if (board.children[focusedIndex]) board.children[focusedIndex].tabIndex = -1;
    focusedIndex = Number(pos.cell.dataset.index);
    pos.cell.tabIndex = 0;
  });
  board.addEventListener("keydown", event => {
    const pos = coordsFrom(event.target); if (!pos) return;
    const buttons = [...board.querySelectorAll(".bm-cell")];
    const rows = state?.tablero?.length || 0; const cols = state?.tablero?.[0]?.length || 0;
    let next = pos.f * cols + pos.c;
    if (event.key === "ArrowRight") next++;
    else if (event.key === "ArrowLeft") next--;
    else if (event.key === "ArrowDown") next += cols;
    else if (event.key === "ArrowUp") next -= cols;
    else if (event.key.toLowerCase() === "f") { event.preventDefault(); performAction(pos.f, pos.c, "BANDERA"); return; }
    else return;
    event.preventDefault();
    next = Math.max(0, Math.min(rows * cols - 1, next));
    buttons[next]?.focus();
  });
document.querySelectorAll("[data-level]").forEach(button => button.addEventListener("click", async () => {
    const level = (button.dataset.level || "").toUpperCase();

    if (level && level !== selectedLevel && await confirmarAccion(
        "¿Cambiar dificultad?",
        "Tu partida actual finalizará y comenzará una nueva con la dificultad seleccionada.",
        "Cambiar nivel"
    )) {
        createGame(level, true);
    }
}));

$("bmNewGame").addEventListener("click", async () => {
    if (!state || await confirmarAccion(
        "¿Nueva partida?",
        "Se cerrará la partida actual y comenzarás desde cero.",
        "Nueva partida"
    )) {
        createGame(selectedLevel, true);
    }
});
  $("bmFlagMode").addEventListener("click", toggleFlagMode);
  $("bmAbandon").addEventListener("click", abandonGame);
  window.addEventListener("pageshow", event => { if (event.persisted) { window.location.reload(); } });
  window.addEventListener("online", () => { if (state?.partida_id) syncState();
    else restoreOrCreate(); });
  restoreOrCreate();
})();
