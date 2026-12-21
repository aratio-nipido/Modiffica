// Modiffica.exe de la versión de Microsoft Store: la Store pide un .exe como entrada, y este solo abre
// python\pythonw.exe con Modiffica.pyw y le pasa los archivos (p. ej. al elegir Modiffica en «Abrir con»).
using System;
using System.Diagnostics;
using System.IO;
using System.Reflection;
using System.Text;

[assembly: AssemblyTitle("Modiffica")]
[assembly: AssemblyProduct("Modiffica")]
[assembly: AssemblyCompany("TallerAdam")]

static class Modiffica
{
    static int Main(string[] args)
    {
        string app = AppDomain.CurrentDomain.BaseDirectory;
        var line = new StringBuilder("-s \"" + Path.Combine(app, "Modiffica.pyw") + "\"");
        foreach (string a in args)
            line.Append(" \"" + a.Replace("\"", "") + "\"");
        var p = new ProcessStartInfo(Path.Combine(app, "python", "pythonw.exe"), line.ToString());
        p.UseShellExecute = false;
        p.WorkingDirectory = Environment.CurrentDirectory;      // por si el archivo viene con ruta relativa
        using (Process.Start(p)) { }
        return 0;
    }
}
