// Point Cloud Hoster – saját nézőfelület a megjelenítő motor fölött:
// eszközsor (mérés, vágás, navigáció, nézetek), mérések listája, kép- és navigációs beállítások.
"use strict";
const PontfelhoUI = (() => {
	const I = {   // ikonok (24×24, vonalas)
		point: '<circle cx="12" cy="12" r="7"/><circle cx="12" cy="12" r="1.6" fill="currentColor"/><path d="M12 2v3M12 19v3M2 12h3M19 12h3"/>',
		distance: '<path d="M4 18L20 6"/><path d="M2.5 15.5l3 3M18.5 4.5l3 3"/>',
		polyline: '<path d="M3 18l5-9 6 5 7-9"/><circle cx="3" cy="18" r="1.4" fill="currentColor"/><circle cx="8" cy="9" r="1.4" fill="currentColor"/><circle cx="14" cy="14" r="1.4" fill="currentColor"/><circle cx="21" cy="5" r="1.4" fill="currentColor"/>',
		copy: '<rect x="8" y="8" width="12" height="12" rx="2"/><path d="M16 8V5a1 1 0 0 0-1-1H5a1 1 0 0 0-1 1v10a1 1 0 0 0 1 1h3"/>',
		height: '<path d="M12 3v15"/><path d="M8.5 6.5L12 3l3.5 3.5"/><path d="M5 21h14"/>',
		angle: '<path d="M5 19L19 5"/><path d="M5 19h15"/><path d="M11 19a6 6 0 0 0-1.8-4.2"/>',
		area: '<path d="M5 8l6-4 8 5-2 10H7z" fill="currentColor" fill-opacity=".15"/>',
		volume: '<path d="M12 3l8 4.5v9L12 21l-8-4.5v-9z"/><path d="M4 7.5l8 4.5 8-4.5M12 12v9"/>',
		profile: '<path d="M3 17l4-6 3 3 4-7 3 5 4-3"/><path d="M3 21h18" stroke-dasharray="2 2"/>',
		trash: '<path d="M4 7h16M9 7V4h6v3M6 7l1 13h10l1-13"/>',
		clipbox: '<path d="M12 3l8 4.5v9L12 21l-8-4.5v-9z" stroke-dasharray="2.5 2"/><path d="M8 11l3 3 5-6"/>',
		clippoly: '<path d="M4 9l7-5 9 6-3 10H6z" stroke-dasharray="2.5 2"/>',
		cliptask: '<path d="M4 12h16"/><path d="M7 8V5h10v3M7 16v3h10v-3"/>',
		orbit: '<ellipse cx="12" cy="12" rx="9" ry="4"/><path d="M12 3a9 4 90 0 1 0 18" /><circle cx="12" cy="12" r="1.5" fill="currentColor"/>',
		fly: '<path d="M3 11l18-7-7 18-2.5-8z"/><path d="M11.5 14L21 4"/>',
		earth: '<path d="M8 13V5.5a1.5 1.5 0 0 1 3 0V11M11 10V4.5a1.5 1.5 0 0 1 3 0V11M14 10.5V6a1.5 1.5 0 0 1 3 0v8a7 7 0 0 1-7 7 6 6 0 0 1-5-3l-2.5-4.5a1.5 1.5 0 0 1 2.6-1.5L8 13"/>',
		fit: '<path d="M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5"/><rect x="8" y="8" width="8" height="8" rx="1"/>',
		views: '<path d="M12 3l8 4.5v9L12 21l-8-4.5v-9z"/><path d="M4 7.5l8 4.5 8-4.5M12 12v9"/><path d="M12 3l8 4.5L12 12 4 7.5z" fill="currentColor" fill-opacity=".25"/>',
		ortho: '<rect x="5" y="5" width="14" height="14" rx="1"/><path d="M5 12h14M12 5v14"/>',
		persp: '<path d="M7 5h10l4 14H3z"/><path d="M5 12h14M12 5v14"/>',
		target: '<circle cx="12" cy="12" r="8"/><circle cx="12" cy="12" r="3"/>',
	};
	const svg = k => `<svg viewBox="0 0 24 24">${I[k]}</svg>`;
	const fmt = (v, d = 3) => v.toLocaleString(PR_LOCALE, { minimumFractionDigits: d, maximumFractionDigits: d });
	let viewer, pc, bar, toast, toastT, measBody, counters = {};

	function show(msg, ms = 2600) {
		toast.textContent = msg;
		toast.classList.add("show");
		clearTimeout(toastT);
		toastT = setTimeout(() => toast.classList.remove("show"), ms);
	}

	function btn(icon, tip, onClick, extra = "") {
		const b = document.createElement("button");
		b.className = "ui-btn " + extra;
		b.innerHTML = icon.startsWith("<") || !I[icon] ? icon : svg(icon);
		if (tip) b.dataset.tip = tip;
		b.onclick = e => { e.stopPropagation(); closeMenus(); onClick(b, e); };
		bar.appendChild(b);
		return b;
	}
	const sep = () => bar.appendChild(Object.assign(document.createElement("span"), { className: "sep" }));

	function closeMenus() { document.querySelectorAll(".ui-menu").forEach(m => m.remove()); }
	function menu(anchor, items) {
		const m = document.createElement("div");
		m.className = "ui-menu";
		for (const it of items) {
			const d = document.createElement("div");
			d.innerHTML = `<span>${it.label}</span>` + (it.key ? `<kbd>${it.key}</kbd>` : "");
			if (it.on) d.classList.add("on");
			d.onclick = e => { e.stopPropagation(); closeMenus(); it.run(); };
			m.appendChild(d);
		}
		const r = anchor.getBoundingClientRect();
		m.style.left = r.left + "px";
		m.style.top = (r.bottom + 6) + "px";
		document.body.appendChild(m);
	}

	// ---------------------------------------------------------------- mérések
	const KIND = {
		point: { n: T("Pont"), o: { showDistances: false, showAngles: false, showCoordinates: true, showArea: false, closed: true, maxMarkers: 1 } },
		distance: { n: T("Távolság"), need: 2, o: { showDistances: true, showArea: false, closed: false, maxMarkers: 2 } },
		polyline: { n: T("Vonallánc"), need: Infinity, o: { showDistances: true, showArea: false, closed: false } },
		height: { n: T("Magasság"), o: { showDistances: false, showHeight: true, showArea: false, closed: false, maxMarkers: 2 } },
		angle: { n: T("Szög"), need: 3, o: { showDistances: false, showAngles: true, showArea: false, closed: false, maxMarkers: 3 } },
		area: { n: T("Terület"), o: { showDistances: true, showArea: true, closed: true } },
	};
	// lépésenkénti útmutató a felvétel közben (távolság, vonallánc, szög)
	const STEPS = {
		distance: [T("Kattints a <b>kezdőpontra</b>."), T("Kattints a <b>végpontra</b>.")],
		angle: [T("Kattints az <b>egyik szár végére</b>."), T("Kattints a <b>csúcspontra</b> – itt mérjük a szöget."),
			T("Kattints a <b>másik szár végére</b>.")],
	};
	let active = null, hintEl;   // a folyamatban lévő mérés: { m, kind, placed, need }

	function hintHtml(a) {
		const k = a.kind;
		if (k === "polyline") {
			if (a.placed === 0) return `${T("Vonallánc · Kattints a <b>kezdőpontra</b>.")} <span><kbd>Esc</kbd> ${T("mégse")}</span>`;
			return `${T("Vonallánc · {0}. pont kész – kattints a következőre.", a.placed)} <span><kbd>Enter</kbd> ${T("vagy jobb klikk: kész")}`
				+ ` · <kbd>Backspace</kbd> ${T("utolsó pont vissza")} · <kbd>Esc</kbd> ${T("mégse")}</span>`;
		}
		const steps = STEPS[k];
		return `${KIND[k].n} · <i>${a.placed + 1}/${steps.length}</i> ${steps[Math.min(a.placed, steps.length - 1)]}`
			+ ` <span><kbd>Esc</kbd> ${T("mégse")}</span>`;
	}
	function updHint() {
		if (!active) { hintEl.classList.remove("show"); return; }
		hintEl.innerHTML = hintHtml(active);
		hintEl.classList.add("show");
	}
	function endActive() { active = null; updHint(); refreshList(); }
	function dropDrag() { if (viewer.inputHandler) viewer.inputHandler.drag = null; }
	function cancelActive() {          // félkész mérés eldobása
		if (!active) return;
		const { m, kind } = active;
		viewer.dispatchEvent({ type: "cancel_insertions" });
		dropDrag();
		viewer.scene.removeMeasurement(m);
		counters[kind] = Math.max(0, (counters[kind] || 1) - 1);
		endActive();
	}
	function finishPolyline() {        // vonallánc lezárása (a kurzort követő pont nélkül)
		if (!active) return;
		viewer.dispatchEvent({ type: "cancel_insertions" });
		dropDrag();
		if (active.m.points.length < 2) return cancelActive();
		endActive();
	}
	function stopActive() {            // új eszköz indításakor: a kész vonallánc marad, a félkész mérés törlődik
		if (!active) return;
		if (active.kind === "polyline" && active.placed >= 2) finishPolyline();
		else cancelActive();
	}
	function onCanvasUp(e) {
		const a = active;
		if (!a) return;
		setTimeout(() => {               // a megjelenítő motor saját kezelője után
			if (active !== a) return;
			if (e.button === 0) {
				a.placed++;
				if (a.placed >= a.need) return endActive();
			} else if (e.button === 2) {
				if (a.kind === "polyline" && a.placed >= 2) return endActive();
				return cancelActive();
			}
			updHint();
		}, 0);
	}
	function onKey(e) {
		if (!active) return;
		const t = e.target;
		if (t && (t.tagName === "INPUT" || t.tagName === "SELECT" || t.tagName === "TEXTAREA")) return;
		if (e.key === "Escape") { e.preventDefault(); cancelActive(); }
		else if (e.key === "Enter" && active.kind === "polyline") { e.preventDefault(); finishPolyline(); }
		else if (e.key === "Backspace" && active.kind === "polyline" && active.placed > 0) {
			e.preventDefault();
			active.m.removeMarker(active.m.points.length - 2);   // az utolsó lerakott pont (a kurzoros marad)
			active.placed--;
			updHint();
		}
	}

	function measure(kind) {
		stopActive();
		const k = KIND[kind];
		counters[kind] = (counters[kind] || 0) + 1;
		const m = viewer.measuringTool.startInsertion({ ...k.o, name: `${k.n} ${counters[kind]}` });
		m.uiKind = kind;
		if (k.need) { active = { m, kind, placed: 0, need: k.need }; updHint(); }
		else show(kind === "point" ? T("Kattints a pontra.") : T("Pontok felvétele: bal klikk · befejezés: jobb klikk"));
	}

	// 3D feliratok: magyar számformátum, mm pontosság; szögnél csak a csúcs szöge
	function label(L, text) {
		if (!L._prSet) { L._prSet = L.setText.bind(L); L.setText = () => {}; }   // a motor saját szövegét nem használjuk
		if (L._prText !== text) { L._prText = text; L._prSet(text); }
	}
	function relabel() {
		for (const m of viewer.scene.measurements) {
			const k = m.uiKind, P = m.points;
			if (k === "distance" || k === "polyline") {
				m.edgeLabels.forEach((L, i) => {
					if (i < P.length - 1) label(L, fmt(P[i].position.distanceTo(P[i + 1].position)) + " m");
				});
			} else if (k === "angle") {
				m.angleLabels.forEach((L, i) => {
					if (i !== 1) { L.visible = false; return; }
					if (P.length >= 3) label(L, fmt(m.getAngle(1) * 180 / Math.PI, 2) + "°");
				});
			}
		}
	}
	function volume() {
		stopActive();
		counters.volume = (counters.volume || 0) + 1;
		const v = viewer.volumeTool.startInsertion();
		v.name = `${T("Térfogat")} ${counters.volume}`;
		show(T("Kattints a doboz helyére, majd méretezd a fogantyúkkal."));
	}
	function profile() {
		stopActive();
		counters.profile = (counters.profile || 0) + 1;
		const p = viewer.profileTool.startInsertion();
		p.name = `${T("Metszet")} ${counters.profile}`;
		show(T("Metszetvonal: bal klikk · befejezés: jobb klikk"));
		const done = () => {
			viewer.renderer.domElement.removeEventListener("mouseup", onUp);
			if (p.points.length >= 2 && viewer.profileWindow) {
				viewer.profileWindow.show();
				viewer.profileWindowController.setProfile(p);
			}
		};
		const onUp = e => { if (e.button === 2) setTimeout(done, 50); };
		viewer.renderer.domElement.addEventListener("mouseup", onUp);
	}
	function removeAll() {
		stopActive();
		const s = viewer.scene;
		while (s.measurements.length) s.removeMeasurement(s.measurements[0]);
		while (s.profiles.length) s.removeProfile(s.profiles[0]);
		s.volumes.filter(v => !v.clip).forEach(v => s.removeVolume(v));
		if (viewer.profileWindow) viewer.profileWindow.hide();
		refreshList();
	}

	function valueOf(m) {
		if (m instanceof Potree.Profile) {
			const P = m.points || [];   // a metszet pontjai közvetlenül koordináták
			let len = 0;
			for (let i = 1; i < P.length; i++) len += P[i].distanceTo(P[i - 1]);
			return [`<b>${fmt(len)} m</b> · ${T("szélesség")} ${fmt(m.width, 2)} m`, "profile"];
		}
		if (m instanceof Potree.Volume || m instanceof Potree.BoxVolume) {
			const s = m.scale;
			return [`<b>${fmt(m.getVolume())} m³</b><br>${fmt(s.x, 2)} × ${fmt(s.y, 2)} × ${fmt(s.z, 2)} m`, "volume"];
		}
		const P = m.points ? m.points.map(p => p.position) : [];
		const kind = m.uiKind || (m.showCoordinates ? "point" : m.showHeight ? "height" : m.showAngles ? "angle"
			: m.showArea ? "area" : "distance");
		if (!P.length) return ["–", kind];
		if (kind === "point") {
			const p = P[0];
			return [`X ${fmt(p.x)}<br>Y ${fmt(p.y)}<br>Z ${fmt(p.z)}`, kind];
		}
		if (kind === "height") {
			if (P.length < 2) return ["–", kind];
			return [`<b>${fmt(Math.abs(P[1].z - P[0].z))} m</b>`, kind];
		}
		if (kind === "angle") {
			if (P.length < 3) return ["–", kind];
			if (m.closed === false || m.uiKind === "angle") {   // csúcs: a 2. pont
				const a = m.getAngle(1) * 180 / Math.PI;
				return [`<b>${fmt(a, 2)}°</b><br>${T("kiegészítő szög")} ${fmt(180 - a, 2)}°`
					+ `<br>${T("szárak:")} ${fmt(P[1].distanceTo(P[0]))} m · ${fmt(P[1].distanceTo(P[2]))} m`, kind];
			}
			const a = [0, 1, 2].map(i => m.getAngle(i) * 180 / Math.PI);   // korábbi (háromszög) szögmérés
			return [`<b>${fmt(a[1], 2)}°</b> (${fmt(a[0], 1)}° · ${fmt(a[2], 1)}°)`, kind];
		}
		if (kind === "area") {   // térbeli (kifeszített háló) terület, alatta a vízszintes vetület
			if (P.length < 3) return ["–", kind];
			const flat = m.getAreaFlatness ? m.getAreaFlatness() : 0;
			return [`<b>${fmt(m.getArea())} m²</b>`
				+ (m.getAreaHorizontal ? `<br>${T("vízszintes vetület")} ${fmt(m.getAreaHorizontal())} m²` : "")
				+ (flat > 0.005 ? `<br>${T("nem sík: eltérés a síktól {0} m", fmt(flat, 2))}` : ""), kind];
		}
		if (P.length < 2) return ["–", kind];
		if (P.length === 2 && kind !== "polyline") {           // két pont: a vetületek és a dőlés is
			const d = P[1].clone().sub(P[0]), h = Math.hypot(d.x, d.y);
			const slope = Math.atan2(Math.abs(d.z), h) * 180 / Math.PI;
			return [`<b>${fmt(d.length())} m</b><br>${T("vízszintes")} ${fmt(h)} m · ${T("magasság")} ${d.z > 0 ? "+" : d.z < 0 ? "−" : ""}${fmt(Math.abs(d.z))} m`
				+ `<br>${T("dőlés")} ${fmt(slope, 2)}°${h > 1e-9 ? ` (${fmt(Math.abs(d.z) / h * 100, 1)}%)` : ""}`, kind];
		}
		const seg = [];
		for (let i = 1; i < P.length; i++) seg.push(fmt(P[i].distanceTo(P[i - 1])));
		return [`<b>${fmt(m.getTotalDistance())} m</b><br>${T("{0} szakasz:", seg.length)} ${seg.slice(0, 8).join(" · ")}`
			+ (seg.length > 8 ? " …" : "") + " m", kind];
	}

	function copyValue(m) {
		let v = "–";
		try { v = valueOf(m)[0]; } catch (e) { /* félkész elem */ }
		const tmp = document.createElement("div");
		tmp.innerHTML = v.replace(/<br>/g, "; ");
		const text = `${m.name}: ${tmp.textContent}`;
		const ok = () => show(T("Másolva: ") + text, 2200);
		if (navigator.clipboard && window.isSecureContext) navigator.clipboard.writeText(text).then(ok, () => fallback());
		else fallback();
		function fallback() {
			const ta = Object.assign(document.createElement("textarea"), { value: text });
			ta.style.cssText = "position:fixed;opacity:0";
			document.body.appendChild(ta); ta.select();
			try { document.execCommand("copy"); ok(); } catch (e) { show(T("A másolás nem sikerült.")); }
			ta.remove();
		}
	}

	function remove(m) {
		if (active && active.m === m) { cancelActive(); return; }
		const s = viewer.scene;
		if (m instanceof Potree.Profile) { s.removeProfile(m); if (viewer.profileWindow) viewer.profileWindow.hide(); }
		else if (s.volumes.includes(m)) s.removeVolume(m);
		else s.removeMeasurement(m);
		refreshList();
	}

	let lastHtml = "";
	function refreshList() {
		const s = viewer.scene;
		const items = [...s.measurements, ...s.profiles, ...s.volumes.filter(v => !v.clip)];
		document.getElementById("ui_meas").classList.toggle("has", items.length > 0);
		const rows = items.map((m, i) => {
			let v = "–", kind = "point";
			try { [v, kind] = valueOf(m); } catch (e) { /* félkész elem */ }
			return `<div class="ui-m"><svg viewBox="0 0 24 24">${I[kind] || I.point}</svg>
				<div><div class="n">${(m.name || KIND[kind]?.n || "").replace(/</g, "&lt;")}</div><div class="v">${v}</div></div>
				<div>${m instanceof Potree.Profile ? `<button class="go" data-i="${i}" title="${T("Metszet megnyitása")}">${svg("profile")}</button>` : ""}
				<button class="cp" data-c="${i}" title="${T("Érték másolása")}">${svg("copy")}</button>
				<button data-d="${i}" title="${T("Törlés")}">${svg("trash")}</button></div></div>`;
		}).join("");
		if (rows === lastHtml) return;
		lastHtml = rows;
		measBody.innerHTML = rows;
		measBody.querySelectorAll("button[data-d]").forEach(b => b.onclick = () => remove(items[+b.dataset.d]));
		measBody.querySelectorAll("button[data-c]").forEach(b => b.onclick = () => copyValue(items[+b.dataset.c]));
		measBody.querySelectorAll("button.go").forEach(b => b.onclick = () => {
			viewer.profileWindow.show();
			viewer.profileWindowController.setProfile(items[+b.dataset.i]);
		});
	}

	// ---------------------------------------------------------------- vágás
	const CLIP = [["HIGHLIGHT", T("Kiemelés")], ["SHOW_INSIDE", T("Csak a belső rész")], ["SHOW_OUTSIDE", T("Csak a külső rész")], ["NONE", T("Kikapcsolva")]];
	function clipBox() {
		viewer.volumeTool.startInsertion({ clip: true });
		if (viewer.clipTask === Potree.ClipTask.NONE || viewer.clipTask === Potree.ClipTask.HIGHLIGHT)
			viewer.setClipTask(Potree.ClipTask.SHOW_INSIDE);
		show(T("Kattints a vágótest helyére, majd méretezd a fogantyúkkal."));
	}
	function clipPoly() {
		viewer.clippingTool.startInsertion({ type: "polygon" });
		if (viewer.clipTask === Potree.ClipTask.NONE || viewer.clipTask === Potree.ClipTask.HIGHLIGHT)
			viewer.setClipTask(Potree.ClipTask.SHOW_INSIDE);
		show(T("Sokszög a képernyőn: bal klikk · befejezés: jobb klikk"));
	}

	// ---------------------------------------------------------------- navigáció és nézetek
	let navBtns = {}, projBtn;
	function setNav(kind) {
		if (kind === "orbit") viewer.setControls(viewer.orbitControls);
		else if (kind === "earth") viewer.setControls(viewer.earthControls);
		else { viewer.setControls(viewer.fpControls); viewer.fpControls.lockElevation = false; }
		syncNav();
		if (kind === "fly") show(T("Repülés: W A S D / nyilak, egér húzásával fordulás"));
	}
	function syncNav() {
		const c = viewer.getControls();
		navBtns.orbit.classList.toggle("on", c === viewer.orbitControls);
		navBtns.earth.classList.toggle("on", c === viewer.earthControls);
		navBtns.fly.classList.toggle("on", c === viewer.fpControls);
		const ortho = viewer.scene.cameraMode === Potree.CameraMode.ORTHOGRAPHIC;
		projBtn.innerHTML = svg(ortho ? "ortho" : "persp");
		projBtn.dataset.tip = ortho ? T("Ortografikus vetítés") : T("Perspektivikus vetítés");
		projBtn.classList.toggle("on", ortho);
	}

	// ---------------------------------------------------------------- repülési sebesség: − érték +, gyorsválasztó, +/− billentyű
	const SPEEDS = [0.5, 1, 2, 5, 10, 25, 50, 100];
	const spdText = v => (v < 10 ? fmt(v, 1) : fmt(v, 0)) + " m/s";
	// a motor kameramozdulatoknál magától átírná a sebességet – amit a felhasználó beállít, az maradjon
	let userSpeed = false, rawSetSpeed = null;
	function setSpeed(v) { userSpeed = true; rawSetSpeed(Math.min(5000, Math.max(0.1, v))); }
	function speedWidget() {
		rawSetSpeed = viewer.setMoveSpeed.bind(viewer);
		viewer.setMoveSpeed = v => { if (!userSpeed) rawSetSpeed(v); };
		const minus = btn("<span style='font-size:16px'>−</span>", T("Lassabb (−)"), () => setSpeed(viewer.getMoveSpeed() / 1.5));
		const val = btn("", T("Repülési sebesség"), b => menu(b, SPEEDS.map(v => ({ label: spdText(v),
			on: Math.abs(viewer.getMoveSpeed() - v) < 1e-6, run: () => setSpeed(v) }))), "drop");
		val.style.minWidth = "78px";
		const plus = btn("<span style='font-size:16px'>+</span>", T("Gyorsabb (+)"), () => setSpeed(viewer.getMoveSpeed() * 1.5));
		const upd = () => { val.innerHTML = spdText(viewer.getMoveSpeed()); };
		viewer.addEventListener("move_speed_changed", upd);
		upd();
		window.addEventListener("keydown", e => {
			const t = e.target;
			if (t && (t.tagName === "INPUT" || t.tagName === "SELECT" || t.tagName === "TEXTAREA")) return;
			if (e.key === "+" || e.code === "NumpadAdd") { setSpeed(viewer.getMoveSpeed() * 1.5); show(T("Sebesség: ") + spdText(viewer.getMoveSpeed()), 1200); }
			else if (e.key === "-" || e.code === "NumpadSubtract") { setSpeed(viewer.getMoveSpeed() / 1.5); show(T("Sebesség: ") + spdText(viewer.getMoveSpeed()), 1200); }
		});
		return [minus, plus];
	}

	// ---------------------------------------------------------------- kép és navigáció beállításai (jobb panel)
	function extendPanel(md) {
		const body = document.querySelector("#pr_panel .body");
		const reset = document.getElementById("pr_reset");
		const m = pc.material;
		const attrs = new Set(((md && md.attributes) || []).map(a => a.name));
		const colorOpts = [["rgba", T("Valós szín"), attrs.has("rgb") || attrs.has("rgba")],
			["intensity", T("Intenzitás"), attrs.has("intensity")], ["elevation", T("Magasság|szín"), true],
			["color", T("Egyszínű"), true]].filter(o => o[2]);
		const wrap = document.createElement("div");
		wrap.innerHTML = `
			<div class="pr-div"></div><div class="pr-sec">Kép</div>
			<div class="pr-field"><div class="pr-lbl"><span>Pontminőség</span></div>
				<div class="pr-seg"><label><input type="radio" name="ui_q" value="std">Normál</label>
				<label><input type="radio" name="ui_q" value="hq">Magas</label></div></div>
			<div class="pr-grid">
				<span>Színezés</span><select id="ui_color">${colorOpts.map(o => `<option value="${o[0]}">${o[1]}</option>`).join("")}</select>
				<span>Háttér</span><select id="ui_bg"><option value="gradient">Színátmenet</option><option value="black">Fekete</option>
					<option value="white">Fehér</option><option value="skybox">Égbolt</option></select>
			</div>
			<label class="pr-check"><input type="checkbox" id="ui_edl">Mélységárnyékolás</label>
			<div class="pr-field"><div class="pr-lbl"><span>Árnyékolás erőssége</span><span class="pr-val" id="ui_edls_v"></span></div>
				<input type="range" id="ui_edls" min="0" max="2" step="0.05"></div>
			<div class="pr-field"><div class="pr-lbl"><span>Látószög</span><span class="pr-val" id="ui_fov_v"></span></div>
				<input type="range" id="ui_fov" min="20" max="100" step="1"></div>
			<div class="pr-div"></div><div class="pr-sec">Navigáció</div>
			<div class="pr-field"><div class="pr-lbl"><span>Mozgási sebesség</span><span class="pr-val" id="ui_spd_v"></span></div>
				<input type="range" id="ui_spd" min="0" max="1" step="0.01"></div>`;
		body.insertBefore(wrap, reset);
		const $ = id => document.getElementById(id);
		// magasság szerinti színezés: a felhő magassági tartománya
		const pa = ((md && md.attributes) || []).find(a => a.name === "position");   // valós (szoros) kiterjedés
		const bb = pc.getBoundingBoxWorld ? pc.getBoundingBoxWorld() : null;
		if (pa && pa.min && pa.max) m.elevationRange = [pa.min[2], pa.max[2]];
		else if (bb) m.elevationRange = [bb.min.z, bb.max.z];
		const ia = ((md && md.attributes) || []).find(a => a.name === "intensity");
		if (ia && ia.min && ia.max && m.intensityRange !== undefined) m.intensityRange = [ia.min[0], ia.max[0]];
		viewer.useHQ = true;   // alapból magas pontminőség (simított, átfedő pontok)
		const q = () => document.querySelector(`input[name=ui_q][value=${viewer.useHQ ? "hq" : "std"}]`).checked = true;
		document.querySelectorAll("input[name=ui_q]").forEach(r => r.onchange = e => { viewer.useHQ = e.target.value === "hq"; });
		q();
		$("ui_color").value = colorOpts.some(o => o[0] === m.activeAttributeName) ? m.activeAttributeName : colorOpts[0][0];
		$("ui_color").onchange = e => { m.activeAttributeName = e.target.value; };
		$("ui_bg").value = viewer.background || "gradient";
		$("ui_bg").onchange = e => viewer.setBackground(e.target.value);
		const edl = () => { $("ui_edl").checked = viewer.useEDL; $("ui_edls").value = viewer.edlStrength;
		                    $("ui_edls_v").textContent = Number(viewer.edlStrength).toFixed(2); };
		$("ui_edl").onchange = e => { viewer.setEDLEnabled(e.target.checked); edl(); };
		$("ui_edls").oninput = e => { viewer.setEDLStrength(parseFloat(e.target.value)); edl(); };
		const fov = () => { $("ui_fov").value = viewer.getFOV(); $("ui_fov_v").textContent = Math.round(viewer.getFOV()) + "°"; };
		$("ui_fov").oninput = e => { viewer.setFOV(parseFloat(e.target.value)); fov(); };
		const R = [1, 10000], toLin = v => Math.pow(v, 4) * R[1] + R[0], toExp = s => Math.pow(Math.max(0, s - R[0]) / R[1], 0.25);
		const spd = () => { $("ui_spd").value = toExp(viewer.getMoveSpeed()); $("ui_spd_v").textContent = fmt(viewer.getMoveSpeed(), 1) + " m/s"; };
		$("ui_spd").oninput = e => { setSpeed(toLin(parseFloat(e.target.value))); spd(); };
		viewer.addEventListener("move_speed_changed", spd);
		reset.addEventListener("click", () => {
			viewer.setEDLEnabled(true); viewer.setEDLStrength(0.4); viewer.setFOV(60); viewer.setBackground("gradient");
			viewer.useHQ = true; $("ui_bg").value = "gradient"; edl(); fov(); q();
		});
		edl(); fov(); spd();
	}

	// ---------------------------------------------------------------- felépítés
	function init(v, cloud, md) {
		viewer = v; pc = cloud;
		bar = Object.assign(document.createElement("div"), { id: "ui_bar" });
		toast = Object.assign(document.createElement("div"), { id: "ui_toast" });
		hintEl = Object.assign(document.createElement("div"), { id: "ui_hint" });
		const meas = Object.assign(document.createElement("div"), { id: "ui_meas", className: "pr-card" });
		meas.innerHTML = `<div class="pr-head" id="ui_meas_t"><span>Mérések</span><i class="chev"></i></div><div class="body"></div>`;
		document.body.append(bar, toast, hintEl, meas);
		measBody = meas.querySelector(".body");
		document.getElementById("ui_meas_t").onclick = () => meas.classList.toggle("closed");
		[bar, meas].forEach(el => ["keydown", "keyup", "keypress"].forEach(t => el.addEventListener(t, e => e.stopPropagation())));

		bar.appendChild(Object.assign(document.createElement("span"), { className: "grp", textContent: T("Mérés") }));
		btn("point", T("Pont koordinátája"), () => measure("point"));
		btn("distance", T("Távolság – két pont között"), () => measure("distance"));
		btn("polyline", T("Vonallánc – több szakasz hossza"), () => measure("polyline"));
		btn("height", T("Magasságkülönbség"), () => measure("height"));
		btn("angle", T("Szög – 3 kattintás, a középső a csúcs"), () => measure("angle"));
		btn("area", T("Terület"), () => measure("area"));
		btn("volume", T("Térfogat (doboz)"), volume);
		btn("profile", T("Magassági metszet"), profile);
		btn("trash", T("Összes mérés törlése"), () => {
			const s = viewer.scene;
			if (s.measurements.length + s.profiles.length + s.volumes.filter(x => !x.clip).length === 0) return;
			if (confirm(T("Törlöd az összes mérést?"))) removeAll();
		});
		sep();
		bar.appendChild(Object.assign(document.createElement("span"), { className: "grp", textContent: T("Vágás") }));
		btn("clipbox", T("Vágótest"), clipBox);
		btn("clippoly", T("Vágósokszög"), clipPoly);
		btn("cliptask", T("Vágás módja"), b => menu(b, CLIP.map(([k, l]) => ({ label: l, on: viewer.clipTask === Potree.ClipTask[k],
			run: () => viewer.setClipTask(Potree.ClipTask[k]) }))), "drop");
		btn("trash", T("Vágások törlése"), () => viewer.scene.removeAllClipVolumes());
		sep();
		bar.appendChild(Object.assign(document.createElement("span"), { className: "grp", textContent: T("Nézet") }));
		navBtns.orbit = btn("orbit", T("Körbeforgatás"), () => setNav("orbit"));
		navBtns.fly = btn("fly", T("Repülés"), () => setNav("fly"));
		navBtns.earth = btn("earth", T("Mozgatás"), () => setNav("earth"));
		speedWidget();
		btn("fit", T("Teljes kiterjedés"), () => viewer.fitToScreen());
		btn("views", T("Irányok"), b => menu(b, [
			{ label: T("Felülnézet"), run: () => viewer.setTopView() }, { label: T("Alulnézet"), run: () => viewer.setBottomView() },
			{ label: T("Elölnézet"), run: () => viewer.setFrontView() }, { label: T("Hátulnézet"), run: () => viewer.setBackView() },
			{ label: T("Bal oldal"), run: () => viewer.setLeftView() }, { label: T("Jobb oldal"), run: () => viewer.setRightView() },
		]), "drop");
		projBtn = btn("persp", "", () => {
			const o = viewer.scene.cameraMode === Potree.CameraMode.ORTHOGRAPHIC;
			viewer.setCameraMode(o ? Potree.CameraMode.PERSPECTIVE : Potree.CameraMode.ORTHOGRAPHIC);
			syncNav();
		});
		document.addEventListener("click", closeMenus);
		viewer.renderer.domElement.addEventListener("mouseup", onCanvasUp, true);
		window.addEventListener("keydown", onKey, true);
		viewer.addEventListener("update", relabel);
		syncNav();
		extendPanel(md);
		const place = () => document.documentElement.style.setProperty("--ui-bar-h", (bar.offsetTop + bar.offsetHeight + 10) + "px");
		window.addEventListener("resize", place); place();
		setInterval(() => { refreshList(); syncNav(); }, 400);
	}
	return { init };
})();
