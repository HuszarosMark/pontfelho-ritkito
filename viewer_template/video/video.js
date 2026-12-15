/* Point Cloud Hoster – videófelvétel a Potree nézőhöz (képernyőfelvétel és útvonalas flyover, MP4 / H.264).
   Csak a 3D-s vásznat veszi fel (a menük és panelek nem kerülnek a videóba). Minden a böngészőben fut. */
(function () {
	"use strict";

	const CODECS = ["avc1.640034", "avc1.640033", "avc1.64003C", "avc1.640028"];   // High 5.2, 5.1, 6.0, 4.0
	const SCALES = [1, 1.25, 1.5, 2, 2.5, 3, 4, 5, 6, 8];

	let viewer, panel, busy = false, cancel = false;
	const keys = [];          // kulcspontok: {p:[x,y,z], t:[x,y,z]}

	// ------------------------------------------------------------------ segédek
	const $id = id => document.getElementById(id);
	const sleepFrame = () => new Promise(r => requestAnimationFrame(() => r()));
	const even = n => Math.max(2, Math.floor(n / 2) * 2);
	const fmtTime = s => s < 60 ? T("{0} mp", Math.round(s)) : T("{0} perc {1} mp", Math.floor(s / 60), Math.round(s % 60));

	function status(msg, isErr) {
		const el = $id("vid_status");
		el.textContent = msg;
		el.style.color = isErr ? "#fca5a5" : "#aab";
	}

	function setBusy(on, label) {
		busy = on;
		panel.querySelectorAll("button, select, input").forEach(b => {
			if (b.id !== "vid_cancel" && b.id !== "vid_rec") b.disabled = on;
		});
		$id("vid_cancel").style.display = on && label === "render" ? "" : "none";
		$id("vid_rec").disabled = on && label !== "live";
	}

	function canvas() { return viewer.renderer.domElement; }

	// ------------------------------------------------------------------ kódoló + MP4
	// Kipróbálja a beállítást egy valódi próbakockával: az isConfigSupported néha "igen"-t mond, de a
	// hardveres kódoló induláskor mégis hibát ad (és bezárul). Ilyenkor szoftveres kódolásra vált.
	async function testConfig(cfg) {
		let failed = null, got = 0;
		const enc = new VideoEncoder({ output: () => { got++; }, error: e => { failed = e; } });
		try {
			enc.configure(cfg);
			// zajos próbakockák: nagy bitrátánál a hardveres kódoló gyakran csak részletgazdag képnél akad el
			const c = new OffscreenCanvas(cfg.width, cfg.height), g = c.getContext("2d");
			const tw = Math.min(cfg.width, 512), th = Math.min(cfg.height, 512);
			const img = g.createImageData(tw, th), px = new Uint32Array(img.data.buffer);
			for (let i = 0; i < 6; i++) {
				for (let k = 0; k < px.length; k++) px[k] = (Math.random() * 0xffffffff) | 0xff000000;
				for (let y = 0; y < cfg.height; y += th) for (let x = 0; x < cfg.width; x += tw) g.putImageData(img, x, y);
				const f = new VideoFrame(c, { timestamp: i * Math.round(1e6 / (cfg.framerate || 30)) });
				enc.encode(f, { keyFrame: i === 0 });
				f.close();
			}
			await enc.flush();
		} catch (e) { failed = failed || e; }
		try { if (enc.state !== "closed") enc.close(); } catch (e) { /* már zárva */ }
		return !failed && got > 0 ? null : (failed || new Error(T("nem adott kimenetet")));
	}

	async function pickCodec(w, h, fps, bitrate, softwareOnly) {
		let lastErr = null;
		for (const hw of softwareOnly ? ["prefer-software"] : ["no-preference", "prefer-software"]) {
			for (const codec of CODECS) {
				const cfg = { codec, width: w, height: h, bitrate, framerate: fps, latencyMode: "quality",
				              hardwareAcceleration: hw, avc: { format: "avc" } };
				try {
					const s = await VideoEncoder.isConfigSupported(cfg);
					if (!s.supported) continue;
				} catch (e) { continue; }
				lastErr = await testConfig(cfg);
				if (!lastErr) return cfg;
				console.warn("Videókódoló beállítás nem működik:", codec, hw, lastErr);
			}
		}
		throw new Error(T("A böngésző nem tud {0}×{1} H.264 videót kódolni", w, h) +
		                (lastErr ? ` (${lastErr.message})` : "") + T(". Válassz kisebb felbontást vagy bitrátát."));
	}

	async function openTarget(suggested, reuseHandle) {
		// Chrome/Edge: közvetlenül fájlba ír (nagy videónál sem fogy el a memória)
		if (window.showSaveFilePicker) {
			const handle = reuseHandle || await window.showSaveFilePicker({
				suggestedName: suggested,
				types: [{ description: T("MP4 videó"), accept: { "video/mp4": [".mp4"] } }],
			});
			const stream = await handle.createWritable();   // újrakezdéskor felülírja a fájlt
			return { handle, target: new Mp4Muxer.FileSystemWritableFileStreamTarget(stream),
			         finish: async () => { await stream.close(); return handle.name; },
			         abort: async () => { try { await stream.abort(); } catch (e) { /* már zárva */ } } };
		}
		const target = new Mp4Muxer.ArrayBufferTarget();
		return { target, finish: async () => {
			const a = document.createElement("a");
			a.href = URL.createObjectURL(new Blob([target.buffer], { type: "video/mp4" }));
			a.download = suggested;
			a.click();
			setTimeout(() => URL.revokeObjectURL(a.href), 60000);
			return suggested;
		}, abort: async () => {} };
	}

	async function createWriter(w, h, fps, bitrate, name, opts = {}) {
		if (typeof VideoEncoder === "undefined")
			throw new Error(T("A böngésző nem támogatja a videókódolást."));
		const cfg = await pickCodec(w, h, fps, bitrate, opts.softwareOnly);
		const out = await openTarget(name, opts.handle);
		const muxer = new Mp4Muxer.Muxer({ target: out.target, fastStart: false,
		                                   video: { codec: "avc", width: w, height: h, frameRate: fps },
		                                   firstTimestampBehavior: "offset" });
		let err = null;
		const frameDur = Math.round(1e6 / fps);
		const enc = new VideoEncoder({
			// a szoftveres kódoló nem tölti ki a képkocka időtartamát → mi adjuk meg (1/fps)
			output: (chunk, meta) => {
				try {
					const data = new Uint8Array(chunk.byteLength);
					chunk.copyTo(data);
					const dur = Number.isFinite(chunk.duration) && chunk.duration > 0 ? chunk.duration : frameDur;
					muxer.addVideoChunkRaw(data, chunk.type, chunk.timestamp, dur, meta);
				} catch (e) { err = err || e; }
			},
			error: e => { err = err || e; },
		});
		enc.configure(cfg);
		// fix méretű köztes vászon: ha közben átméreteződik az ablak, a videó mérete akkor sem változik
		const stage = new OffscreenCanvas(w, h), g = stage.getContext("2d");
		let n = 0, firstTs = null, lastTs = -1, pending = false;
		const fail = () => Object.assign(new Error(T("A videókódoló leállt: ") + (err && err.message ? err.message : err)),
		                                 { encoderError: true });
		const api = {
			software: cfg.hardwareAcceleration === "prefer-software",
			handle: out.handle,
			codec: cfg.codec,
			busy: () => pending || enc.encodeQueueSize > 4,
			failed: () => err ? fail() : null,
			async add(src, tsMicro, keyFrame) {
				if (err || enc.state === "closed") throw fail();
				pending = true;
				try {
					while (enc.encodeQueueSize > 4 && !err) await new Promise(r => setTimeout(r, 4));
					if (err || enc.state === "closed") throw fail();
					const ts = Math.max(Math.round(tsMicro), lastTs + 1);     // mindig növekvő időbélyeg
					g.drawImage(src, 0, 0, w, h);
					const f = new VideoFrame(stage, { timestamp: ts, duration: frameDur });
					try { enc.encode(f, { keyFrame: keyFrame || n % (fps * 2) === 0 }); }
					finally { f.close(); }
					if (firstTs === null) firstTs = ts;
					lastTs = ts;
					n++;
				} finally { pending = false; }
			},
			async close() {
				// ha a kódoló menet közben leállt, az addig elkészült részt akkor is elmentjük
				try { if (enc.state !== "closed") await enc.flush(); } catch (e) { err = err || e; }
				try { if (enc.state !== "closed") enc.close(); } catch (e) { /* már zárva */ }
				if (!n) { await out.abort(); throw err ? fail() : new Error(T("Nem készült egy képkocka sem.")); }
				muxer.finalize();
				return out.finish();
			},
			async abort() {
				try { if (enc.state !== "closed") enc.close(); } catch (e) { /* már zárva */ }
				await out.abort();
			},
			frames: () => n,
			seconds: () => firstTs === null ? 0 : (lastTs - firstTs) / 1e6 + 1 / fps,
		};
		return api;
	}

	// ------------------------------------------------------------------ felbontás
	// A Potree EDL-renderelője a vászon "CSS" méretével számol, ezért a natív felbontást a scaleFactor adja
	// (a vászon puffere nagyobb, a megjelenítés CSS-ben a helyén marad).
	const area = () => viewer.renderArea;
	let saved = null;

	function enterCapture(mode) {
		const a = area();
		saved = { sf: viewer.scaleFactor, style: a.getAttribute("style") || "" };
		document.body.classList.add("vid-capturing");
		if (mode === "native") {
			viewer.scaleFactor = window.devicePixelRatio || 1;
		} else {
			const [W, H] = mode.split("x").map(Number);
			const maxW = a.parentElement.clientWidth, maxH = a.parentElement.clientHeight;
			let sf = SCALES.find(s => Number.isInteger(W / s) && Number.isInteger(H / s) && W / s <= maxW && H / s <= maxH);
			if (!sf) sf = SCALES.find(s => Number.isInteger(W / s) && Number.isInteger(H / s)) || 1;
			a.style.width = (W / sf) + "px";
			a.style.height = (H / sf) + "px";
			a.style.right = "auto";
			a.style.bottom = "auto";
			viewer.scaleFactor = sf;
		}
	}

	function leaveCapture() {
		if (!saved) return;
		viewer.scaleFactor = saved.sf;
		area().setAttribute("style", saved.style);
		document.body.classList.remove("vid-capturing");
		saved = null;
	}

	async function captureSize() {
		await sleepFrame(); await sleepFrame();          // a Potree a következő képkockánál méretez át
		const c = canvas();
		return [even(c.width), even(c.height)];
	}

	function settings() {
		return { res: $id("vid_res").value, fps: Number($id("vid_fps").value),
		         bitrate: Number($id("vid_bitrate").value) * 1e6 };
	}

	function fileName(kind) {
		const d = new Date(), p = n => String(n).padStart(2, "0");
		const base = (document.title.split(" – ")[0] || "pontfelho").replace(/[\\/:*?"<>|]+/g, "_");
		return `${base}_${kind}_${d.getFullYear()}${p(d.getMonth() + 1)}${p(d.getDate())}_${p(d.getHours())}${p(d.getMinutes())}.mp4`;
	}

	// ------------------------------------------------------------------ élő felvétel (képernyőfelvétel)
	// A Chrome saját felvevőjét (MediaRecorder) használja – ugyanaz, mint egy képernyőfelvevő program,
	// ezért nem függ a videókártya kódolójának beállításától. Két forrás:
	//  - "canvas": csak a 3D-s kép (menük, panelek nélkül)
	//  - "screen": a képernyő / ablak / böngészőfül, ahogy látod (a Chrome megkérdezi, mit vegyen fel)
	let live = null;

	function recorderType() {
		// 5.2-es szint kell a 4K 60 fps-hez (az 5.1 csak 4K 30 fps-ig érvényes)
		const types = ["video/mp4;codecs=avc1.640034", "video/mp4;codecs=avc1.640033","video/mp4;codecs=avc1.640028", "video/mp4;codecs=avc1",
		               "video/mp4", "video/webm;codecs=h264", "video/webm;codecs=vp9", "video/webm"];
		return types.find(t => window.MediaRecorder && MediaRecorder.isTypeSupported(t)) || null;
	}

	async function toggleLive() {
		if (live) return stopLive();
		if (busy) return;
		const s = settings(), src = $id("vid_src").value;
		const type = recorderType();
		if (!type) { status(T("A böngésző nem támogatja a videófelvételt."), true); return; }
		const ext = type.startsWith("video/mp4") ? "mp4" : "webm";
		let stream;
		try {
			if (src === "screen") {
				stream = await navigator.mediaDevices.getDisplayMedia({
					video: { frameRate: { ideal: s.fps, max: s.fps }, width: { ideal: 7680 }, height: { ideal: 4320 } },
					audio: false, preferCurrentTab: true, selfBrowserSurface: "include", surfaceSwitching: "include",
				});
			} else {
				enterCapture(s.res);
				await captureSize();
				stream = canvas().captureStream(s.fps);
			}
		} catch (e) {
			leaveCapture();
			status(e.name === "NotAllowedError" ? T("Felvétel megszakítva.") : T("Hiba: ") + e.message, e.name !== "NotAllowedError");
			return;
		}
		const track = stream.getVideoTracks()[0];
		const set = track.getSettings ? track.getSettings() : {};
		const chunks = [];
		let rec;
		try {
			rec = new MediaRecorder(stream, { mimeType: type, videoBitsPerSecond: s.bitrate });
		} catch (e) {
			stream.getTracks().forEach(t => t.stop());
			leaveCapture();
			status(T("Hiba: ") + e.message, true);
			return;
		}
		rec.ondataavailable = e => { if (e.data && e.data.size) chunks.push(e.data); };
		const t0 = performance.now();
		live = { rec, stream, chunks, t0, ext, size: () => chunks.reduce((n, c) => n + c.size, 0) };
		const done = new Promise(r => { rec.onstop = r; });
		live.done = done;
		rec.onerror = e => { live && (live.error = e.error || e); stopLive(); };
		track.addEventListener("ended", () => { if (live) stopLive(); });   // "Megosztás leállítása" a Chrome sávjában
		rec.start(1000);
		setBusy(true, "live");
		$id("vid_rec").textContent = T("■ Leállítás");
		$id("vid_rec").classList.add("rec");
		const tick = () => {
			if (!live) return;
			const cur = track.getSettings ? track.getSettings() : set;
			const dims = src === "screen" ? `${cur.width || "?"}×${cur.height || "?"}` : `${canvas().width}×${canvas().height}`;
			status(T("● Felvétel: {0} · {1} · {2} MB", fmtTime((performance.now() - t0) / 1000), dims, (live.size() / 1048576).toFixed(0)));
			setTimeout(tick, 500);
		};
		tick();
	}

	async function stopLive() {
		const l = live;
		if (!l) return;
		live = null;
		status(T("Videó lezárása…"));
		try { if (l.rec.state !== "inactive") l.rec.stop(); } catch (e) { /* már leállt */ }
		await Promise.race([l.done, new Promise(r => setTimeout(r, 5000))]);
		l.stream.getTracks().forEach(t => t.stop());
		$id("vid_rec").textContent = T("● Felvétel");
		$id("vid_rec").classList.remove("rec");
		leaveCapture();
		setBusy(false);
		updateKeys();
		if (!l.chunks.length) { status(T("Nem készült felvétel") + (l.error ? `: ${l.error.message || l.error}` : "."), true); return; }
		const name = fileName(T("felvetel")).replace(/\.mp4$/, "." + l.ext);
		const a = document.createElement("a");
		a.href = URL.createObjectURL(new Blob(l.chunks, { type: l.rec.mimeType || "video/" + l.ext }));
		a.download = name;
		a.click();
		setTimeout(() => URL.revokeObjectURL(a.href), 120000);
		const secs = (performance.now() - l.t0) / 1000;
		status(T("Kész: {0} ({1}, {2} MB) – a Letöltések mappába mentve.", name, fmtTime(secs), (l.size() / 1048576).toFixed(0)) +
		       (l.error ? T(" Figyelem: hiba miatt leállt ({0}).", l.error.message || l.error) : ""), !!l.error);
	}

	// ------------------------------------------------------------------ útvonal (flyover)
	const V = (a) => viewer.scene.view.position.clone().set(a[0], a[1], a[2]);

	// centripetális Catmull–Rom görbe (alfa = 0,5) a pontokon át; u: 0..1
	function catmull(pts) {
		const n = pts.length;
		const ext = [];
		ext.push(pts[0].map((v, k) => 2 * v - pts[1][k]));          // végpontok tükrözése
		pts.forEach(q => ext.push(q));
		ext.push(pts[n - 1].map((v, k) => 2 * v - pts[n - 2][k]));
		const d = (a, b) => Math.pow(Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2]), 0.5) || 1e-6;
		const lerp = (a, b, ta, tb, t) => a.map((v, k) => ((tb - t) * v + (t - ta) * b[k]) / (tb - ta));
		return (u) => {
			const segs = n - 1;
			let x = Math.min(segs - 1e-9, Math.max(0, u * segs));
			const i = Math.floor(x), f = x - i;
			const p0 = ext[i], p1 = ext[i + 1], p2 = ext[i + 2], p3 = ext[i + 3];
			const t0 = 0, t1 = t0 + d(p0, p1), t2 = t1 + d(p1, p2), t3 = t2 + d(p2, p3);
			const t = t1 + f * (t2 - t1);
			const a1 = lerp(p0, p1, t0, t1, t), a2 = lerp(p1, p2, t1, t2, t), a3 = lerp(p2, p3, t2, t3, t);
			const b1 = lerp(a1, a2, t0, t2, t), b2 = lerp(a2, a3, t1, t3, t);
			return lerp(b1, b2, t1, t2, t);
		};
	}

	function addKey() {
		const v = viewer.scene.view;
		const p = v.position.clone(), t = v.getPivot();
		keys.push({ p: [p.x, p.y, p.z], t: [t.x, t.y, t.z] });
		curKey = keys.length - 1;
		updateKeys();
	}

	let curKey = -1;   // az utoljára felkeresett kulcspont (kiemelve a listában)
	function gotoKey(i) {
		if (!keys[i]) return;
		curKey = i;
		applyCam({ p: V(keys[i].p), t: V(keys[i].t) });
		updateKeys();
	}
	function setKeyFromView(i) {
		const v = viewer.scene.view, p = v.position.clone(), t = v.getPivot();
		keys[i] = { p: [p.x, p.y, p.z], t: [t.x, t.y, t.z] };
		curKey = i;
		status(T("{0}. kulcspont frissítve.", i + 1));
		updateKeys();
	}
	function renderKeyList() {
		const el = $id("vid_keylist");
		if (!el) return;
		el.innerHTML = keys.map((k, i) => `<div class="vk${i === curKey ? " cur" : ""}">
			<span class="no" data-go="${i}" title="${T("Ugrás")}">${T("{0}. kulcspont", i + 1)}</span>
			<button data-set="${i}" title="${T("Felülírás a jelenlegi nézettel")}">⟳</button>
			<button data-up="${i}" title="${T("Előbbre")}" ${i === 0 ? "disabled" : ""}>↑</button>
			<button data-dn="${i}" title="${T("Hátrébb")}" ${i === keys.length - 1 ? "disabled" : ""}>↓</button>
			<button class="del" data-del="${i}" title="${T("Törlés")}">✕</button></div>`).join("");
		const on = (attr, fn) => el.querySelectorAll(`[data-${attr}]`).forEach(b => b.onclick = () => { if (!busy) fn(+b.dataset[attr]); });
		on("go", gotoKey);
		on("set", setKeyFromView);
		on("up", i => { [keys[i - 1], keys[i]] = [keys[i], keys[i - 1]]; curKey = i - 1; updateKeys(); });
		on("dn", i => { [keys[i + 1], keys[i]] = [keys[i], keys[i + 1]]; curKey = i + 1; updateKeys(); });
		on("del", i => { keys.splice(i, 1); curKey = Math.min(curKey, keys.length - 1); updateKeys(); });
	}

	function updateKeys() {
		renderKeyList();
		$id("vid_keys").textContent = keys.length ? String(keys.length) : "–";
		const can = keys.length >= 2 && !busy;
		$id("vid_play").disabled = !can;
		$id("vid_render").disabled = !can;
		$id("vid_undo").disabled = !keys.length || busy;
		$id("vid_clear").disabled = !keys.length || busy;
		$id("vid_save").disabled = !keys.length || busy;
	}

	// Catmull–Rom görbe a kulcspontokon át, egyenletes sebességgel (ívhossz szerint)
	function buildPath() {
		const fP = catmull(keys.map(k => k.p)), fT = catmull(keys.map(k => k.t));
		const curveP = { getPoint: u => V(fP(u)) }, curveT = { getPoint: u => V(fT(u)) };
		const N = Math.max(200, keys.length * 200);
		const len = [0];
		let prev = curveP.getPoint(0);
		for (let i = 1; i <= N; i++) {
			const q = curveP.getPoint(i / N);
			len.push(len[i - 1] + q.distanceTo(prev) + 1e-9);
			prev = q;
		}
		const total = len[N];
		const ease = $id("vid_ease").checked;
		return (t) => {                           // t: 0..1 idő → kamera
			if (ease) t = t * t * (3 - 2 * t);
			const target = t * total;
			let lo = 0, hi = N;
			while (hi - lo > 1) { const m = (lo + hi) >> 1; if (len[m] < target) lo = m; else hi = m; }
			const u = (lo + (target - len[lo]) / Math.max(1e-9, len[hi] - len[lo])) / N;
			return { p: curveP.getPoint(Math.min(1, u)), t: curveT.getPoint(Math.min(1, u)) };
		};
	}

	function applyCam(c) {
		const v = viewer.scene.view;
		v.position.copy(c.p);
		v.lookAt(c.t);
	}

	async function playPreview() {
		if (keys.length < 2 || busy) return;
		const path = buildPath(), dur = Number($id("vid_dur").value);
		setBusy(true, "render");
		cancel = false;
		const t0 = performance.now();
		while (!cancel) {
			const t = (performance.now() - t0) / 1000 / dur;
			if (t >= 1) break;
			applyCam(path(t));
			status(T("Előnézet: {0} / {1}", fmtTime(t * dur), fmtTime(dur)));
			await sleepFrame();
		}
		applyCam(path(1));
		status(cancel ? T("Előnézet megszakítva.") : T("Előnézet vége."));
		setBusy(false);
		updateKeys();
	}

	// minden képkockánál megvárjuk, hogy a látható pontok betöltődjenek → egyenletes, éles videó
	async function settle(maxMs) {
		const pc = viewer.scene.pointclouds[0];
		const t0 = performance.now();
		let lastN = -1, stable = 0;
		await sleepFrame();
		while (performance.now() - t0 < maxMs) {
			await sleepFrame();
			const n = pc ? pc.numVisiblePoints : 0;
			const drawn = pc ? (pc.visibleNodes || []).reduce((k, x) => k + (x.geometryNode ? x.geometryNode.numPoints : 0), 0) : 0;
			if (n === lastN && Potree.numNodesLoading === 0 && drawn >= n * 0.98) { if (++stable >= 2) return; }
			else stable = 0;
			lastN = n;
		}
	}

	async function renderVideo() {
		if (keys.length < 2 || busy) return;
		const s = settings(), dur = Number($id("vid_dur").value);
		const frames = Math.max(2, Math.round(dur * s.fps));
		const path = buildPath();
		cancel = false;
		let writer = null;
		try {
			enterCapture(s.res);
			const [w, h] = await captureSize();
			writer = await createWriter(w, h, s.fps, s.bitrate, fileName("flyover"));
			setBusy(true, "render");
			let note = "";
			for (;;) {
				const kind = writer.software ? T("szoftveres") : T("hardveres/automatikus");
				const t0 = performance.now();
				try {
					for (let i = 0; i < frames && !cancel; i++) {
						applyCam(path(i / (frames - 1)));
						await settle(i === 0 ? 20000 : 4000);
						await writer.add(canvas(), i * 1e6 / s.fps, i === 0);
						if (i % 5 === 0) {
							const el = (performance.now() - t0) / 1000, eta = el / (i + 1) * (frames - i - 1);
							status(T("Renderelés: {0} / {1} képkocka ({2}×{3}, {4} kódoló) · hátravan kb. {5}", i + 1, frames, w, h, kind, fmtTime(eta)) + note);
						}
					}
					break;
				} catch (e) {
					// a hardveres kódoló menet közben is leállhat (pl. 4K, 60 fps, nagy bitráta) → újrakezdés szoftveresen
					if (!e.encoderError || writer.software || cancel) throw e;
					console.warn("Hardveres kódoló leállt, újrakezdés szoftveresen:", e);
					const handle = writer.handle;
					await writer.abort();
					writer = null;
					note = T(" – a hardveres kódoló leállt ({0}), szoftveresen újrakezdve", e.message.replace(T("A videókódoló leállt: "), ""));
					status(T("A hardveres kódoló leállt, újrakezdés szoftveres kódolással…"));
					writer = await createWriter(w, h, s.fps, s.bitrate, fileName("flyover"), { softwareOnly: true, handle });
				}
			}
			status(T("Videó lezárása…"));
			const name = await writer.close();
			status(cancel ? T("Megszakítva – az eddigi rész mentve: {0}", name)
			              : T("Kész: {0} ({1}×{2}, {3} fps, {4}, {5} kódolás)", name, w, h, s.fps, fmtTime(dur), writer.software ? T("szoftveres") : T("hardveres/automatikus")) + note);
		} catch (e) {
			let saved = null;
			if (writer && writer.frames() > 0) { try { saved = await writer.close(); } catch (e2) { await writer.abort(); } }
			else if (writer) await writer.abort();
			if (e.name === "AbortError") status(T("Mentés megszakítva."));
			else status(T("Hiba: ") + e.message + (saved ? T(" – az addig elkészült rész mentve: {0}", saved) : ""), true);
		}
		leaveCapture();
		setBusy(false);
		updateKeys();
	}

	// útvonal mentése / betöltése JSON-ként (a kulcspontok így nem vesznek el bezáráskor)
	function savePath() {
		const a = document.createElement("a");
		a.href = URL.createObjectURL(new Blob([JSON.stringify({ keys, duration: Number($id("vid_dur").value) }, null, 1)],
		                                      { type: "application/json" }));
		a.download = "flyover_utvonal.json";
		a.click();
	}

	function loadPath(file) {
		file.text().then(txt => {
			const d = JSON.parse(txt);
			if (!Array.isArray(d.keys)) throw new Error(T("hibás fájl"));
			keys.length = 0;
			d.keys.forEach(k => keys.push({ p: k.p, t: k.t }));
			if (d.duration) $id("vid_dur").value = d.duration;
			updateKeys();
			if (keys.length) applyCam({ p: V(keys[0].p), t: V(keys[0].t) });
			status(T("Útvonal betöltve: {0} kulcspont.", keys.length));
		}).catch(e => status(T("Az útvonal nem tölthető be: ") + e.message, true));
	}

	// ------------------------------------------------------------------ indítás
	window.PontfelhoVideo = {
		_debug: { keys, buildPath: () => buildPath() },
		init(v) {
			viewer = v;
			panel = $id("vid_panel");
			$id("vid_rec").onclick = toggleLive;
			$id("vid_add").onclick = addKey;
			$id("vid_undo").onclick = () => { keys.pop(); updateKeys(); };
			$id("vid_clear").onclick = () => { if (confirm(T("Törlöd az összes kulcspontot?"))) { keys.length = 0; updateKeys(); } };
			$id("vid_play").onclick = playPreview;
			$id("vid_render").onclick = renderVideo;
			$id("vid_cancel").onclick = () => { cancel = true; };
			$id("vid_save").onclick = savePath;
			$id("vid_load").onclick = () => $id("vid_file").click();
			$id("vid_file").onchange = e => { if (e.target.files[0]) loadPath(e.target.files[0]); e.target.value = ""; };
			$id("vid_first").onclick = () => gotoKey(0);
			const dpr = window.devicePixelRatio || 1;
			$id("vid_res").options[0].text = T("Natív (ablak × {0})", dpr.toFixed(2).replace(/\.?0+$/, ""));
			if (!window.isSecureContext)
				status(T("Hálózati elérésnél a flyover videó nem érhető el."), true);
			else if (typeof VideoEncoder === "undefined")
				status(T("A böngésző nem támogatja a videókódolást."), true);
			updateKeys();
		},
	};
})();
