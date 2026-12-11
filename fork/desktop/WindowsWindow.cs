// Garage Development Build native window. GPL-3.0 + NOTICE; based on Save Garage by NotHGM.
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Linq;
using System.Net;
using System.Net.Http;
using System.Net.Sockets;
using System.Security.Cryptography;
using System.Threading.Tasks;
using System.Web.Script.Serialization;
using System.Windows.Forms;
using Microsoft.Web.WebView2.Core;
using Microsoft.Web.WebView2.WinForms;

internal sealed class NativeHost
{
    internal const string Title = "Garage Development Build";
    internal readonly List<EditorWindow> Windows = new List<EditorWindow>();
    internal readonly List<ExportFile> Exports = new List<ExportFile>();
    internal Process Engine;
    internal CoreWebView2Environment Environment;
    internal Uri Base, Entry;
    internal bool Ready, Closing, CheckingQuit;
    private bool browserOpened;
    internal bool Check;
    internal string Profile;
    private string token;
    private bool pageChecked;
    private EditorWindow main;
    private readonly TaskCompletionSource<bool> announced = new TaskCompletionSource<bool>();
    private readonly HttpClient http = new HttpClient(new HttpClientHandler { UseProxy = false, AllowAutoRedirect = false });
    private readonly JavaScriptSerializer json = new JavaScriptSerializer();
    internal int ExitCode;

    [STAThread]
    private static int Main(string[] args)
    {
        if (args.Contains("--runtime-status"))
        {
            try { string version = CoreWebView2Environment.GetAvailableBrowserVersionString(); Console.WriteLine(version); return String.IsNullOrEmpty(version) || version.Contains(" ") ? 2 : 0; }
            catch { return 2; }
        }
        Application.EnableVisualStyles(); Application.SetCompatibleTextRenderingDefault(false);
        string profile = System.Environment.GetEnvironmentVariable("GARAGEDEV_DATA_DIR");
        if (String.IsNullOrEmpty(profile)) profile = Path.Combine(System.Environment.GetFolderPath(System.Environment.SpecialFolder.LocalApplicationData), "GarageDevBuild");
        string identity;
        using (var hash = SHA256.Create()) identity = BitConverter.ToString(hash.ComputeHash(System.Text.Encoding.UTF8.GetBytes(Path.GetFullPath(profile).ToUpperInvariant()))).Replace("-", "");
        bool created;
        using (var mutex = new System.Threading.Mutex(true, "Local\\GarageDevBuild-" + identity, out created))
        {
            if (!created)
            {
                IntPtr window = FindWindow(null, Title);
                if (window != IntPtr.Zero) { ShowWindow(window, 9); SetForegroundWindow(window); }
                return 0;
            }
            try
            {
                var app = new NativeHost(); app.Check = args.Contains("--native-check");
                app.main = new EditorWindow(app, true); app.Windows.Add(app.main);
                app.main.Shown += async delegate { await app.StartAsync(); };
                Application.Run(app.main); app.Release(); return app.ExitCode;
            }
            finally { mutex.ReleaseMutex(); }
        }
    }
    [System.Runtime.InteropServices.DllImport("user32.dll", CharSet=System.Runtime.InteropServices.CharSet.Unicode)]
    private static extern IntPtr FindWindow(string className, string title);
    [System.Runtime.InteropServices.DllImport("user32.dll")] private static extern bool SetForegroundWindow(IntPtr window);
    [System.Runtime.InteropServices.DllImport("user32.dll")] private static extern bool ShowWindow(IntPtr window, int command);
    private static int Port()
    {
        int port = 7387, configured;
        if (Int32.TryParse(System.Environment.GetEnvironmentVariable("SAVEGARAGE_PORT"), out configured) && configured > 0 && configured <= 65535) port = configured;
        var socket = new TcpListener(IPAddress.Loopback, port);
        try { socket.Start(); return port; }
        catch (SocketException) { throw new IOException("The local editor port is in use. Close the earlier development build, then reopen this app."); }
        finally { socket.Stop(); }
    }

    internal bool Local(string address)
    {
        Uri u; return Uri.TryCreate(address, UriKind.Absolute, out u) && Base != null &&
            u.Scheme == "http" && u.Host == "127.0.0.1" && u.Port == Base.Port;
    }
    internal void External(string address)
    {
        Uri u; if (!Uri.TryCreate(address, UriKind.Absolute, out u) ||
            !(u.Scheme == "https" || u.Scheme == "http" || u.Scheme == "mailto")) return;
        Process.Start(new ProcessStartInfo(address) { UseShellExecute = true });
    }
    internal void OpenBrowser()
    {
        if (!Ready) return; browserOpened = true; External(Entry.AbsoluteUri);
    }
    internal async Task<HttpResponseMessage> Request(string path, bool post, bool authenticated)
    {
        var req = new HttpRequestMessage(post ? HttpMethod.Post : HttpMethod.Get, new Uri(Base, path));
        if (authenticated) req.Headers.Add("X-SaveGarage-Token", token);
        if (post) req.Content = new StringContent("{}", System.Text.Encoding.UTF8, "application/json");
        return await http.SendAsync(req);
    }
    private async Task<bool> RuntimeAsync()
    {
        try { string version = CoreWebView2Environment.GetAvailableBrowserVersionString(); if (!String.IsNullOrEmpty(version) && !version.Contains(" ")) return true; }
        catch (WebView2RuntimeNotFoundException) { }
        if (Check) throw new IOException("The WebView2 Runtime is missing from this test machine.");
        if (MessageBox.Show(main, "This window needs Microsoft Edge WebView2. Install the Windows component now?", Title,
            MessageBoxButtons.YesNo, MessageBoxIcon.Information) != DialogResult.Yes) return false;
        string setup = Path.Combine(AppDomain.CurrentDomain.BaseDirectory, "WebView2Setup.exe");
        if (!File.Exists(setup)) throw new IOException("Run the app installer, or install the Microsoft Edge WebView2 Runtime from microsoft.com.");
        using (var installer = Process.Start(new ProcessStartInfo(setup, "/silent /install") { UseShellExecute = false, CreateNoWindow = true }))
        {
            if (!await Task.Run(delegate { return installer.WaitForExit(240000); }))
                throw new IOException("WebView2 installation is still running. Reopen this app when it finishes.");
        }
        return !String.IsNullOrEmpty(CoreWebView2Environment.GetAvailableBrowserVersionString());
    }
    private async Task StartAsync()
    {
        try
        {
            if (!await RuntimeAsync()) { Closing = true; main.AllowClose = true; main.Close(); return; }
            Profile = System.Environment.GetEnvironmentVariable("GARAGEDEV_DATA_DIR");
            if (String.IsNullOrEmpty(Profile)) Profile = Path.Combine(System.Environment.GetFolderPath(System.Environment.SpecialFolder.LocalApplicationData), "GarageDevBuild");
            Profile = Path.GetFullPath(Profile); Directory.CreateDirectory(Profile);
            int port = Port(); Base = new Uri("http://127.0.0.1:" + port + "/");
            byte[] secret = new byte[32]; using (var random = RandomNumberGenerator.Create()) random.GetBytes(secret);
            token = BitConverter.ToString(secret).Replace("-", "").ToLowerInvariant(); Entry = new Uri(Base, "?sg_token=" + token);
            string executable = Path.Combine(AppDomain.CurrentDomain.BaseDirectory, "GarageEngine.exe"); string arguments = "";
            // CI can exercise the exact source engine before producing a frozen package. This opt-in never applies to a normal launch.
            if (Check && !String.IsNullOrEmpty(System.Environment.GetEnvironmentVariable("GARAGEDEV_NATIVE_TEST_ENGINE")))
            {
                executable = System.Environment.GetEnvironmentVariable("GARAGEDEV_NATIVE_TEST_ENGINE");
                string script = System.Environment.GetEnvironmentVariable("GARAGEDEV_NATIVE_TEST_SCRIPT");
                if (!String.IsNullOrEmpty(script)) arguments = "\"" + script.Replace("\"", "") + "\"";
            }
            var start = new ProcessStartInfo(executable, arguments) { UseShellExecute = false, CreateNoWindow = true,
                RedirectStandardInput = true, RedirectStandardOutput = true, RedirectStandardError = true,
                WorkingDirectory = AppDomain.CurrentDomain.BaseDirectory };
            foreach (var value in new Dictionary<string, string> {
                {"SAVEGARAGE_HOST", "127.0.0.1"}, {"SAVEGARAGE_ALLOW", "127.0.0.0/8"}, {"SAVEGARAGE_PORT", port.ToString()},
                {"SAVEGARAGE_TOKEN", token}, {"SAVEGARAGE_SHELL", "windows/1.0"}, {"SAVEGARAGE_DESKTOP", "1"},
                {"SAVEGARAGE_NO_BROWSER", "1"}, {"SAVEGARAGE_LIFELINE", "stdin"}, {"GARAGEDEV_DATA_DIR", Profile}, {"SAVEGARAGE_DATA", Profile}})
                start.EnvironmentVariables[value.Key] = value.Value;
            Engine = new Process { StartInfo = start, EnableRaisingEvents = true };
            Engine.OutputDataReceived += delegate(object sender, DataReceivedEventArgs e) {
                if (e.Data == "Save Garage running: " + Base.AbsoluteUri.TrimEnd('/')) announced.TrySetResult(true);
            };
            // Drain the pipes without writing session URLs, credentials or save details to launcher logs.
            Engine.ErrorDataReceived += delegate { };
            Engine.Exited += delegate { if (!Closing && !CheckingQuit && main.IsHandleCreated) main.BeginInvoke(new Action(delegate {
                if (!Closing && !CheckingQuit) Fail("The local editor stopped. Reopen the app to continue."); })); };
            if (!Engine.Start()) throw new IOException("The local editor could not start.");
            Engine.BeginOutputReadLine(); Engine.BeginErrorReadLine();
            if (await Task.WhenAny(announced.Task, Task.Delay(90000)) != announced.Task || Engine.HasExited)
                throw new IOException("The local editor could not start. Close other copies and try again.");
            http.Timeout = TimeSpan.FromSeconds(15);
            using (var response = await Request("api/state", false, true))
            {
                response.EnsureSuccessStatusCode();
                var state = json.Deserialize<Dictionary<string, object>>(await response.Content.ReadAsStringAsync());
                if (!state.ContainsKey("shell") || (string)state["shell"] != "windows/1.0") throw new IOException("The local editor identity did not match.");
                if (!state.ContainsKey("canQuit") || (bool)state["canQuit"]) throw new IOException("Native Quit must be owned by the application window.");
            }
            var options = new CoreWebView2EnvironmentOptions();
            int debug;
            if (Int32.TryParse(System.Environment.GetEnvironmentVariable("GARAGEDEV_WEBVIEW2_DEBUG_PORT"), out debug) && debug >= 1024 && debug <= 65535)
                options.AdditionalBrowserArguments = "--remote-debugging-address=127.0.0.1 --remote-debugging-port=" + debug;
            string webProfile = Path.Combine(Profile, "webview2");
            System.Environment.SetEnvironmentVariable("WEBVIEW2_USER_DATA_FOLDER", webProfile);
            Environment = await CoreWebView2Environment.CreateAsync(null, webProfile, options);
            Ready = true; await main.InitializeAsync(); main.View.CoreWebView2.Navigate(Entry.AbsoluteUri);
        }
        catch (Exception ex) { Fail(ex.Message); }
    }
    internal void Fail(string message)
    {
        if (Closing) return; ExitCode = 1;
        if (Check) Console.Error.WriteLine("Native window check failed: " + message);
        else MessageBox.Show(main, message, Title, MessageBoxButtons.OK, MessageBoxIcon.Error);
        Closing = true; foreach (var window in Windows.ToArray()) window.AllowClose = true;
        foreach (var window in Windows.ToArray()) window.Close();
    }
    internal async Task LoadedAsync(EditorWindow window)
    {
        if (!window.IsMain || !Ready || Closing || pageChecked) return;
        pageChecked = true;
        for (int i = 0; i < 80 && !Closing; i++)
        {
            var loaded = await window.View.CoreWebView2.ExecuteScriptAsync("Boolean(document.querySelector('main') && window.SGEditorPreview && window.SG_CAR_MODELS)");
            if (loaded == "true")
            {
                Console.WriteLine("Native editor loaded in WebView2");
                if (Check)
                {
                    using (var denied = await Request("api/state", false, false))
                        if (denied.StatusCode != HttpStatusCode.Forbidden) throw new IOException("Unauthenticated access was accepted.");
                    for (int n = 0; n < 40 && !await CleanAsync(window); n++) await Task.Delay(250);
                    if (await window.View.CoreWebView2.ExecuteScriptAsync("Boolean(document.querySelector('#quit')?.hidden)") != "true") throw new IOException("The unguarded page Quit button is visible.");
                    ExportFile.CheckPublication();
                    await window.View.CoreWebView2.ExecuteScriptAsync("window.__sgNativeGuard=e=>e.preventDefault();window.addEventListener('beforeunload',window.__sgNativeGuard);true");
                    if (await CleanAsync(window)) throw new IOException("The pending-edit guard did not run.");
                    await window.View.CoreWebView2.ExecuteScriptAsync("window.removeEventListener('beforeunload',window.__sgNativeGuard);delete window.__sgNativeGuard;true");
                    var blocked = new TaskCompletionSource<bool>();
                    EventHandler<CoreWebView2NavigationStartingEventArgs> probe = delegate(object sender, CoreWebView2NavigationStartingEventArgs e) {
                        if (e.Uri == "https://example.invalid/native-navigation-check") blocked.TrySetResult(e.Cancel);
                    };
                    window.View.CoreWebView2.NavigationStarting += probe;
                    window.View.CoreWebView2.Navigate("https://example.invalid/native-navigation-check");
                    if (await Task.WhenAny(blocked.Task, Task.Delay(5000)) != blocked.Task || !await blocked.Task)
                        throw new IOException("External navigation was not blocked.");
                    window.View.CoreWebView2.NavigationStarting -= probe;
                    Console.WriteLine("NATIVE_CHECK " + json.Serialize(new { editorRendered = true, tokenProtection = true, editGuard = true, externalNavigationBlocked = true, footerQuitSuppressed = true, exportConsentProtected = true, enginePID = Engine.Id, port = Base.Port }));
                    await QuitAsync();
                }
                return;
            }
            await Task.Delay(250);
        }
        if (!Closing) Fail("The editor page did not become ready.");
    }
    internal async Task<bool> CleanAsync(EditorWindow window)
    {
        if (!Ready || window.View.CoreWebView2 == null) return true;
        try
        {
            return await window.View.CoreWebView2.ExecuteScriptAsync("(()=>{let ok=window.dispatchEvent(new Event('beforeunload',{cancelable:true}));for(const f of document.querySelectorAll('iframe')){try{ok=f.contentWindow.dispatchEvent(new Event('beforeunload',{cancelable:true}))&&ok}catch(e){ok=false}}return ok})()") == "true";
        }
        catch { return false; }
    }
    internal async Task QuitAsync()
    {
        if (CheckingQuit || Closing) return; CheckingQuit = true;
        try
        {
            bool clean = Exports.Count == 0 && !browserOpened;
            foreach (var window in Windows.ToArray()) clean = await CleanAsync(window) && clean;
            if (Check && !clean) throw new IOException("The isolated window has unexpected pending edits.");
            if (!clean && MessageBox.Show(main, "An edit or export may still be in progress. Quit the editor?", Title,
                MessageBoxButtons.OKCancel, MessageBoxIcon.Warning, MessageBoxDefaultButton.Button2) != DialogResult.OK) return;
            if (Ready && Engine != null && !Engine.HasExited)
            {
                using (var response = await Request("api/quit", true, true))
                    if (response.StatusCode != HttpStatusCode.OK) { if (Check) throw new IOException("The isolated engine refused guarded Quit."); MessageBox.Show(main, "The editor is still running a task. Wait for it to finish, then quit again.", Title); return; }
            }
            Closing = true;
            foreach (var file in Exports.ToArray()) { try { file.Operation.Cancel(); } catch { } }
            foreach (var window in Windows.ToArray()) window.AllowClose = true;
        foreach (var window in Windows.ToArray()) window.Close();
        }
        catch (Exception ex) { if (Check) Fail("Native quit check failed: " + ex.Message); else if (!Closing) MessageBox.Show(main, "The editor is still running. Check its current task and try quitting again.", Title); }
        finally { CheckingQuit = false; }
    }
    internal void Release()
    {
        Closing = true;
        if (Engine != null) { try { Engine.StandardInput.Close(); } catch { } Engine.Dispose(); }
        foreach (var file in Exports.ToArray()) { try { File.Delete(file.Temporary); } catch { } }
        http.Dispose();
    }
}

internal sealed class EditorWindow : Form
{
    internal readonly WebView2 View = new WebView2();
    internal bool AllowClose;
    internal readonly bool IsMain;
    private readonly NativeHost owner;
    private bool checking;
    private readonly Label opening = new Label { Text = "Opening the editor…", Dock = DockStyle.Fill, TextAlign = ContentAlignment.MiddleCenter, ForeColor = Color.White };
    internal EditorWindow(NativeHost host, bool isMain)
    {
        owner = host; IsMain = isMain; Text = isMain ? NativeHost.Title : "Car Editor Studio — " + NativeHost.Title;
        Width = 1180; Height = 840; MinimumSize = new Size(540, 440); StartPosition = FormStartPosition.CenterScreen;
        BackColor = Color.FromArgb(24,22,42); View.DefaultBackgroundColor = BackColor; View.Dock = DockStyle.Fill; View.Visible = false;
        try { Icon = System.Drawing.Icon.ExtractAssociatedIcon(Application.ExecutablePath); } catch { }
        var menu = new MenuStrip(); var file = new ToolStripMenuItem("File"); var view = new ToolStripMenuItem("View");
        file.DropDownItems.Add("Quit", null, async delegate { await owner.QuitAsync(); });
        view.DropDownItems.Add("Open in Browser", null, delegate { owner.OpenBrowser(); });
        view.DropDownItems.Add("Reload", null, delegate { if (View.CoreWebView2 != null) View.Reload(); });
        menu.Items.Add(file); menu.Items.Add(view); MainMenuStrip = menu; Controls.Add(opening); Controls.Add(View); Controls.Add(menu);
        FormClosing += async delegate(object sender, FormClosingEventArgs e) {
            if (AllowClose) return; e.Cancel = true; if (checking) return; checking = true;
            try { if (IsMain) await owner.QuitAsync(); else if ((await owner.CleanAsync(this) && !owner.Exports.Any(x => x.Window == this)) ||
                MessageBox.Show(this, "An edit may still be in progress. Close this window?", NativeHost.Title,
                    MessageBoxButtons.OKCancel, MessageBoxIcon.Warning, MessageBoxDefaultButton.Button2) == DialogResult.OK)
                { foreach (var export in owner.Exports.Where(x => x.Window == this).ToArray()) { try { export.Operation.Cancel(); } catch { } } AllowClose = true; Close(); } }
            finally { checking = false; }
        };
        FormClosed += delegate { owner.Windows.Remove(this); View.Dispose(); };
    }
    internal async Task InitializeAsync()
    {
        await View.EnsureCoreWebView2Async(owner.Environment); var core = View.CoreWebView2; opening.Visible = false; View.Visible = true;
        core.Settings.AreHostObjectsAllowed = false; core.Settings.IsWebMessageEnabled = false; core.Settings.IsStatusBarEnabled = false;
        core.NavigationStarting += delegate(object s, CoreWebView2NavigationStartingEventArgs e) {
            if (owner.Local(e.Uri) || e.Uri == "about:blank") return;
            e.Cancel = true; if (e.IsUserInitiated) owner.External(e.Uri);
        };
        core.NewWindowRequested += async delegate(object s, CoreWebView2NewWindowRequestedEventArgs e) {
            e.Handled = true;
            if (!owner.Local(e.Uri) && !(e.Uri == "about:blank" && View.Source != null && owner.Local(View.Source.AbsoluteUri))) { if (e.IsUserInitiated) owner.External(e.Uri); return; }
            var done = e.GetDeferral();
            EditorWindow child = null;
            try { child = new EditorWindow(owner, false); owner.Windows.Add(child); child.Show(this); await child.InitializeAsync(); e.NewWindow = child.View.CoreWebView2; }
            catch (Exception ex) {
                if (child != null) { child.AllowClose = true; child.Close(); }
                if (!owner.Closing) MessageBox.Show(this, "The extra editor window could not open. Please try again.\n\n" + ex.Message, NativeHost.Title);
            }
            finally { done.Complete(); }
        };
        core.WindowCloseRequested += delegate { Close(); };
        core.NavigationCompleted += async delegate(object s, CoreWebView2NavigationCompletedEventArgs e) {
            if (!e.IsSuccess || !owner.Local(View.Source == null ? "" : View.Source.AbsoluteUri)) return;
            try { await owner.LoadedAsync(this); } catch (Exception ex) { owner.Fail(ex.Message); }
        };
        core.DownloadStarting += delegate(object s, CoreWebView2DownloadStartingEventArgs e) {
            var done = e.GetDeferral(); e.Handled = true;
            try
            {
                string address = e.DownloadOperation.Uri;
                if (!owner.Local(address) && !(address.StartsWith("blob:") && owner.Local(address.Substring(5)))) { e.Cancel = true; return; }
                using (var choose = new SaveFileDialog { FileName = Path.GetFileName(e.ResultFilePath), OverwritePrompt = false, CheckPathExists = true })
                {
                    if (choose.ShowDialog(this) != DialogResult.OK) { e.Cancel = true; return; }
                    var export = new ExportFile { Window = this, Operation = e.DownloadOperation, Final = choose.FileName,
                        Temporary = Path.Combine(Path.GetDirectoryName(choose.FileName), ".garage-export-" + Guid.NewGuid().ToString("N") + ".download") };
                    if (export.RecordConsent() && MessageBox.Show(this, "Replace the existing file?", NativeHost.Title,
                        MessageBoxButtons.YesNo, MessageBoxIcon.Warning, MessageBoxDefaultButton.Button2) != DialogResult.Yes)
                    { e.Cancel = true; return; }
                    e.ResultFilePath = export.Temporary; owner.Exports.Add(export);
                    export.Operation.StateChanged += delegate {
                        CoreWebView2DownloadState state;
                        try { state = export.Operation.State; } catch { owner.Exports.Remove(export); try { File.Delete(export.Temporary); } catch { } return; }
                        if (state == CoreWebView2DownloadState.InProgress) return;
                        owner.Exports.Remove(export);
                        try
                        {
                            if (state == CoreWebView2DownloadState.Completed)
                            {
                                export.Publish();
                            }
                            else if (!owner.Closing && !IsDisposed) MessageBox.Show(this, "The export did not finish. Please try again.", NativeHost.Title);
                        }
                        catch (Exception ex) { if (!owner.Closing && !IsDisposed) MessageBox.Show(this, "Could not save this export here. Choose another filename or folder and export again.\n\n" + ex.Message, NativeHost.Title); }
                        finally { try { File.Delete(export.Temporary); } catch { } }
                    };
                }
            }
            finally { done.Complete(); }
        };
    }
}
internal sealed class ExportFile
{
    internal EditorWindow Window;
    internal CoreWebView2DownloadOperation Operation;
    internal string Temporary, Final;
    private bool existed;
    private long size;
    private DateTime written;
    internal bool RecordConsent()
    {
        var target = new FileInfo(Final); existed = target.Exists;
        if (existed) { size = target.Length; written = target.LastWriteTimeUtc; }
        return existed;
    }
    internal void Publish()
    {
        var target = new FileInfo(Final);
        if (existed && target.Exists)
        {
            if (target.Length != size || target.LastWriteTimeUtc != written) throw new IOException("The destination changed after you chose it. Select another name.");
            File.Replace(Temporary, Final, null);
        }
        else File.Move(Temporary, Final); // Never overwrite a file that arrived after a new filename was approved.
    }
    internal static void CheckPublication()
    {
        string root = Path.Combine(Path.GetTempPath(), "Garage-export-check-" + Guid.NewGuid().ToString("N")); Directory.CreateDirectory(root);
        try
        {
            var fresh = new ExportFile { Final = Path.Combine(root,"fresh"), Temporary = Path.Combine(root,"fresh-incoming") };
            fresh.RecordConsent(); File.WriteAllText(fresh.Temporary,"new"); fresh.Publish();
            if (File.ReadAllText(fresh.Final) != "new" || File.Exists(fresh.Temporary)) throw new IOException("New export publication failed.");
            var replace = new ExportFile { Final = Path.Combine(root,"replace"), Temporary = Path.Combine(root,"replace-incoming") };
            File.WriteAllText(replace.Final,"original"); replace.RecordConsent(); File.WriteAllText(replace.Temporary,"replacement"); replace.Publish();
            if (File.ReadAllText(replace.Final) != "replacement") throw new IOException("Consented replacement failed.");
            var collision = new ExportFile { Final = Path.Combine(root,"collision"), Temporary = Path.Combine(root,"collision-incoming") };
            collision.RecordConsent(); File.WriteAllText(collision.Final,"another file"); File.WriteAllText(collision.Temporary,"export");
            bool refused = false; try { collision.Publish(); } catch (IOException) { refused = true; }
            if (!refused || File.ReadAllText(collision.Final) != "another file" || !File.Exists(collision.Temporary)) throw new IOException("Late export collision was not protected.");
        }
        finally { Directory.Delete(root,true); }
    }
}
