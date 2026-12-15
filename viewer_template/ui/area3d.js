/* Point Cloud Hoster – térbeli területmérés.
   A megjelenítő motor eredeti területszámítása csak a vízszintes (X–Y) vetületet adja, ezért függőleges falon
   közel nullát, ferde vagy görbült felületen kevesebbet mér. Itt a kirakott pontok közé kifeszített hálót
   számolunk, és annak a valódi, térbeli felületét adjuk meg:
     1. a pontokra illesztett síkra vetítjük a sokszöget, és háromszögekre bontjuk (fülvágás);
     2. a háromszögeket finom hálóra osztjuk; a kirakott pontok és a köztük húzott egyenes élek rögzítettek;
     3. a belső csomópontok síktól mért magasságát rugóháló-egyensúlyba hozzuk (Laplace-egyenlet), mintha egy
        rugalmas hálót feszítenénk ki a keretre;
     4. a terület a háló háromszögeinek térbeli összege.
   Sík felületen (bármilyen dőlésben) ez pontosan a sokszög területe; görbült keretnél a kifeszített háló felülete. */
"use strict";
(() => {
	if (!window.Potree || !Potree.Measure) return;
	const M = Potree.Measure.prototype;
	const origArea = M.getArea;               // a motor eredeti (vízszintes vetületi) számítása
	const MAX_TRIS = 6000;

	M.getAreaHorizontal = function () { return origArea.call(this); };

	// ---------------------------------------------------------------- geometria
	function polygonBasis(P) {
		const n = P.length, c = [0, 0, 0], N = [0, 0, 0];
		for (const p of P) { c[0] += p.x / n; c[1] += p.y / n; c[2] += p.z / n; }
		for (let i = 0; i < n; i++) {        // Newell-normális: nem sík sokszögre is stabil
			const a = P[i], b = P[(i + 1) % n];
			N[0] += (a.y - b.y) * (a.z + b.z);
			N[1] += (a.z - b.z) * (a.x + b.x);
			N[2] += (a.x - b.x) * (a.y + b.y);
		}
		const len = Math.hypot(...N);
		if (len < 1e-12) return null;
		const w = N.map(v => v / len);
		const t = Math.abs(w[2]) < 0.9 ? [0, 0, 1] : [1, 0, 0];
		let u = [t[1] * w[2] - t[2] * w[1], t[2] * w[0] - t[0] * w[2], t[0] * w[1] - t[1] * w[0]];
		const ul = Math.hypot(...u); u = u.map(v => v / ul);
		const v = [w[1] * u[2] - w[2] * u[1], w[2] * u[0] - w[0] * u[2], w[0] * u[1] - w[1] * u[0]];
		return { c, u, v, w };
	}
	const dot3 = (p, c, a) => (p.x - c[0]) * a[0] + (p.y - c[1]) * a[1] + (p.z - c[2]) * a[2];
	const cross2 = (o, a, b) => (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]);

	function segCross(a, b, c, d) {          // két szakasz valódi metszése (közös végpont nélkül)
		const d1 = cross2(a, b, c), d2 = cross2(a, b, d), d3 = cross2(c, d, a), d4 = cross2(c, d, b);
		return ((d1 > 0) !== (d2 > 0)) && ((d3 > 0) !== (d4 > 0)) && d1 * d2 < 0 && d3 * d4 < 0;
	}
	function isSimple(Q) {
		const n = Q.length;
		for (let i = 0; i < n; i++) for (let j = i + 2; j < n; j++) {
			if (i === 0 && j === n - 1) continue;
			if (segCross(Q[i], Q[(i + 1) % n], Q[j], Q[(j + 1) % n])) return false;
		}
		return true;
	}

	function earClip(Q) {                    // Q: 2D pontok; háromszögek indexhármasai, vagy null
		const n = Q.length;
		let area = 0;
		for (let i = 0; i < n; i++) area += cross2([0, 0], Q[i], Q[(i + 1) % n]);
		const idx = [...Array(n).keys()];
		if (area < 0) idx.reverse();
		const tris = [];
		let guard = 0;
		while (idx.length > 3 && guard++ < 10 * n * n) {
			let cut = false;
			for (let k = 0; k < idx.length; k++) {
				const ia = idx[(k + idx.length - 1) % idx.length], ib = idx[k], ic = idx[(k + 1) % idx.length];
				const a = Q[ia], b = Q[ib], c = Q[ic];
				if (cross2(a, b, c) <= 1e-14) continue;              // homorú csúcs
				let inside = false;
				for (const j of idx) {
					if (j === ia || j === ib || j === ic) continue;
					const p = Q[j];
					if (cross2(a, b, p) >= 0 && cross2(b, c, p) >= 0 && cross2(c, a, p) >= 0) { inside = true; break; }
				}
				if (inside) continue;
				tris.push([ia, ib, ic]);
				idx.splice(k, 1);
				cut = true;
				break;
			}
			if (!cut) return null;
		}
		if (idx.length === 3) tris.push([idx[0], idx[1], idx[2]]);
		return tris;
	}

	/* A kifeszített háló: { pos: Float64Array (x,y,z), tris: Uint32Array, area } vagy null. */
	function stretchedNet(points) {
		const P = [];
		for (const p of points) if (!P.length || p.distanceToSquared(P[P.length - 1]) > 1e-16) P.push(p);
		if (P.length > 1 && P[0].distanceToSquared(P[P.length - 1]) <= 1e-16) P.pop();
		const n = P.length;
		if (n < 3) return null;
		const B = polygonBasis(P);
		if (!B) return null;
		const Q = P.map(p => [dot3(p, B.c, B.u), dot3(p, B.c, B.v)]);
		const H = P.map(p => dot3(p, B.c, B.w));            // a pontok távolsága az illesztett síktól

		// alap-háromszögelés: fülvágás; ha a vetület önmetsző, legyező a súlypontból (az is szabad csomópont)
		let base = isSimple(Q) ? earClip(Q) : null;
		const corner2 = Q.slice(), cornerH = H.slice(), cornerFixed = Array(n).fill(true);
		if (!base) {
			corner2.push([0, 0]); cornerH.push(H.reduce((s, h) => s + h, 0) / n); cornerFixed.push(false);
			base = P.map((_, i) => [i, (i + 1) % n, n]);
		}
		const isRim = (a, b) => a < n && b < n && ((a + 1) % n === b || (b + 1) % n === a);

		// finomítás: minden háromszög k×k kis háromszögre; az éleken lévő csomópontok közösek
		const k = Math.max(2, Math.min(32, Math.floor(Math.sqrt(MAX_TRIS / base.length))));
		const X = [], Y = [], Z = [], fixed = [], key = new Map(), tris = [];
		const vert = (ids, ws) => {      // ids: sarokindexek, ws: egész súlyok (összegük k)
			const nz = [];
			for (let i = 0; i < 3; i++) if (ws[i]) nz.push([ids[i], ws[i]]);
			nz.sort((a, b) => a[0] - b[0]);
			const kk = nz.length === 3 ? null : nz.map(e => e.join(":")).join("|");
			if (kk !== null && key.has(kk)) return key.get(kk);
			let x = 0, y = 0, h = 0;
			for (const [id, wt] of nz) { x += corner2[id][0] * wt / k; y += corner2[id][1] * wt / k; h += cornerH[id] * wt / k; }
			const id = X.length;
			X.push(x); Y.push(y); Z.push(h);
			fixed.push(nz.length === 1 ? cornerFixed[nz[0][0]] : nz.length === 2 ? isRim(nz[0][0], nz[1][0]) : false);
			if (kk !== null) key.set(kk, id);
			return id;
		};
		for (const [a, b, c] of base) {
			const ids = [a, b, c], g = [];
			for (let i = 0; i <= k; i++) { g.push([]); for (let j = 0; j <= k - i; j++) g[i].push(vert(ids, [k - i - j, j, i])); }
			for (let i = 0; i < k; i++) for (let j = 0; j < k - i; j++) {
				tris.push(g[i][j], g[i][j + 1], g[i + 1][j]);
				if (j + 1 <= k - i - 1) tris.push(g[i][j + 1], g[i + 1][j + 1], g[i + 1][j]);
			}
		}

		// rugóháló-egyensúly: a szabad csomópontok magassága a szomszédaik átlaga (Gauss–Seidel, túlrelaxálva)
		const nb = X.map(() => new Set());
		for (let t = 0; t < tris.length; t += 3) {
			const a = tris[t], b = tris[t + 1], c = tris[t + 2];
			nb[a].add(b); nb[a].add(c); nb[b].add(a); nb[b].add(c); nb[c].add(a); nb[c].add(b);
		}
		const free = [], adj = [];
		X.forEach((_, i) => { if (!fixed[i]) { free.push(i); adj.push([...nb[i]]); } });
		let span = 0;
		for (const h of H) span = Math.max(span, Math.abs(h));
		if (free.length && span > 1e-9) {
			const tol = span * 1e-7;
			for (let it = 0; it < 4000; it++) {
				let maxd = 0;
				for (let f = 0; f < free.length; f++) {
					const i = free[f], A = adj[f];
					let s = 0;
					for (let q = 0; q < A.length; q++) s += Z[A[q]];
					const d = 1.85 * (s / A.length - Z[i]);
					Z[i] += d;
					if (Math.abs(d) > maxd) maxd = Math.abs(d);
				}
				if (maxd < tol) break;
			}
		}

		const pos = new Float64Array(X.length * 3);
		for (let i = 0; i < X.length; i++) for (let a = 0; a < 3; a++)
			pos[3 * i + a] = B.c[a] + B.u[a] * X[i] + B.v[a] * Y[i] + B.w[a] * Z[i];
		let area = 0;
		for (let t = 0; t < tris.length; t += 3) {
			const a = 3 * tris[t], b = 3 * tris[t + 1], c = 3 * tris[t + 2];
			const e1 = [pos[b] - pos[a], pos[b + 1] - pos[a + 1], pos[b + 2] - pos[a + 2]];
			const e2 = [pos[c] - pos[a], pos[c + 1] - pos[a + 1], pos[c + 2] - pos[a + 2]];
			area += 0.5 * Math.hypot(e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0]);
		}
		return { pos, tris: Uint32Array.from(tris), area, flatness: span };
	}

	// gyorsítótár mérésenként: csak akkor számolunk újra, ha a pontok változtak
	function net(m) {
		const P = m.points.map(p => p.position);
		const sig = P.map(p => `${p.x},${p.y},${p.z}`).join(";");
		if (m._prNet && m._prNet.sig === sig) return m._prNet.net;
		const r = stretchedNet(P);
		m._prNet = { sig, net: r, drawn: false };
		return r;
	}

	M.getArea = function () {
		if (this.points.length < 3) return 0;
		const r = net(this);
		return r ? r.area : 0;
	};
	M.getAreaFlatness = function () {       // a pontok legnagyobb eltérése az illesztett síktól (m)
		const r = this.points.length >= 3 ? net(this) : null;
		return r ? r.flatness : 0;
	};

	// ---------------------------------------------------------------- megjelenítés: áttetsző háló
	function ctors(m) {
		if (ctors.c) return ctors.c;
		const s = m.spheres[0], g = m.heightEdge.geometry;
		let BG = Object.getPrototypeOf(g).constructor;
		while (BG && BG.name !== "BufferGeometry") BG = Object.getPrototypeOf(BG.prototype).constructor;
		const Attr = Object.values(g.attributes).find(a => a.constructor.name === "Float32BufferAttribute");
		if (!s || !BG || !Attr) return null;
		return (ctors.c = { Mesh: s.constructor, BG, F32: Attr.constructor, mat: s.material });
	}

	function drawNet(m) {
		const show = m.showArea && m.points.length >= 3 && m.closed !== false;
		if (!show) { if (m._prMesh) m._prMesh.visible = false; return; }
		const r = net(m);
		if (!r) { if (m._prMesh) m._prMesh.visible = false; return; }
		const C = ctors(m);
		if (!C) return;
		if (!m._prMesh) {
			const mat = C.mat.clone();
			mat.color.setRGB(0, 0, 0);
			mat.emissive.setRGB(0.25, 0.85, 0.45);
			Object.assign(mat, { transparent: true, opacity: 0.28, side: 2, depthTest: true, depthWrite: false });
			m._prMesh = new C.Mesh(new C.BG(), mat);
			m._prMesh.renderOrder = -1;
			m._prMesh.raycast = () => {};   // a háló ne fogja el a pontok húzását
			m.add(m._prMesh);
		}
		m._prMesh.visible = true;
		if (m._prNet.drawn) return;
		const g = m._prMesh.geometry;
		const rel = new Float32Array(r.pos.length);   // a mérés saját koordináta-rendszerében (az origója 0)
		const o = m.position;
		for (let i = 0; i < r.pos.length; i += 3) { rel[i] = r.pos[i] - o.x; rel[i + 1] = r.pos[i + 1] - o.y; rel[i + 2] = r.pos[i + 2] - o.z; }
		g.setAttribute("position", new C.F32(rel, 3));
		g.setIndex(Array.from(r.tris));
		g.computeVertexNormals();
		g.computeBoundingSphere();
		m._prNet.drawn = true;
	}

	const origUpdate = M.update;
	M.update = function () {
		origUpdate.apply(this, arguments);
		try { drawNet(this); } catch (e) { console.warn("area3d:", e); }
	};

	window.PR_stretchedNet = stretchedNet;   // ellenőrzéshez
})();
