/* Point Cloud Hoster – a nézőoldal fordítása.
   A kulcs a magyar eredeti szöveg; angolul a szótárból jön a fordítás, ha nincs benne, marad a magyar.
   T("szöveg {0}", x) – helyőrzőkkel; "kulcs|környezet" – azonos magyar szó más jelentésben.
   A statikus HTML-feliratokat (szöveg, title, data-tip, placeholder) a DOM-bejáró cseréli. */
(function () {
	const LANG = window.PR_LANG === "en" ? "en" : "hu";
	window.PR_LANG = LANG;
	window.PR_LOCALE = LANG === "en" ? "en-US" : "hu-HU";
	window.PR_NUM = s => LANG === "hu" ? String(s).replace(".", ",") : String(s);   // tizedesjel

	const EN = {
		// ---- index.html: Megjelenítés panel
		"Megjelenítés": "Display",
		"Pontkeret": "Point budget",
		"Pontméret": "Point size",
		"Max. pontméret": "Max. point size",
		"Közeli vágás": "Near clipping",
		"Méretezés": "Sizing",
		"Adaptív": "Adaptive",
		"Fix": "Fixed",
		"Alaphelyzet": "Reset",
		"ki": "off",
		"teljes felhő": "full cloud",
		"betöltés…": "loading…",
		"pontkeret-korlát": "point budget limit",
		"részletességi szint": "level of detail",
		"pont": "points",
		// ---- index.html: Videó panel
		"Videó": "Video",
		"Felbontás": "Resolution",
		"Natív": "Native",
		"Képkocka": "Frame rate",
		"Bitráta": "Bitrate",
		"Felvétel": "Recording",
		"Forrás": "Source",
		"3D nézet": "3D view",
		"Képernyő / ablak": "Screen / window",
		"● Felvétel": "● Record",
		"+ Kulcspont": "+ Keyframe",
		"Visszavonás": "Undo",
		"Összes törlése": "Clear all",
		"Kulcspontok": "Keyframes",
		"Időtartam": "Duration",
		"mp": "s",
		"Lágy indulás és megállás": "Ease in and out",
		"Ugrás az elejére": "Go to start",
		"▶ Előnézet": "▶ Preview",
		"Videó készítése": "Render video",
		"Megszakítás": "Cancel",
		"Útvonal mentése": "Save path",
		"Útvonal betöltése": "Load path",
		// ---- ui.js: mérés
		"Pont": "Point",
		"Távolság": "Distance",
		"Vonallánc": "Polyline",
		"Magasság": "Height",
		"Szög": "Angle",
		"Terület": "Area",
		"Térfogat": "Volume",
		"Metszet": "Profile",
		"Kattints a <b>kezdőpontra</b>.": "Click the <b>start point</b>.",
		"Kattints a <b>végpontra</b>.": "Click the <b>end point</b>.",
		"Kattints az <b>egyik szár végére</b>.": "Click the <b>end of one arm</b>.",
		"Kattints a <b>csúcspontra</b> – itt mérjük a szöget.": "Click the <b>vertex</b> – the angle is measured here.",
		"Kattints a <b>másik szár végére</b>.": "Click the <b>end of the other arm</b>.",
		"mégse": "cancel",
		"Vonallánc · Kattints a <b>kezdőpontra</b>.": "Polyline · Click the <b>start point</b>.",
		"Vonallánc · {0}. pont kész – kattints a következőre.": "Polyline · point {0} placed – click the next one.",
		"vagy jobb klikk: kész": "or right-click: finish",
		"utolsó pont vissza": "undo last point",
		"Kattints a pontra.": "Click the point.",
		"Pontok felvétele: bal klikk · befejezés: jobb klikk": "Add points: left-click · finish: right-click",
		"Kattints a doboz helyére, majd méretezd a fogantyúkkal.": "Click where the box should go, then resize it with the handles.",
		"Metszetvonal: bal klikk · befejezés: jobb klikk": "Profile line: left-click · finish: right-click",
		"szélesség": "width",
		"kiegészítő szög": "supplementary angle",
		"szárak:": "arms:",
		"vízszintes": "horizontal",
		"vízszintes vetület": "horizontal projection",
		"nem sík: eltérés a síktól {0} m": "not planar: deviation from plane {0} m",
		"magasság": "height",
		"dőlés": "slope",
		"{0} szakasz:": "segments ({0}):",
		"Másolva: ": "Copied: ",
		"A másolás nem sikerült.": "Copying failed.",
		"Metszet megnyitása": "Open profile",
		"Érték másolása": "Copy value",
		"Törlés": "Delete",
		"Kiemelés": "Highlight",
		"Csak a belső rész": "Inside only",
		"Csak a külső rész": "Outside only",
		"Kikapcsolva": "Off",
		"Kattints a vágótest helyére, majd méretezd a fogantyúkkal.": "Click where the clip box should go, then resize it with the handles.",
		"Sokszög a képernyőn: bal klikk · befejezés: jobb klikk": "Polygon on screen: left-click · finish: right-click",
		"Repülés: W A S D / nyilak, egér húzásával fordulás": "Fly: W A S D / arrow keys, drag the mouse to turn",
		"Ortografikus vetítés": "Orthographic projection",
		"Perspektivikus vetítés": "Perspective projection",
		"Lassabb (−)": "Slower (−)",
		"Repülési sebesség": "Flight speed",
		"Gyorsabb (+)": "Faster (+)",
		"Sebesség: ": "Speed: ",
		// ---- ui.js: kép és navigáció panel
		"Valós szín": "True colour",
		"Intenzitás": "Intensity",
		"Magasság|szín": "Elevation",
		"Egyszínű": "Single colour",
		"Kép": "Image",
		"Pontminőség": "Point quality",
		"Normál": "Standard",
		"Magas": "High",
		"Színezés": "Colouring",
		"Háttér": "Background",
		"Színátmenet": "Gradient",
		"Fekete": "Black",
		"Fehér": "White",
		"Égbolt": "Skybox",
		"Mélységárnyékolás": "Eye-dome lighting",
		"Árnyékolás erőssége": "Shading strength",
		"Látószög": "Field of view",
		"Navigáció": "Navigation",
		"Mozgási sebesség": "Movement speed",
		"Mérések": "Measurements",
		// ---- ui.js: eszköztár
		"Mérés": "Measure",
		"Pont koordinátája": "Point coordinates",
		"Távolság – két pont között": "Distance – between two points",
		"Vonallánc – több szakasz hossza": "Polyline – length of several segments",
		"Magasságkülönbség": "Height difference",
		"Szög – 3 kattintás, a középső a csúcs": "Angle – 3 clicks, the middle one is the vertex",
		"Térfogat (doboz)": "Volume (box)",
		"Magassági metszet": "Elevation profile",
		"Összes mérés törlése": "Delete all measurements",
		"Törlöd az összes mérést?": "Delete all measurements?",
		"Vágás": "Clipping",
		"Vágótest": "Clip box",
		"Vágósokszög": "Clip polygon",
		"Vágás módja": "Clip mode",
		"Vágások törlése": "Delete clippings",
		"Nézet": "View",
		"Körbeforgatás": "Orbit",
		"Repülés": "Fly",
		"Mozgatás": "Pan",
		"Teljes kiterjedés": "Full extent",
		"Irányok": "Directions",
		"Felülnézet": "Top",
		"Alulnézet": "Bottom",
		"Elölnézet": "Front",
		"Hátulnézet": "Back",
		"Bal oldal": "Left",
		"Jobb oldal": "Right",
		// ---- video.js
		"{0} mp": "{0} s",
		"{0} perc {1} mp": "{0} min {1} s",
		"A böngésző nem tud {0}×{1} H.264 videót kódolni": "The browser cannot encode {0}×{1} H.264 video",
		". Válassz kisebb felbontást vagy bitrátát.": ". Choose a lower resolution or bitrate.",
		"nem adott kimenetet": "produced no output",
		"MP4 videó": "MP4 video",
		"A böngésző nem támogatja a videókódolást.": "The browser does not support video encoding.",
		"A videókódoló leállt: ": "The video encoder stopped: ",
		"Nem készült egy képkocka sem.": "No frames were produced.",
		"A böngésző nem támogatja a videófelvételt.": "The browser does not support video recording.",
		"Felvétel megszakítva.": "Recording cancelled.",
		"Hiba: ": "Error: ",
		"■ Leállítás": "■ Stop",
		"● Felvétel: {0} · {1} · {2} MB": "● Recording: {0} · {1} · {2} MB",
		"Videó lezárása…": "Finalising video…",
		"Nem készült felvétel": "No recording was made",
		"felvetel": "recording",
		"Kész: {0} ({1}, {2} MB) – a Letöltések mappába mentve.": "Done: {0} ({1}, {2} MB) – saved to the Downloads folder.",
		" Figyelem: hiba miatt leállt ({0}).": " Warning: stopped because of an error ({0}).",
		"{0}. kulcspont frissítve.": "Keyframe {0} updated.",
		"Ugrás": "Go to",
		"{0}. kulcspont": "Keyframe {0}",
		"Felülírás a jelenlegi nézettel": "Replace with the current view",
		"Előbbre": "Move up",
		"Hátrébb": "Move down",
		"Előnézet: {0} / {1}": "Preview: {0} / {1}",
		"Előnézet megszakítva.": "Preview cancelled.",
		"Előnézet vége.": "Preview finished.",
		"szoftveres": "software",
		"hardveres/automatikus": "hardware/automatic",
		"Renderelés: {0} / {1} képkocka ({2}×{3}, {4} kódoló) · hátravan kb. {5}":
			"Rendering: frame {0} / {1} ({2}×{3}, {4} encoder) · about {5} left",
		" – a hardveres kódoló leállt ({0}), szoftveresen újrakezdve": " – the hardware encoder stopped ({0}), restarted in software",
		"A hardveres kódoló leállt, újrakezdés szoftveres kódolással…": "The hardware encoder stopped, restarting with software encoding…",
		"Megszakítva – az eddigi rész mentve: {0}": "Cancelled – the part recorded so far was saved: {0}",
		"Kész: {0} ({1}×{2}, {3} fps, {4}, {5} kódolás)": "Done: {0} ({1}×{2}, {3} fps, {4}, {5} encoding)",
		"Mentés megszakítva.": "Saving cancelled.",
		" – az addig elkészült rész mentve: {0}": " – the part completed so far was saved: {0}",
		"hibás fájl": "invalid file",
		"Útvonal betöltve: {0} kulcspont.": "Path loaded: {0} keyframes.",
		"Az útvonal nem tölthető be: ": "The path could not be loaded: ",
		"Törlöd az összes kulcspontot?": "Delete all keyframes?",
		"Natív (ablak × {0})": "Native (window × {0})",
		"Hálózati elérésnél a flyover videó nem érhető el.": "Flyover video is not available over network access.",
	};
	const DICT = LANG === "en" ? EN : {};

	window.T = function (key, ...args) {
		let s = Object.prototype.hasOwnProperty.call(DICT, key) ? DICT[key] : key.split("|")[0];
		return args.length ? s.replace(/\{(\d+)\}/g, (m, i) => (i < args.length ? String(args[i]) : m)) : s;
	};
	window.PR_I18N = { EN, LANG };
	if (LANG === "hu") return;

	// ---- statikus feliratok cseréje (csak pontos egyezés: a számokat, neveket nem érinti)
	const ATTRS = ["title", "data-tip", "placeholder"];
	function trText(n) {
		const t = n.nodeValue.trim();
		if (t && Object.prototype.hasOwnProperty.call(EN, t)) n.nodeValue = n.nodeValue.replace(t, EN[t]);
	}
	function trEl(el) {
		for (const a of ATTRS) {
			const v = el.getAttribute && el.getAttribute(a);
			if (v && Object.prototype.hasOwnProperty.call(EN, v)) el.setAttribute(a, EN[v]);
		}
	}
	function walk(root) {
		if (root.nodeType === 3) { trText(root); return; }
		if (root.nodeType !== 1 || root.tagName === "SCRIPT" || root.tagName === "STYLE") return;
		trEl(root);
		const w = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT | NodeFilter.SHOW_TEXT);
		for (let n = w.nextNode(); n; n = w.nextNode()) {
			if (n.nodeType === 3) { if (n.parentNode && n.parentNode.tagName !== "SCRIPT" && n.parentNode.tagName !== "STYLE") trText(n); }
			else trEl(n);
		}
	}
	function start() {
		document.documentElement.lang = "en";
		walk(document.body);
		new MutationObserver(ms => {
			for (const m of ms) {
				if (m.type === "attributes") trEl(m.target);
				else if (m.type === "characterData") trText(m.target);
				else m.addedNodes.forEach(walk);
			}
		}).observe(document.body, { childList: true, subtree: true, characterData: true,
			attributes: true, attributeFilter: ATTRS });
	}
	if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", start);
	else start();
})();
