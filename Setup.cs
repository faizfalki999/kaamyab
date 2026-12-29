// The one file people download. It holds everything, copies it into the user's own programs folder and opens Kaamyab. It needs no administrator.
using System;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.IO.Compression;
using System.Reflection;
using System.Threading;
using System.Windows.Forms;
using Microsoft.Win32;

[assembly: AssemblyTitle("Kaamyab Setup")]
[assembly: AssemblyProduct("Kaamyab")]
[assembly: AssemblyCompany("Kaamyab")]
[assembly: AssemblyVersion("1.0.0.0")]
[assembly: AssemblyFileVersion("1.0.0.0")]

class Setup : Form {
    static string Local = Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), Target = Path.Combine(Local, @"Programs\Kaamyab App");
    const string Key = @"Software\Microsoft\Windows\CurrentVersion\Uninstall\KaamyabApp";
    static bool practice = false;
    readonly Label title = new Label(), text = new Label();
    readonly ProgressBar bar = new ProgressBar();
    readonly Button go = new Button();
    readonly CheckBox desk = new CheckBox();

    [STAThread]
    static int Main(string[] a) {
        for (int i = 0; i < a.Length; i++) if (a[i] == "/to" && i + 1 < a.Length) { Target = Path.GetFullPath(a[i + 1]); practice = true; }  // practice: files only, no shortcuts
        if (Array.IndexOf(a, "/remove") >= 0) return Remove();
        if (Array.IndexOf(a, "/quiet") >= 0) { try { Put(delegate { }); if (!practice) Links(false); return 0; } catch (Exception e) { Console.Error.WriteLine(e.Message); return 1; } }
        Application.EnableVisualStyles();
        Application.Run(new Setup());
        return 0;
    }

    Setup() {
        AutoScaleMode = AutoScaleMode.Dpi; AutoScaleDimensions = new SizeF(96, 96);
        Text = "Kaamyab"; ClientSize = new Size(500, 270); FormBorderStyle = FormBorderStyle.FixedDialog; MaximizeBox = false; StartPosition = FormStartPosition.CenterScreen; BackColor = Color.FromArgb(7, 11, 22); ForeColor = Color.FromArgb(255, 244, 228); Font = new Font("Segoe UI", 10f);
        try { Icon = Icon.ExtractAssociatedIcon(Application.ExecutablePath); } catch (Exception) { }
        title.Text = "Install Kaamyab"; title.Font = new Font("Segoe UI Semibold", 20f); title.SetBounds(30, 26, 440, 44);
        text.Text = "It finds people who need your work and helps you write to them.\nIt needs about 100 MB, and later 1 to 6 GB for its own AI."; text.SetBounds(32, 78, 440, 48); text.ForeColor = Color.FromArgb(197, 198, 207);
        desk.Text = "Put Kaamyab on my desktop"; desk.Checked = true; desk.SetBounds(34, 138, 420, 28);
        bar.SetBounds(34, 144, 432, 12); bar.Visible = false;
        go.Text = "Install"; go.SetBounds(34, 196, 150, 44); go.FlatStyle = FlatStyle.Flat; go.FlatAppearance.BorderSize = 0; go.BackColor = Color.FromArgb(255, 129, 71); go.ForeColor = Color.FromArgb(10, 16, 32); go.Font = new Font("Segoe UI Semibold", 11f); go.Click += Start;
        Controls.AddRange(new Control[] { title, text, desk, bar, go }); AcceptButton = go;
    }

    void Start(object o, EventArgs e) {
        if (go.Text == "Open Kaamyab") { Process.Start(Path.Combine(Target, "Kaamyab.exe")); Close(); return; }
        go.Enabled = false; desk.Visible = false; bar.Visible = true; title.Text = "Installing Kaamyab"; text.Text = "This takes less than a minute.";
        Thread t = new Thread(delegate() {
            string bad = null;
            try { Put(delegate(int p) { BeginInvoke((Action)delegate { bar.Value = p; }); }); if (!practice) Links(desk.Checked); } catch (Exception x) { bad = x.Message; }
            BeginInvoke((Action)delegate {
                go.Enabled = true; bar.Visible = false;
                if (bad == null) { title.Text = "Kaamyab is ready"; text.Text = "You find it in the Start menu too."; go.Text = "Open Kaamyab"; }
                else { title.Text = "That did not work"; text.Text = bad + "\nClose Kaamyab if it is open, then try again."; go.Text = "Try again"; }
            });
        });
        t.IsBackground = true; t.Start();
    }

    // New files go into a folder of their own first, so a stopped install never leaves half a program.
    static void Put(Action<int> tell) {
        string fresh = Target + ".new", old = Target + ".old";
        if (Directory.Exists(Target) && !File.Exists(Path.Combine(Target, "kaamyab.id"))) throw new IOException("Another program is in " + Target + ".");
        if (Directory.Exists(fresh)) Directory.Delete(fresh, true);
        if (Directory.Exists(old)) Directory.Delete(old, true);
        Directory.CreateDirectory(fresh);
        string root = Path.GetFullPath(fresh) + Path.DirectorySeparatorChar;
        using (Stream s = Assembly.GetExecutingAssembly().GetManifestResourceStream("app.zip")) using (ZipArchive z = new ZipArchive(s)) {
            int n = 0;
            foreach (ZipArchiveEntry f in z.Entries) {
                string to = Path.GetFullPath(Path.Combine(fresh, f.FullName));
                if (!to.StartsWith(root, StringComparison.OrdinalIgnoreCase)) throw new IOException("The install file is damaged.");
                if (f.Name == "") Directory.CreateDirectory(to); else { Directory.CreateDirectory(Path.GetDirectoryName(to)); f.ExtractToFile(to, true); }
                tell(100 * ++n / z.Entries.Count);
            }
        }
        if (Directory.Exists(Target)) Directory.Move(Target, old);
        try { Directory.Move(fresh, Target); } catch (Exception) { if (Directory.Exists(old)) Directory.Move(old, Target); throw; }
        if (Directory.Exists(old)) try { Directory.Delete(old, true); } catch (Exception) { }
        if (!practice) File.Copy(Application.ExecutablePath, Path.Combine(Target, "Remove Kaamyab.exe"), true);
    }

    static string LinkIn(Environment.SpecialFolder f) {  // another app may already use this name
        string dir = Environment.GetFolderPath(f), a = Path.Combine(dir, "Kaamyab.lnk"), b = Path.Combine(dir, "Kaamyab for everyone.lnk");
        return File.Exists(a) && !PointsHere(a) ? b : a;
    }
    static dynamic Shell() { return Activator.CreateInstance(Type.GetTypeFromProgID("WScript.Shell")); }
    static bool PointsHere(string link) { try { return ((string)Shell().CreateShortcut(link).TargetPath).StartsWith(Target + "\\", StringComparison.OrdinalIgnoreCase); } catch (Exception) { return false; } }

    static void Links(bool desktop) {
        foreach (Environment.SpecialFolder f in new[] { Environment.SpecialFolder.Programs, Environment.SpecialFolder.DesktopDirectory }) {
            if (f == Environment.SpecialFolder.DesktopDirectory && !desktop) continue;
            dynamic s = Shell().CreateShortcut(LinkIn(f)); s.TargetPath = Path.Combine(Target, "Kaamyab.exe"); s.WorkingDirectory = Target; s.Description = "Find people who need your work"; s.Save();
        }
        using (RegistryKey k = Registry.CurrentUser.CreateSubKey(Key)) {
            k.SetValue("DisplayName", "Kaamyab"); k.SetValue("DisplayVersion", "1.0"); k.SetValue("Publisher", "Kaamyab"); k.SetValue("DisplayIcon", Path.Combine(Target, "Kaamyab.exe")); k.SetValue("InstallLocation", Target);
            k.SetValue("UninstallString", "\"" + Path.Combine(Target, "Remove Kaamyab.exe") + "\" /remove"); k.SetValue("NoModify", 1); k.SetValue("NoRepair", 1);
        }
    }

    static int Remove() {
        string here = Path.GetFullPath(Application.ExecutablePath);
        if (here.StartsWith(Target + "\\", StringComparison.OrdinalIgnoreCase)) {  // a program cannot delete itself, so a copy does it
            string copy = Path.Combine(Path.GetTempPath(), "Remove Kaamyab.exe"); File.Copy(here, copy, true);
            Process.Start(copy, "/remove"); return 0;
        }
        if (MessageBox.Show("Remove Kaamyab from this computer?", "Kaamyab", MessageBoxButtons.YesNo) != DialogResult.Yes) return 0;
        bool data = MessageBox.Show("Also delete your saved details, replies and its AI? You cannot undo this.", "Kaamyab", MessageBoxButtons.YesNo, MessageBoxIcon.None, MessageBoxDefaultButton.Button2) == DialogResult.Yes;
        try {
            foreach (string n in new[] { "Kaamyab", "pythonw", "llama-server" }) foreach (Process p in Process.GetProcessesByName(n)) try { if (p.MainModule.FileName.StartsWith(Target + "\\", StringComparison.OrdinalIgnoreCase)) { p.Kill(); p.WaitForExit(5000); } } catch (Exception) { }
            foreach (Environment.SpecialFolder f in new[] { Environment.SpecialFolder.Programs, Environment.SpecialFolder.DesktopDirectory }) foreach (string l in new[] { "Kaamyab.lnk", "Kaamyab for everyone.lnk" }) { string x = Path.Combine(Environment.GetFolderPath(f), l); if (File.Exists(x) && PointsHere(x)) File.Delete(x); }
            if (File.Exists(Path.Combine(Target, "kaamyab.id"))) Directory.Delete(Target, true);
            string mine = Path.Combine(Local, "Kaamyab"); if (data && Directory.Exists(mine)) Directory.Delete(mine, true);
            Registry.CurrentUser.DeleteSubKey(Key, false);
            MessageBox.Show("Kaamyab is removed." + (data ? "" : " Your saved details are still here, in case you come back."), "Kaamyab");
            return 0;
        } catch (Exception e) { MessageBox.Show("Some files could not be removed. " + e.Message, "Kaamyab"); return 1; }
    }
}
