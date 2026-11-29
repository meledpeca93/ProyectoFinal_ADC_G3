/* Efectos originales sintetizados con Web Audio API. */
(() => {
  const prefs = document.getElementById("bmAudioPrefs");
  if (!prefs) return;
  let ctx;
  const volume = Math.max(0, Math.min(1, Number(prefs.dataset.volume || 50) / 100));
  const muted = prefs.dataset.muted === "true" || volume === 0;
  function unlock() {
    if (muted) return;
    try { const Audio = window.AudioContext || window.webkitAudioContext; if (!Audio) return;
      ctx ||= new Audio(); if (ctx.state === "suspended") ctx.resume().catch(() => {});
    } catch (_) {}
  }
  document.addEventListener("pointerdown", unlock, true);
  document.addEventListener("keydown", unlock, true);
  function tone(f, d, offset=0, type="sine", end=f, strength=.12) {
    const t=ctx.currentTime+offset, o=ctx.createOscillator(), g=ctx.createGain();
    o.type=type; o.frequency.setValueAtTime(f,t); o.frequency.exponentialRampToValueAtTime(end,t+d);
    g.gain.setValueAtTime(.001,t); g.gain.linearRampToValueAtTime(strength*volume,t+.008); g.gain.exponentialRampToValueAtTime(.001,t+d);
    o.connect(g); g.connect(ctx.destination); o.start(t); o.stop(t+d+.01);
  }
  function explosion() {
    const d=.38, b=ctx.createBuffer(1,Math.floor(ctx.sampleRate*d),ctx.sampleRate), a=b.getChannelData(0);
    for(let i=0;i<a.length;i++) a[i]=(Math.random()*2-1)*Math.pow(1-i/a.length,2);
    const n=ctx.createBufferSource(), g=ctx.createGain(), f=ctx.createBiquadFilter(); n.buffer=b; f.type="lowpass"; f.frequency.value=950; g.gain.value=.35*volume; n.connect(f); f.connect(g); g.connect(ctx.destination); n.start();
  }
  window.bmAudio={play(name) {
    if (muted || !ctx) return;
    if (ctx.state === "suspended") { ctx.resume().then(() => { if (ctx.state === "running") window.bmAudio.play(name); }).catch(() => {}); return; }
    if (ctx.state !== "running") return;
    try { switch(name) {
      case "casilla": tone(700,.07,0,"triangle",430); break;
      case "cascada": [440,554,659,880].forEach((f,i)=>tone(f,.12,i*.045,"triangle")); break;
      case "bandera": tone(520,.08,0,"triangle"); tone(780,.09,.065,"triangle"); break;
      case "mina": explosion(); break;
      case "alerta": tone(1250,.19,0,"square",1250,.16); tone(950,.15,.23,"triangle",950,.23); break;
      case "victoria": [523,659,784,1047].forEach((f,i)=>tone(f,.36,i*.23,"triangle",f,.25)); break;
      case "derrota": [392,294,196].forEach((f,i)=>tone(f,.40,.65+i*.28,"triangle",f,.32)); break;
    }} catch (_) {}
  }};
})();
