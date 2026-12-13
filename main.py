import multiprocessing
import sys


def selftest(src: str, outdir: str) -> None:
    """Rejtett önteszt: PontfelhoRitkito.exe --selftest <bemenet> <kimeneti mappa>"""
    import os
    import traceback
    from pontfelho_ritkito import core
    log = open(os.path.join(outdir, "selftest.log"), "w", encoding="utf-8")
    try:
        pc = core.load_cloud(src)
        s = core.estimate_spacing(pc.xyz)
        r = core.voxel_downsample(pc, s * 3)
        log.write(f"loaded {len(pc)} spacing_mm {s * 1000:.3f} reduced {len(r)}\n")
        link, mp = core.default_clean_params(len(pc), s)
        c, st = core.clean_cloud(pc, floating=(link, mp), sparse=core.default_sparse_params(s))
        log.write(f"clean {len(c)} sparse {st['sparse']} floating {st['floating']} cell_cm {st['cell'] * 100:.1f}\n")
        for ext in (".e57", ".las", ".laz", ".pts", ".ply"):
            f = os.path.join(outdir, "selftest" + ext)
            core.export_cloud(r, f)
            log.write(f"{ext} {len(core.load_cloud(f))}\n")
        res = core.export_stl(pc, os.path.join(outdir, "selftest.stl"), max(0.02, s * 5), s)
        log.write(f"stl {res['triangles']} p95_mm {res['p95'] * 1000:.2f}\n")
        pot = core.export_potree(r, os.path.join(outdir, "selftest_potree"), "selftest")
        log.write(f"potree {(pot / 'pointcloud' / 'metadata.json').exists()}\nOK\n")
    except Exception:
        log.write(traceback.format_exc())
    log.close()


if __name__ == "__main__":
    multiprocessing.freeze_support()
    if len(sys.argv) == 4 and sys.argv[1] == "--selftest":
        selftest(sys.argv[2], sys.argv[3])
    elif len(sys.argv) >= 2 and sys.argv[1] == "--server":      # hálózati szerver (a felület indítja)
        from pontfelho_ritkito import server
        sys.exit(server.run_server(sys.argv[2] if len(sys.argv) > 2 else None))
    elif len(sys.argv) == 3 and sys.argv[1] == "--job":         # egy szerveres feldolgozás
        from pontfelho_ritkito import server
        sys.exit(server.run_job(sys.argv[2]))
    else:
        from pontfelho_ritkito.gui import main
        main()
