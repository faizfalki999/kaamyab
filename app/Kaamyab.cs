// Kaamyab's own window and browser. The first tab is Kaamyab itself (main.py and the files beside it). Every site opens in another tab.
// Build: csc /target:winexe /platform:x64 /win32icon:icon.ico /r:window\Microsoft.Web.WebView2.Core.dll /r:window\Microsoft.Web.WebView2.WinForms.dll /r:System.Web.Extensions.dll /out:Kaamyab.exe Kaamyab.cs
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.IO;
using System.Net;
using System.Reflection;
using System.Runtime.CompilerServices;
using System.Runtime.InteropServices;
using System.Text.RegularExpressions;
using System.Threading;
using System.Threading.Tasks;
using System.Web.Script.Serialization;
using System.Windows.Forms;
using Microsoft.Web.WebView2.Core;
using Microsoft.Web.WebView2.WinForms;

[assembly: AssemblyTitle("Kaamyab")]
[assembly: AssemblyProduct("Kaamyab")]
[assembly: AssemblyDescription("Kaamyab")]
[assembly: AssemblyCompany("Kaamyab")]
[assembly: AssemblyVersion("2.0.0.0")]
[assembly: AssemblyFileVersion("2.0.0.0")]

static class Program {
    public static string Home = AppDomain.CurrentDomain.BaseDirectory, Base = "http://127.0.0.1:8747/", Store = null;
    public static string Files = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "Kaamyab");
    public static bool Practice = false;
    [DllImport("user32.dll")] static extern bool SetProcessDPIAware();
    [DllImport("user32.dll")] static extern bool SetForegroundWindow(IntPtr h);
    [DllImport("user32.dll")] static extern bool ShowWindow(IntPtr h, int n);
    [DllImport("user32.dll")] static extern bool IsIconic(IntPtr h);

    // Kaamyab brings its own Python, so nobody has to install it.
    static string Python() {
        string exe = Path.Combine(Home, "python", "pythonw.exe");
        return File.Exists(exe) ? exe : null;
    }

    static bool Same(Process p) { try { return string.Equals(p.MainModule.FileName, Process.GetCurrentProcess().MainModule.FileName, StringComparison.OrdinalIgnoreCase); } catch (Exception) { return false; } }

    public static bool Engine(bool window) {
        string python = Python(), app = Path.Combine(Home, "main.py");
        if (python == null) { MessageBox.Show("Some of my files are missing. Install Kaamyab again. Your own data stays.", "Kaamyab"); return false; }
        try {
            Process.Start(new ProcessStartInfo(python, "\"" + app + "\"") { WorkingDirectory = Home, UseShellExecute = false });
            return true;
        } catch (Exception e) { MessageBox.Show("Kaamyab could not start. " + e.Message, "Kaamyab"); return false; }
    }

    static Assembly Find(object o, ResolveEventArgs e) {
        string f = Path.Combine(Home, "window", new AssemblyName(e.Name).Name + ".dll");
        return File.Exists(f) ? Assembly.LoadFrom(f) : null;
    }

    [STAThread]
    static void Main(string[] args) {
        for (int i = 0; i + 1 < args.Length; i += 2) {  // used only to test with a practice copy
            if (args[i] == "--base" && Regex.IsMatch(args[i + 1], @"^http://127\.0\.0\.1:\d+/$")) { Base = args[i + 1]; Practice = true; }
            if (args[i] == "--data") Store = args[i + 1];
        }
        if (!File.Exists(Path.Combine(Home, "main.py"))) { MessageBox.Show("Kaamyab.exe must stay in the same folder as its other files.", "Kaamyab"); return; }
        bool first;
        using (Mutex one = new Mutex(true, "Kaamyab public window " + (Practice ? Base.Replace("/", "") : ""), out first)) {
            if (!first) {  // already open: bring it to the front
                foreach (Process p in Process.GetProcessesByName("Kaamyab"))
                    if (p.Id != Process.GetCurrentProcess().Id && p.MainWindowHandle != IntPtr.Zero && Same(p)) {
                        if (IsIconic(p.MainWindowHandle)) ShowWindow(p.MainWindowHandle, 9);
                        SetForegroundWindow(p.MainWindowHandle);
                    }
                return;
            }
            AppDomain.CurrentDomain.AssemblyResolve += Find;
            try { SetProcessDPIAware(); } catch (Exception) { }
            Application.EnableVisualStyles();
            Application.SetCompatibleTextRenderingDefault(false);
            if (!Practice && !Engine(false)) return;
            bool ok = false;
            try { ok = Run(); } catch (FileNotFoundException) { } catch (BadImageFormatException) { } catch (DllNotFoundException) { }
            if (!ok && !Practice) Process.Start(Base);  // no browser parts on this computer: use the normal browser
        }
    }

    [MethodImpl(MethodImplOptions.NoInlining)]
    static bool Run() { Window w = new Window(); Application.Run(w); return !w.Failed; }
}

class Tab { public string Key = ""; public WebView2 View; public string Title = "New tab", Url = ""; public bool Home; public Rectangle Box, Shut; }

class Window : Form {
    [DllImport("dwmapi.dll")] static extern int DwmSetWindowAttribute(IntPtr h, int a, ref int v, int size);
    public bool Failed = false;
    static readonly bool Light = IsLight();
    static readonly Color Back = Light ? Color.FromArgb(243, 234, 220) : Color.FromArgb(7, 11, 22), Card = Light ? Color.FromArgb(255, 251, 243) : Color.FromArgb(24, 31, 50),
        Ink = Light ? Color.FromArgb(26, 32, 51) : Color.FromArgb(255, 244, 228), Dim = Light ? Color.FromArgb(100, 106, 123) : Color.FromArgb(150, 155, 171),
        Main = Light ? Color.FromArgb(10, 116, 80) : Color.FromArgb(255, 196, 107), OnMain = Light ? Color.White : Color.FromArgb(26, 32, 51);
    readonly float K;
    readonly List<Tab> tabs = new List<Tab>();
    readonly JavaScriptSerializer json = new JavaScriptSerializer { MaxJsonLength = 20000000 };
    CoreWebView2Environment env;
    Tab home, now;
    bool side = false;
    readonly Panel strip = new Smooth(), bar = new Smooth(), body = new Panel(), edge = new Panel();
    readonly TextBox address = new TextBox();
    readonly Label wait = new Label();
    readonly Pill back, next, again, talk, panel;
    readonly ToolTip tip = new ToolTip();
    Rectangle plus;
    string reader = "", filler = "";

    static bool IsLight() {
        try { object v = Microsoft.Win32.Registry.GetValue(@"HKEY_CURRENT_USER\Software\Microsoft\Windows\CurrentVersion\Themes\Personalize", "AppsUseLightTheme", 1); return v == null || (int)v == 1; }
        catch (Exception) { return true; }
    }
    int S(double n) { return (int)Math.Round(n * K); }

    public Window() {
        using (Graphics g = Graphics.FromHwnd(IntPtr.Zero)) K = g.DpiX / 96f;
        Text = "Kaamyab"; BackColor = Back; ForeColor = Ink; Font = new Font("Segoe UI", 9.5f);
        try { Icon = new Icon(Path.Combine(Program.Home, "icon.ico")); } catch (Exception) { }
        Rectangle a = Screen.PrimaryScreen.WorkingArea;
        Size = new Size(Math.Min(S(1380), a.Width), Math.Min(S(900), a.Height)); MinimumSize = new Size(S(560), S(420)); StartPosition = FormStartPosition.CenterScreen;
        strip.Dock = DockStyle.Top; strip.Height = S(42); strip.BackColor = Back;
        bar.Dock = DockStyle.Top; bar.Height = S(48); bar.BackColor = Card; bar.Visible = false;
        body.Dock = DockStyle.Fill; body.BackColor = Back; edge.BackColor = Light ? Color.FromArgb(214, 204, 188) : Color.FromArgb(46, 54, 76);
        back = Icon2("\uE72B", "Back"); next = Icon2("\uE72A", "Forward"); again = Icon2("\uE72C", "Load again");
        panel = new Pill { Text = "Show Kaamyab", Fill = Main, Ink = OnMain, Under = Card, Font = new Font("Segoe UI Semibold", 9.5f), AccessibleName = "Show Kaamyab beside this page" };
        talk = new Pill { Text = "\uE720", Fill = Light ? Color.FromArgb(196, 67, 13) : Color.FromArgb(255, 150, 80), Ink = Light ? Color.White : Color.FromArgb(26, 32, 51), Under = Back, Font = new Font("Segoe MDL2 Assets", 17f), Size = new Size(S(62), S(62)), Visible = false, AccessibleName = "Talk to Kaamyab" };
        tip.SetToolTip(talk, "Ask what to do here");
        using (GraphicsPath p = new GraphicsPath()) { p.AddEllipse(0, 0, talk.Width - 1, talk.Height - 1); talk.Region = new Region(p); }
        address.BorderStyle = BorderStyle.None; address.BackColor = Light ? Color.FromArgb(236, 227, 212) : Color.FromArgb(38, 46, 68); address.ForeColor = Ink; address.Font = new Font("Segoe UI", 10.5f); address.AccessibleName = "Web address";
        bar.Controls.AddRange(new Control[] { back, next, again, address, panel });
        wait.Text = "Opening Kaamyab"; wait.TextAlign = ContentAlignment.MiddleCenter; wait.Dock = DockStyle.Fill; wait.Font = new Font("Segoe UI Semibold", 15f); wait.ForeColor = Dim;
        body.Controls.Add(wait); body.Controls.Add(edge); body.Controls.Add(talk); edge.Visible = false;
        Controls.Add(body); Controls.Add(bar); Controls.Add(strip);
        strip.Paint += PaintTabs; strip.MouseDown += PressTabs; strip.Resize += delegate { strip.Invalidate(); };
        bar.Resize += delegate { Toolbar(); }; bar.Paint += delegate(object o, PaintEventArgs e) { Round(e.Graphics, new Rectangle(address.Left - S(14), S(7), address.Width + S(28), S(34)), S(17), address.BackColor); };
        body.Resize += delegate { Place(); };
        back.Click += delegate { if (Web() && now.View.CoreWebView2.CanGoBack) now.View.CoreWebView2.GoBack(); };
        next.Click += delegate { if (Web() && now.View.CoreWebView2.CanGoForward) now.View.CoreWebView2.GoForward(); };
        again.Click += delegate { if (Web()) now.View.CoreWebView2.Reload(); };
        panel.Click += delegate { side = !side; Place(); Tell(); };
        talk.Click += delegate { side = true; Place(); Tell(); Talk(); };
        address.KeyDown += delegate(object o, KeyEventArgs e) { if (e.KeyCode == Keys.Enter) { e.SuppressKeyPress = true; Go(address.Text); } };
        address.Enter += delegate { BeginInvoke((Action)address.SelectAll); };
        Load += Begin; FormClosed += Bye;
    }

    protected override void OnHandleCreated(EventArgs e) {
        base.OnHandleCreated(e);
        try { int dark = Light ? 0 : 1, c = Back.R | Back.G << 8 | Back.B << 16; DwmSetWindowAttribute(Handle, 20, ref dark, 4); DwmSetWindowAttribute(Handle, 35, ref c, 4); } catch (Exception) { }
    }

    Pill Icon2(string glyph, string name) {
        Pill p = new Pill { Text = glyph, Fill = Card, Ink = Ink, Under = Card, Font = new Font("Segoe MDL2 Assets", 11f), Size = new Size(S(34), S(34)), AccessibleName = name };
        tip.SetToolTip(p, name); return p;
    }

    async void Begin(object o, EventArgs e) {
        try {
            reader = File.ReadAllText(Path.Combine(Program.Home, "window", "reader.js"));
            filler = File.ReadAllText(Path.Combine(Program.Home, "window", "filler.js"));
            CoreWebView2Environment.SetLoaderDllFolderPath(Path.Combine(Program.Home, "window"));
            OnOld = delegate { BeginInvoke((Action)delegate { wait.Text = "Close the older Kaamyab window.\nThis one opens by itself about 30 seconds later."; }); };
            Task<bool> up = Task.Run((Func<bool>)Ready);
            env = await CoreWebView2Environment.CreateAsync(null, Program.Store ?? Path.Combine(Program.Files, "tabs"), new CoreWebView2EnvironmentOptions());
            if (!await up) { wait.Text = "Kaamyab did not start. Close this window and open it again."; return; }
            home = await Add(true);
            home.View.CoreWebView2.Navigate(Program.Base);
            Show(home); wait.Visible = false;
        } catch (Exception x) {
            if (x is FileNotFoundException || x is WebView2RuntimeNotFoundException || x is DllNotFoundException || x is BadImageFormatException) { Failed = true; Close(); }
            else wait.Text = "Kaamyab could not open its browser. " + x.Message;
        }
    }

    static bool Ready() {
        for (int i = 0; i < 80; i++) {
            string said = Ask("api/ping");
            if (said != null && said.Contains("\"code\"")) return true;
            if (said != null) {  // the version from before this window. A ping keeps it awake, so from here only look at it in a way that does not
                if (OnOld != null) OnOld();
                SayBye();
                for (string x = Ask("api/progress"); x != null; x = Ask("api/progress")) { if (x.Contains("\"code\"")) return true; Thread.Sleep(700); }
                if (!Program.Practice) Program.Engine(false);
                i = 0;
            }
            Thread.Sleep(300);
        }
        return false;
    }

    static string Ask(string what) {
        for (int n = 0; n < 3; n++) {
            try {
                HttpWebRequest r = (HttpWebRequest)WebRequest.Create(Program.Base + what); r.Timeout = 4000; r.Proxy = null; r.KeepAlive = false;
                using (WebResponse a = r.GetResponse()) using (StreamReader s = new StreamReader(a.GetResponseStream())) return s.ReadToEnd();
            } catch (WebException e) { if (e.Status == WebExceptionStatus.ConnectFailure) return null; }  // slow is not the same as closed
        }
        return null;
    }
    static Action OnOld;

    static void SayBye() {
        try {
            HttpWebRequest r = (HttpWebRequest)WebRequest.Create(Program.Base + "api/bye"); r.Method = "POST"; r.ContentType = "application/json"; r.Timeout = 1500; r.Proxy = null;
            using (Stream s = r.GetRequestStream()) s.Write(new byte[] { 123, 125 }, 0, 2);
            using (r.GetResponse()) { }
        } catch (WebException) { }
    }

    void Bye(object o, FormClosedEventArgs e) {
        if (!Failed) SayBye();
    }

    bool Web() { return now != null && !now.Home && now.View.CoreWebView2 != null; }
    static bool Mine(string url) { return url.StartsWith(Program.Base, StringComparison.Ordinal); }

    async Task<Tab> Add(bool isHome) {
        Tab t = new Tab { Home = isHome, View = new WebView2 { Visible = false, DefaultBackgroundColor = isHome ? Back : Color.White } };
        body.Controls.Add(t.View);
        await t.View.EnsureCoreWebView2Async(env);
        CoreWebView2 c = t.View.CoreWebView2;
        c.Settings.AreHostObjectsAllowed = false; c.Settings.IsWebMessageEnabled = isHome; c.Settings.IsStatusBarEnabled = !isHome;
        c.NewWindowRequested += async delegate(object o, CoreWebView2NewWindowRequestedEventArgs e) {
            e.Handled = true;
            if (!Regex.IsMatch(e.Uri, "^(https?:|about:blank)", RegexOptions.IgnoreCase) || (!isHome && Mine(e.Uri))) return;
            CoreWebView2Deferral d = e.GetDeferral();
            try { Tab n = await Add(false); e.NewWindow = n.View.CoreWebView2; Show(n); } finally { d.Complete(); }
        };
        c.NavigationStarting += delegate(object o, CoreWebView2NavigationStartingEventArgs e) {
            if (isHome && !Mine(e.Uri)) { e.Cancel = true; if (Regex.IsMatch(e.Uri, "^https?:")) Open(e.Uri, false); }
        };
        c.PermissionRequested += delegate(object o, CoreWebView2PermissionRequestedEventArgs e) {
            if (isHome && Mine(e.Uri) && (e.PermissionKind == CoreWebView2PermissionKind.Microphone || e.PermissionKind == CoreWebView2PermissionKind.ClipboardRead)) e.State = CoreWebView2PermissionState.Allow;
        };
        c.ProcessFailed += delegate(object o, CoreWebView2ProcessFailedEventArgs e) { if (e.ProcessFailedKind == CoreWebView2ProcessFailedKind.RenderProcessExited) try { c.Reload(); } catch (Exception) { } };
        t.View.KeyDown += Keys2;
        if (isHome) { t.Title = "Kaamyab"; c.WebMessageReceived += FromHome; }
        else {
            c.DocumentTitleChanged += delegate { t.Title = c.DocumentTitle; strip.Invalidate(); };
            c.SourceChanged += delegate { t.Url = c.Source; if (t == now) { if (!address.Focused) address.Text = t.Url; Toolbar(); Tell(); } };
            c.HistoryChanged += delegate { if (t == now) Toolbar(); };
            c.WindowCloseRequested += delegate { Shut(t); };
        }
        tabs.Add(t); strip.Invalidate();
        return t;
    }

    async void Open(string url, bool beside, string key = "") {
        if (env == null) return;
        if (beside) side = true;
        Tab t = key == "" ? null : tabs.Find(x => x.Key == key);
        if (t == null) t = await Add(false);
        t.Key = key;
        t.View.CoreWebView2.Navigate(url); Show(t);
    }

    void Go(string text) {
        text = text.Trim(); if (text == "" || !Web()) return;
        string url = Regex.IsMatch(text, "^https?://", RegexOptions.IgnoreCase) ? text : Regex.IsMatch(text, @"^[^\s/]+\.[a-z]{2,}(/\S*)?$", RegexOptions.IgnoreCase) ? "https://" + text : "https://www.google.com/search?q=" + Uri.EscapeDataString(text);
        if (Mine(url)) { Show(home); return; }
        now.View.Focus();
        try { now.View.CoreWebView2.Navigate(url); } catch (ArgumentException) { }
    }

    void Show(Tab t) { now = t; bar.Visible = !t.Home; address.Text = t.Url; Toolbar(); Place(); strip.Invalidate(); t.View.Focus(); Tell(); }

    void Shut(Tab t) {
        if (t.Home || !tabs.Contains(t)) return;
        int i = tabs.IndexOf(t); tabs.Remove(t);
        if (now == t) Show(tabs[Math.Min(i, tabs.Count - 1)]);
        body.Controls.Remove(t.View); t.View.Dispose(); strip.Invalidate();
    }

    // The page fills the window. Kaamyab can stand beside it.
    void Place() {
        if (now == null) return;
        int w = body.ClientSize.Width, h = body.ClientSize.Height, sw = Math.Min(S(430), w / 2);
        bool two = side && !now.Home;
        foreach (Tab t in tabs) if (t != now && !(two && t.Home)) t.View.Visible = false;
        now.View.Bounds = new Rectangle(0, 0, two ? w - sw - 1 : w, h); now.View.Visible = true;
        if (two) { home.View.Bounds = new Rectangle(w - sw, 0, sw, h); home.View.Visible = true; edge.Bounds = new Rectangle(w - sw - 1, 0, 1, h); }
        edge.Visible = two; panel.Text = side ? "Hide Kaamyab" : "Show Kaamyab"; panel.Invalidate();
        talk.Visible = false; talk.Location = new Point(w - talk.Width - S(30), h - talk.Height - S(24)); talk.BringToFront();
    }

    void Toolbar() {
        int y = S(7), x = S(10);
        foreach (Pill p in new Pill[] { back, next, again }) { p.Location = new Point(x, y); x += S(38); }
        if (Web()) { back.Ink = now.View.CoreWebView2.CanGoBack ? Ink : Dim; next.Ink = now.View.CoreWebView2.CanGoForward ? Ink : Dim; back.Invalidate(); next.Invalidate(); }
        panel.Size = new Size(S(132), S(34)); panel.Location = new Point(bar.Width - panel.Width - S(12), y);
        address.Location = new Point(x + S(22), S(24) - address.Height / 2); address.Width = Math.Max(S(60), panel.Left - x - S(52)); bar.Invalidate();
    }

    void PaintTabs(object o, PaintEventArgs e) {
        Graphics g = e.Graphics; int n = Math.Max(1, tabs.Count - 1), x = S(10), y = S(5), h = S(32), wide = Math.Max(S(60), Math.Min(S(210), (strip.Width - S(190)) / n));
        foreach (Tab t in tabs) {
            t.Box = new Rectangle(x, y, t.Home ? S(112) : wide, h); t.Shut = t.Home ? Rectangle.Empty : new Rectangle(t.Box.Right - S(28), y, S(28), h);
            if (t == now) Round(g, t.Box, S(16), Card);
            TextRenderer.DrawText(g, t.Title == "" ? "New tab" : t.Title, Font, new Rectangle(x + S(14), y, t.Box.Width - S(t.Home ? 20 : 42), h), t == now ? Ink : Dim, TextFormatFlags.VerticalCenter | TextFormatFlags.EndEllipsis | TextFormatFlags.NoPrefix | TextFormatFlags.SingleLine);
            if (!t.Home) TextRenderer.DrawText(g, "\u00D7", new Font("Segoe UI", 12f), t.Shut, Dim, TextFormatFlags.VerticalCenter | TextFormatFlags.HorizontalCenter);
            x = t.Box.Right + S(4);
        }
        plus = tabs.Count == 0 ? Rectangle.Empty : new Rectangle(x, y, S(34), h);
        if (tabs.Count > 0) TextRenderer.DrawText(g, "+", new Font("Segoe UI", 14f), plus, Ink, TextFormatFlags.VerticalCenter | TextFormatFlags.HorizontalCenter);
    }

    void PressTabs(object o, MouseEventArgs e) {
        if (plus.Contains(e.Location)) { Open("https://www.google.com/", false); return; }
        foreach (Tab t in tabs.ToArray()) if (t.Box.Contains(e.Location)) { if (e.Button == MouseButtons.Middle || t.Shut.Contains(e.Location)) Shut(t); else Show(t); return; }
    }

    void Keys2(object o, KeyEventArgs e) {
        if (!e.Control) return;
        if (e.KeyCode == Keys.T) { e.Handled = true; Open("https://www.google.com/", false); }
        else if (e.KeyCode == Keys.W && !now.Home) { e.Handled = true; Tab t = now; BeginInvoke((Action)delegate { Shut(t); }); }
        else if (e.KeyCode == Keys.L && !now.Home) { e.Handled = true; address.Focus(); }
        else if (e.KeyCode == Keys.Tab) { e.Handled = true; Show(tabs[(tabs.IndexOf(now) + (e.Shift ? tabs.Count - 1 : 1)) % tabs.Count]); }
    }

    // Tells Kaamyab which page is beside it.
    void Tell() {
        if (home == null || home.View.CoreWebView2 == null || now == null) return;
        Dictionary<string, object> m = new Dictionary<string, object>();
        m["what"] = "tab"; m["web"] = !now.Home; m["side"] = side; m["url"] = now.Home ? "" : now.Url; m["title"] = now.Home ? "" : now.Title; m["key"] = now.Key;
        home.View.CoreWebView2.PostWebMessageAsJson(json.Serialize(m));
    }

    async void Talk() {
        try { await home.View.CoreWebView2.CallDevToolsProtocolMethodAsync("Runtime.evaluate", "{\"expression\":\"window.shTalk&&shTalk()\",\"userGesture\":true}"); } catch (Exception) { }
    }

    // Only Kaamyab's own page can ask for these.
    async void FromHome(object o, CoreWebView2WebMessageReceivedEventArgs e) {
        if (!Mine(e.Source)) return;
        Dictionary<string, object> b;
        try { b = json.DeserializeObject(e.WebMessageAsJson) as Dictionary<string, object>; } catch (ArgumentException) { return; }
        if (b == null || !b.ContainsKey("do")) return;
        string act = Convert.ToString(b["do"]), url = b.ContainsKey("url") ? Convert.ToString(b["url"]) : "";
        if (act == "hello") Tell();
        else if (act == "open" && Regex.IsMatch(url, "^https?://")) { if (b.ContainsKey("same") && Web()) { side = true; now.View.CoreWebView2.Navigate(url); Place(); Tell(); } else Open(url, b.ContainsKey("side"), b.ContainsKey("key") ? Convert.ToString(b["key"]) : ""); }
        else if (act == "side") { side = Convert.ToBoolean(b["on"]); Place(); Tell(); }
        else if (act == "home") Show(home);
        else if (act == "fill") {  // write one approved message into the tab that was opened for it
            string key = Convert.ToString(b["key"]), got = "{\"state\":\"closed\"}";
            Tab t = tabs.Find(x => !x.Home && key != "" && x.Key == key);
            if (t != null) { got = "null"; try { got = await t.View.CoreWebView2.ExecuteScriptAsync("(" + filler + "\n)(" + json.Serialize(b["job"]) + ")"); } catch (Exception) { } }
            home.View.CoreWebView2.PostWebMessageAsJson("{\"what\":\"page\",\"id\":" + json.Serialize(b["id"]) + ",\"page\":" + (string.IsNullOrEmpty(got) ? "null" : got) + "}");
        }
        else if (act == "read") {
            string got = "null";
            try { if (Web()) got = await now.View.CoreWebView2.ExecuteScriptAsync(reader); } catch (Exception) { }
            home.View.CoreWebView2.PostWebMessageAsJson("{\"what\":\"page\",\"id\":" + json.Serialize(b.ContainsKey("id") ? b["id"] : 0) + ",\"page\":" + (string.IsNullOrEmpty(got) ? "null" : got) + "}");
        }
    }

    public static void Round(Graphics g, Rectangle r, int q, Color c) {
        g.SmoothingMode = SmoothingMode.AntiAlias; int d = Math.Min(q * 2, r.Height);
        using (GraphicsPath p = new GraphicsPath()) using (SolidBrush b = new SolidBrush(c)) {
            p.AddArc(r.X, r.Y, d, d, 180, 90); p.AddArc(r.Right - d, r.Y, d, d, 270, 90); p.AddArc(r.Right - d, r.Bottom - d, d, d, 0, 90); p.AddArc(r.X, r.Bottom - d, d, d, 90, 90); p.CloseFigure(); g.FillPath(b, p);
        }
    }
}

class Smooth : Panel { public Smooth() { DoubleBuffered = true; ResizeRedraw = true; } }

class Pill : Button {
    public Color Fill, Ink, Under; bool over;
    public Pill() { SetStyle(ControlStyles.UserPaint | ControlStyles.AllPaintingInWmPaint | ControlStyles.OptimizedDoubleBuffer, true); Cursor = Cursors.Hand; }
    protected override void OnMouseEnter(EventArgs e) { over = true; Invalidate(); base.OnMouseEnter(e); }
    protected override void OnMouseLeave(EventArgs e) { over = false; Invalidate(); base.OnMouseLeave(e); }
    protected override void OnPaint(PaintEventArgs e) {
        e.Graphics.Clear(Under);
        Rectangle r = new Rectangle(0, 0, Width - 1, Height - 1);
        Window.Round(e.Graphics, r, Height / 2, over ? ControlPaint.Light(Fill, 0.25f) : Fill);
        if (Focused && ShowFocusCues) using (Pen p = new Pen(Ink, 2)) e.Graphics.DrawEllipse(p, Rectangle.Inflate(r, -3, -3));
        TextRenderer.DrawText(e.Graphics, Text, Font, r, Ink, TextFormatFlags.HorizontalCenter | TextFormatFlags.VerticalCenter | TextFormatFlags.NoPrefix);
    }
}
