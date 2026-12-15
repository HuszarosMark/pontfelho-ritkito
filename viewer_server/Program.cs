// PontfelhoNezo – helyi webszerver a Potree nézethez.
// A saját mappáját szolgálja ki a 127.0.0.1 címen (kívülről nem érhető el), támogatja a HTTP Range
// kéréseket (a Potree így tölti a pontokat), majd megnyitja a böngészőt. Az ablak bezárásával leáll.
using System.Diagnostics;
using System.Net;
using System.Net.Sockets;
using System.Text;

internal static class Program
{
    // a program nyelve (a Point Cloud Hoster adja át: PR_LANG=hu|en)
    private static bool En = Environment.GetEnvironmentVariable("PR_LANG") == "en";
    private static string L(string hu, string en) => En ? en : hu;

    private static readonly Dictionary<string, string> Mime = new(StringComparer.OrdinalIgnoreCase)
    {
        [".html"] = "text/html; charset=utf-8", [".js"] = "text/javascript; charset=utf-8",
        [".mjs"] = "text/javascript; charset=utf-8", [".css"] = "text/css; charset=utf-8",
        [".json"] = "application/json; charset=utf-8", [".png"] = "image/png", [".jpg"] = "image/jpeg",
        [".svg"] = "image/svg+xml", [".gif"] = "image/gif", [".wasm"] = "application/wasm",
        [".bin"] = "application/octet-stream", [".map"] = "application/json",
        [".woff"] = "font/woff", [".woff2"] = "font/woff2", [".ttf"] = "font/ttf",
    };

    private static int Main(string[] args)
    {
        Console.OutputEncoding = Encoding.UTF8;
        string root = Path.GetFullPath(args.Length > 0 && !args[0].StartsWith("--") ? args[0] : AppContext.BaseDirectory)
            .TrimEnd(Path.DirectorySeparatorChar) + Path.DirectorySeparatorChar;
        bool noBrowser = args.Contains("--no-browser");
        try   // a nézet nyelve: a program a mentéskor írja az ui/lang.js-be
        {
            string lang = Path.Combine(root, "ui", "lang.js");
            if (File.Exists(lang)) En = File.ReadAllText(lang).Contains("\"en\"");
        }
        catch { }
        if (!File.Exists(Path.Combine(root, "index.html")))
        {
            Console.Error.WriteLine(L("Nem található index.html ebben a mappában: ", "index.html not found in this folder: ") + root);
            return 1;
        }

        int port = FreePort();
        var listener = new HttpListener();
        string prefix = $"http://127.0.0.1:{port}/";
        listener.Prefixes.Add(prefix);
        listener.Start();
        Console.WriteLine(L("Pontfelhő nézet fut: ", "Point cloud view running: ") + prefix);
        Console.WriteLine(L("Csak ezen a gépen érhető el. Bezáráshoz zárd be ezt az ablakot.",
                            "Only accessible from this computer. Close this window to stop."));
        Console.WriteLine("PORT " + port);
        if (!noBrowser)
            OpenBrowser(prefix + "index.html", args.Contains("--default-browser"));

        while (listener.IsListening)
        {
            HttpListenerContext ctx;
            try { ctx = listener.GetContext(); } catch { break; }
            ThreadPool.QueueUserWorkItem(_ => Serve(ctx, root));
        }
        return 0;
    }

    // Chrome/Edge saját profillal, a dedikált (nagy teljesítményű) videokártyát kérve. A saját profil azért kell,
    // mert ha a böngésző már fut, az új ablak a futó példány beállításait örökölné és a kapcsolót figyelmen kívül hagyná.
    private static void OpenBrowser(string url, bool plain)
    {
        string? exe = plain ? null : FindBrowser();
        if (exe != null)
        {
            try
            {
                string name = Path.GetFileNameWithoutExtension(exe).ToLowerInvariant();
                string profile = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
                                              "PontfelhoRitkito", "bongeszo-" + name);
                Directory.CreateDirectory(profile);
                var psi = new ProcessStartInfo(exe) { UseShellExecute = false };
                foreach (string a in new[] { "--user-data-dir=" + profile, "--force_high_performance_gpu",
                                             "--no-first-run", "--no-default-browser-check", "--new-window", url })
                    psi.ArgumentList.Add(a);
                Process.Start(psi);
                Console.WriteLine(L("Böngésző: ", "Browser: ") + exe + L(" (dedikált videokártya kérve)", " (dedicated GPU requested)"));
                return;
            }
            catch (Exception e) { Console.WriteLine(L("A böngésző nem indítható közvetlenül: ", "Could not start the browser directly: ") + e.Message); }
        }
        Process.Start(new ProcessStartInfo(url) { UseShellExecute = true });
    }

    private static string? FindBrowser()
    {
        string pf = Environment.GetFolderPath(Environment.SpecialFolder.ProgramFiles);
        string pf86 = Environment.GetFolderPath(Environment.SpecialFolder.ProgramFilesX86);
        string local = Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);
        string[] chrome = { Path.Combine(pf, @"Google\Chrome\Application\chrome.exe"),
                            Path.Combine(pf86, @"Google\Chrome\Application\chrome.exe"),
                            Path.Combine(local, @"Google\Chrome\Application\chrome.exe") };
        string[] edge = { Path.Combine(pf86, @"Microsoft\Edge\Application\msedge.exe"),
                          Path.Combine(pf, @"Microsoft\Edge\Application\msedge.exe") };
        string progId = "";
        try
        {
            using var k = Microsoft.Win32.Registry.CurrentUser.OpenSubKey(
                @"Software\Microsoft\Windows\Shell\Associations\UrlAssociations\http\UserChoice");
            progId = (k?.GetValue("ProgId") as string) ?? "";
        }
        catch { /* nem kritikus */ }
        // az alapértelmezett böngésző, ha Chrome vagy Edge; különben Edge (Windowson mindig van), végül Chrome
        var order = progId.StartsWith("Chrome", StringComparison.OrdinalIgnoreCase)
            ? chrome.Concat(edge) : edge.Concat(chrome);
        return order.FirstOrDefault(File.Exists);
    }

    private static int FreePort()
    {
        var l = new TcpListener(IPAddress.Loopback, 0);
        l.Start();
        int p = ((IPEndPoint)l.LocalEndpoint).Port;
        l.Stop();
        return p;
    }

    private static void Serve(HttpListenerContext ctx, string root)
    {
        var res = ctx.Response;
        try
        {
            string rel = Uri.UnescapeDataString(ctx.Request.Url!.AbsolutePath).TrimStart('/');
            if (rel.Length == 0) rel = "index.html";
            string full = Path.GetFullPath(Path.Combine(root, rel));
            if (!full.StartsWith(root, StringComparison.OrdinalIgnoreCase) || !File.Exists(full))
            {
                res.StatusCode = 404;
                return;
            }

            res.ContentType = Mime.TryGetValue(Path.GetExtension(full), out var m) ? m : "application/octet-stream";
            res.AddHeader("Accept-Ranges", "bytes");
            res.AddHeader("Cache-Control", "no-cache");
            using var fs = new FileStream(full, FileMode.Open, FileAccess.Read, FileShare.Read, 1 << 16);
            long len = fs.Length, start = 0, end = len - 1;

            string? range = ctx.Request.Headers["Range"];
            if (range != null && range.StartsWith("bytes="))
            {
                string[] parts = range[6..].Split('-', 2);
                if (parts[0].Length == 0) { start = Math.Max(0, len - long.Parse(parts[1])); }
                else
                {
                    start = long.Parse(parts[0]);
                    if (parts.Length > 1 && parts[1].Length > 0) end = Math.Min(long.Parse(parts[1]), len - 1);
                }
                if (start > end || start >= len)
                {
                    res.StatusCode = 416;
                    res.AddHeader("Content-Range", $"bytes */{len}");
                    return;
                }
                res.StatusCode = 206;
                res.AddHeader("Content-Range", $"bytes {start}-{end}/{len}");
            }

            long count = end - start + 1;
            res.ContentLength64 = count;
            if (ctx.Request.HttpMethod == "HEAD") return;
            fs.Position = start;
            byte[] buf = new byte[1 << 16];
            while (count > 0)
            {
                int n = fs.Read(buf, 0, (int)Math.Min(buf.Length, count));
                if (n <= 0) break;
                res.OutputStream.Write(buf, 0, n);
                count -= n;
            }
        }
        catch (Exception)
        {
            try { res.StatusCode = 500; } catch { }
        }
        finally
        {
            try { res.Close(); } catch { }
        }
    }
}
