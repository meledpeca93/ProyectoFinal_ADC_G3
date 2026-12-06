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
    activa: root.dataset.activaUrl,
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
  const REQUEST_TIMEOUT_MS = 10000;

  async function request(url, options = {}) {
    const headers = { "Accept": "application/json", ...(options.headers || {}) };

    if (options.method && options.method !== "GET") {
      headers["Content-Type"] = "application/json";
      if (csrf) headers["X-CSRFToken"] = csrf;
    }

    const controller = new AbortController();
    const timeout = window.setTimeout(
      () => controller.abort(),
      REQUEST_TIMEOUT_MS
    );

    try {
      const response = await fetch(url, {
        credentials: "same-origin",
        ...options,
        headers,
        signal: controller.signal
      });

      let data;

      try {
        data = await response.json();
      } catch (error) {
        if (controller.signal.aborted) throw error;

        if (response.ok && !response.redirected) {
          throw new Error("Respuesta invalida del servidor.");
        }

        data = {};
      }

      if (!response.ok || response.redirected) {
        const error = new Error(
          data?.error || `Error del servidor (${response.status})`
        );
        error.status = response.status;
        error.data = data;
        throw error;
      }

      if (!data || typeof data !== "object" || Array.isArray(data)) {
        throw new Error("Respuesta invalida del servidor.");
      }

      return { data, status: response.status };

    } catch (error) {
      if (controller.signal.aborted) {
        const timeoutError = new Error(
          "El servidor tarda demasiado en responder. Se intentara recuperar la conexion."
        );
        timeoutError.code = "REQUEST_TIMEOUT";
        throw timeoutError;
      }

      throw error;

    } finally {
      window.clearTimeout(timeout);
    }
  }
  function saveSession(autorizarCambio = false) {
    if (!state?.partida_id || state.estado !== "EN_CURSO") return;
    try {
      const guardada = JSON.parse(
        localStorage.getItem(storageKey) || "null"
      );

      if (!autorizarCambio && guardada?.id && guardada.id !== state.partida_id) {
        return;
      }

      localStorage.setItem(storageKey, JSON.stringify({
        id: state.partida_id,
        nivel: state.dificultad || selectedLevel
      }));
    } catch (_) { /* almacenamiento opcional */ }
  }
  function clearSession(partidaId = state?.partida_id) {
    if (!partidaId) return;

    try {
      const guardada = JSON.parse(
        localStorage.getItem(storageKey) || "null"
      );

      if (guardada?.id === partidaId) {
        localStorage.removeItem(storageKey);
      }
    } catch (_) { /* almacenamiento opcional */ }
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
  let lastBoardSignature = null;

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
    const boardSignature = JSON.stringify([
      state.partida_id,
      state.estado,
      rows,
      cols,
      matrix
    ]);

    // Conservar las casillas cuando solo cambia el temporizador.
    if (lastBoardSignature !== boardSignature) {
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

    lastBoardSignature = boardSignature;
    }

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
  async function createGame(level = selectedLevel, replace = false, partidaAutorizada = null) {
    if (replace && (!partidaAutorizada || state?.partida_id !== partidaAutorizada || isFinished())) return;
    if (busy || resultTimer !== null) return;
    busy = true;
    stopPolling();

    if (pendingSync) {
      try { await pendingSync; } catch (_) {}
    }

    if (resultTimer !== null || (replace && (requiereSincronizacion || state?.partida_id !== partidaAutorizada || isFinished()))) {
      busy = false;
      renderIfReady();
      if (!isFinished()) startPolling();
      return;
    }

    const nivelAnterior = selectedLevel;
    selectedLevel = levels[level] ? level : "NORMAL";
    say("Preparando la partida…");
    try {
      const { data } = await request(urls.nueva, {
        method: "POST",
        body: JSON.stringify({
          nivel: selectedLevel,
          reemplazar: replace,
          partida_actual_id: replace ? partidaAutorizada : null
        }),
      });
      state = data;
      selectedLevel = data.dificultad;
      flagMode = false;
      focusedIndex = 0;
      saveSession(true);
      marcarConexionRecuperada();
      say("Partida en curso. El primer descubrimiento es seguro.");
    } catch (error) {
      selectedLevel = state?.dificultad || nivelAnterior;

      if (!error.status || error.status === 409 || error.status >= 500) {
        requiereSincronizacion = true;
        recuperacionCreacion = true;
        stopPolling();
        programarReintentoRecuperacion();
      }

      say(error.message, "error");
    } finally {
      busy = false;
      renderIfReady();
      if (!isFinished() && !recuperacionCreacion) startPolling();
    }
  }
  function controlesBloqueados() {
    return busy ||
      recuperacionPendiente !== null ||
      reintentoRecuperacion !== null ||
      resultTimer !== null ||
      (Boolean(state) && requiereSincronizacion);
  }

  function renderIfReady() {
    if (state) render();

    const bloqueados = controlesBloqueados();

    $("bmNewGame").disabled = bloqueados;
    $("bmAbandon").disabled = bloqueados || isFinished();
    $("bmFlagMode").disabled = bloqueados || isFinished();

    document.querySelectorAll("[data-level]").forEach(button => {
      button.disabled = bloqueados;
    });
  }
  async function confirmarCambioDificultad(nivel) {
    if (!state?.partida_id || busy || isFinished()) return;

    const partidaActual = state.partida_id;

    const confirmado = await confirmarAccion(
      "¿Cambiar dificultad?",
      "Tienes una partida en curso. Si cambias la dificultad, perderás el progreso actual.",
      "Cambiar dificultad"
    );

    if (!confirmado) return;

    if (busy || isFinished() || state?.partida_id !== partidaActual) return;

    await createGame(nivel, true, partidaActual);
  }

  let recuperacionPendiente = null;
  let recuperacionCreacion = false;
  let reintentoRecuperacion = null;
  const INTERVALO_RECUPERACION_MS = 3000;

  function cancelarReintentoRecuperacion() {
    if (reintentoRecuperacion !== null) {
      window.clearTimeout(reintentoRecuperacion);
      reintentoRecuperacion = null;
    }
  }

  function programarReintentoRecuperacion() {
    if (reintentoRecuperacion !== null) return;

    reintentoRecuperacion = window.setTimeout(() => {
      reintentoRecuperacion = null;

      if (busy || recuperacionPendiente) {
        programarReintentoRecuperacion();
        return;
      }

      if ((!state || recuperacionCreacion) && resultTimer === null) {
        restoreOrCreate();
      }
    }, INTERVALO_RECUPERACION_MS);
  }

  async function restoreOrCreate() {
    if (recuperacionPendiente) return recuperacionPendiente;
    if (busy || resultTimer !== null) return;

    cancelarReintentoRecuperacion();
    recuperacionPendiente = recuperarPartidaInicial();
    renderIfReady();

    try {
      await recuperacionPendiente;
    } finally {
      recuperacionPendiente = null;
      renderIfReady();
    }
  }

  async function recuperarPartidaInicial() {
    if (busy || resultTimer !== null) return;

    const navigation = performance.getEntriesByType("navigation")[0]?.type;
    const revisita = navigation === "back_forward" ||
      navigation === "reload" ||
      history.state?.bmVisited === true;

    const recuperarCreacion = recuperacionCreacion;

    const explicitLevel = new URLSearchParams(location.search).has("nivel") &&
      !revisita && !recuperarCreacion;

    history.replaceState({ ...history.state, bmVisited: true }, "");

    let saved = null;

    try {
      saved = JSON.parse(localStorage.getItem(storageKey) || "null");
    } catch (_) {}

    const partidaAnterior = state?.partida_id || saved?.id;

    try {
      const { data } = await request(urls.activa, {
        method: "GET",
        cache: "no-store"
      });

      if (data.estado === "EN_CURSO" && data.partida_id) {
        if (state?.partida_id !== data.partida_id) {
          flagMode = false;
          focusedIndex = 0;
        }

        state = data;
        selectedLevel = String(data.dificultad).toUpperCase();

        saveSession(true);
        recuperacionCreacion = false;
        cancelarReintentoRecuperacion();
        marcarConexionRecuperada();

        render();
        startPolling();

        say("Partida recuperada y sincronizada.");

        if (explicitLevel && selectedLevel !== initialLevel) {
          await confirmarCambioDificultad(initialLevel);
        }

        return;
      }

      if (data.partida_activa !== false) {
        throw new Error("Respuesta invalida de recuperacion.");
      }

      if (partidaAnterior) {
        try {
          const { data: anterior } = await request(
            endpoint(urls.estado, partidaAnterior),
            { method: "GET", cache: "no-store" }
          );

          if (anterior.estado === "EN_CURSO") {
            state = anterior;
            selectedLevel = String(anterior.dificultad).toUpperCase();
            saveSession();
            recuperacionCreacion = false;
            marcarConexionRecuperada();
            render();
            startPolling();
            return;
          }

          if (anterior.resultado_url &&
              (recuperarCreacion || anterior.estado === "TIEMPO_AGOTADO")) {
            state = anterior;
            selectedLevel = String(anterior.dificultad).toUpperCase();
            recuperacionCreacion = false;
            marcarConexionRecuperada();
            clearSession(partidaAnterior);
            render();
            return;
          }
        } catch (error) {
          if (error.status !== 404) throw error;
        }

        clearSession(partidaAnterior);
      }

      state = null;
      selectedLevel = initialLevel;
      recuperacionCreacion = false;
      cancelarReintentoRecuperacion();
      marcarConexionRecuperada();

      if (revisita || recuperarCreacion) {
        board.replaceChildren();
        lastBoardSignature = null;
        say("No hay una partida activa. Pulsa Nueva partida para comenzar.");
        return;
      }

      await createGame(initialLevel, false);

      if (!recuperacionCreacion &&
          explicitLevel &&
          state?.estado === "EN_CURSO" &&
          String(state.dificultad).toUpperCase() !== initialLevel) {
        await confirmarCambioDificultad(initialLevel);
      }

    } catch (error) {
      if (!error.status || error.status >= 500) {
        marcarConexionPerdida();
        programarReintentoRecuperacion();
      } else {
        say(error.message, "error");
      }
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
  let pendingSync = null;
  let requiereSincronizacion = false;

  function marcarConexionPerdida() {
    requiereSincronizacion = true;
    say(
      "Se perdió la conexión. El reloj sigue en el servidor.",
      "error"
    );
  }

  function marcarConexionRecuperada() {
    const recuperada = requiereSincronizacion;
    requiereSincronizacion = false;

    if (recuperada && state?.estado === "EN_CURSO") {
      say("Conexión restablecida. Partida sincronizada.");
    }
  }

  async function syncState() {
    if (busy || pendingSync || recuperacionCreacion || recuperacionPendiente || isFinished()) return;

    pendingSync = refreshState(true);

    try {
      await pendingSync;
      marcarConexionRecuperada();
    } catch (_) {
      marcarConexionPerdida();
    } finally {
      pendingSync = null;
      renderIfReady();
    }
  }

  async function performAction(f, c, type) {
    const partidaSolicitada = state?.partida_id;

    if (pendingSync) {
      try {
        await pendingSync;
      } catch (_) {
        return;
      }
    }

    if (recuperacionPendiente !== null || recuperacionCreacion) return;
    if (state?.partida_id !== partidaSolicitada) return;
    if (!state?.partida_id || busy || isFinished()) return;

    // No aceptar movimientos sobre un estado desactualizado.
    if (requiereSincronizacion) {
      say(
        "Esperando sincronizacion con el servidor. Intenta nuevamente.",
        "error"
      );

      await syncState();
      return;
    }

    const row = state.tablero?.[f];
    const current = row?.[c];
    if (type === "DESCUBRIR" && current !== null && current !== undefined) return;
    if (type === "BANDERA" && typeof current === "number") return;
    busy = true;
    const number = Number(state.movimientos || 0) + 1;
    const payload = { numero: number, tipo: type, f, c };
    const antes = state.tablero.flat().filter(v => typeof v === "number" && v >= 0).length;
    try {
      // Ante un fallo se consulta el estado oficial antes de permitir otra jugada.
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

        // El servidor pudo aceptar el movimiento sin que llegara la respuesta.
        requiereSincronizacion = true;

        say(
          "Verificando el movimiento con el servidor...",
          "error"
        );

        try {
          await refreshState(true);
          marcarConexionRecuperada();

          if (state?.estado === "EN_CURSO") {
            say(
              "Partida sincronizada. Verifica el tablero antes de continuar."
            );
          }

        } catch (_) {
          marcarConexionPerdida();
        }
      }

    } finally {
      busy = false;
      renderIfReady();
    }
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
    if (!state?.partida_id || controlesBloqueados() || isFinished()) return;
    const partidaAbandono = state.partida_id;
      if (!(await confirmarAccion(
        "¿Abandonar partida?",
        "La partida actual finalizará y perderás tu progreso.",
        "Abandonar"
    ))) return;

    if (busy || isFinished() || state?.partida_id !== partidaAbandono) return;

    busy = true;

    try {
      if (pendingSync) {
        try { await pendingSync; } catch (_) {}
      }

      if (requiereSincronizacion || isFinished() || state?.partida_id !== partidaAbandono) return;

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

    if (!level || !levels[level] || level === selectedLevel || controlesBloqueados()) return;

    if (!state) {
        await createGame(level, false);
        return;
    }

    await confirmarCambioDificultad(level);
}));

$("bmNewGame").addEventListener("click", async () => {
    if (controlesBloqueados()) return;

    if (!state) {
        await createGame(selectedLevel, false);
        return;
    }

    if (isFinished()) return;

    const partidaActual = state.partida_id;

    if (await confirmarAccion(
        "¿Nueva partida?",
        "Se cerrará la partida actual y comenzarás desde cero.",
        "Nueva partida"
    )) {
        if (busy || isFinished() || state?.partida_id !== partidaActual) return;

        await createGame(selectedLevel, true, partidaActual);
    }
});
  $("bmFlagMode").addEventListener("click", toggleFlagMode);
  $("bmAbandon").addEventListener("click", abandonGame);
  window.addEventListener("pageshow", event => { if (event.persisted) { window.location.reload(); } });
  window.addEventListener("online", () => {
    if (recuperacionCreacion || !state?.partida_id) {
      restoreOrCreate();
    } else {
      syncState();
    }
  });
  restoreOrCreate();
})();
