// LgsxReader - kis segédprogram a Pontfelhő Ritkítóhoz.
// A PclIO (MIT) könyvtárral olvas LGSX / LGS (és más) pontfelhőket,
// és egy egyszerű bináris fájlba írja a pontokat, amit a Python felület beolvas.
//
// Használat:
//   LgsxReader info <bemenet>                      -> JSON a standard kimenetre
//   LgsxReader dump <bemenet> <kimenet.bin> [--step N] [--threads N]
//
// Bináris formátum (little endian):
//   "PCLB" (4 bájt), int32 verzió (=1), byte flags (bit0: szín, bit1: intenzitás),
//   int64 pontszám, majd pontonként 31 bájt:
//   float64 x, float64 y, float64 z, uint8 r, uint8 g, uint8 b, float32 intenzitás
using System.Globalization;
using System.Text;
using System.Text.Json;
using PclIO;

internal static class Program
{
    private static int Main(string[] args)
    {
        CultureInfo.DefaultThreadCurrentCulture = CultureInfo.InvariantCulture;
        Console.OutputEncoding = Encoding.UTF8;
        try
        {
            if (args.Length >= 2 && args[0] == "info") return Info(args[1]);
            if (args.Length >= 3 && args[0] == "dump") return Dump(args[1], args[2], args.Skip(3).ToArray());
            Console.Error.WriteLine("Használat: LgsxReader info <bemenet> | dump <bemenet> <kimenet.bin> [--step N] [--threads N]");
            return 1;
        }
        catch (FileNotFoundException ex) { Console.Error.WriteLine("HIBA: a fájl nem található: " + ex.Message); return 2; }
        catch (NotSupportedException ex) { Console.Error.WriteLine("HIBA: nem támogatott formátum vagy változat: " + ex.Message); return 3; }
        catch (InvalidDataException ex) { Console.Error.WriteLine("HIBA: sérült vagy nem olvasható fájl: " + ex.Message); return 3; }
        catch (Exception ex) { Console.Error.WriteLine("HIBA: " + ex.GetType().Name + ": " + ex.Message); return 4; }
    }

    private static int Info(string input)
    {
        using PclDocument doc = PclFile.Open(input);
        var b = doc.OverallBounds;
        var info = new
        {
            kind = doc.Kind.ToString(),
            fileSize = doc.FileSize,
            pointCount = doc.TotalPointCount,
            hasColors = doc.Scans.Any(s => s.HasColors),
            hasIntensities = doc.Scans.Any(s => s.HasIntensities),
            bounds = b.IsEmpty ? null : new[] { b.Min.X, b.Min.Y, b.Min.Z, b.Max.X, b.Max.Y, b.Max.Z },
            scans = doc.Scans.Select(s => new { name = s.Name, pointCount = s.PointCount }).ToArray(),
            warnings = doc.Warnings.ToArray(),
        };
        Console.WriteLine(JsonSerializer.Serialize(info));
        return 0;
    }

    private static int Dump(string input, string output, string[] opts)
    {
        int step = 1, threads = Math.Max(1, Environment.ProcessorCount - 1);
        for (int i = 0; i < opts.Length - 1; i++)
        {
            if (opts[i] == "--step") step = Math.Max(1, int.Parse(opts[i + 1]));
            if (opts[i] == "--threads") threads = Math.Max(1, int.Parse(opts[i + 1]));
        }

        using PclDocument doc = PclFile.Open(input);
        foreach (var w in doc.Warnings) Console.Error.WriteLine("FIGYELMEZTETÉS: " + w);

        bool hasColor = doc.Scans.Any(s => s.HasColors);
        bool hasInt = doc.Scans.Any(s => s.HasIntensities);
        long expected = Math.Max(1, doc.TotalPointCount / step);

        string tmp = output + ".part";
        long count = 0;
        using (var fs = new FileStream(tmp, FileMode.Create, FileAccess.ReadWrite, FileShare.None, 1 << 20))
        using (var bw = new BinaryWriter(fs))
        {
            bw.Write(Encoding.ASCII.GetBytes("PCLB"));
            bw.Write(1);
            bw.Write((byte)((hasColor ? 1 : 0) | (hasInt ? 2 : 0)));
            long countPos = fs.Position;
            bw.Write(0L);

            void WritePoint(PclPoint p)
            {
                double x = p.X, y = p.Y, z = p.Z;
                if (!double.IsFinite(x) || !double.IsFinite(y) || !double.IsFinite(z)) return;
                bw.Write(x); bw.Write(y); bw.Write(z);
                if (p.Color is PclColor c) { bw.Write(c.R); bw.Write(c.G); bw.Write(c.B); }
                else { bw.Write((byte)255); bw.Write((byte)255); bw.Write((byte)255); }
                bw.Write(p.Intensity ?? 0f);
                count++;
                if ((count & 0xFFFFF) == 0)
                    Console.Out.WriteLine($"PROGRESS {count} {expected}");
            }

            if (doc.Kind is PclFileKind.LeicaLgsx or PclFileKind.LeicaLgs)
            {
                // Leica: blokkcsoportonként, párhuzamosan dekódolunk, így a memória a csoport méretével arányos
                // (a teljes párhuzamos olvasás az egész felhőt a memóriában tartaná).
                const int chunk = 48;
                int emptyRun = 0;
                for (int start = 0; emptyRun < 3; start += chunk)
                {
                    var options = new PclReadOptions
                    {
                        ApplyTransform = true,
                        SubsampleStep = step,
                        MaxDegreeOfParallelism = threads,
                        Blocks = new BlockRange { StartBlock = start, BlockCount = chunk },
                    };
                    long seen = 0;
                    foreach (PclPoint p in doc.ReadAllPoints(options)) { seen++; WritePoint(p); }
                    emptyRun = seen == 0 ? emptyRun + 1 : 0;
                }
            }
            else
            {
                var options = new PclReadOptions { ApplyTransform = true, SubsampleStep = step };
                foreach (PclPoint p in doc.ReadAllPoints(options)) WritePoint(p);
            }

            bw.Flush();
            fs.Position = countPos;
            bw.Write(count);
        }
        if (File.Exists(output)) File.Delete(output);
        File.Move(tmp, output);
        Console.Out.WriteLine($"DONE {count}");
        return 0;
    }
}


