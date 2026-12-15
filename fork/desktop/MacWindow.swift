// Unofficial contribution build. GPL-3.0 with the additional terms in NOTICE.
import AppKit
import WebKit
import UniformTypeIdentifiers

final class GarageWindow: NSObject, NSApplicationDelegate, WKNavigationDelegate, WKUIDelegate, WKDownloadDelegate, WKScriptMessageHandlerWithReply {
    private let title = "Garage Development Build"
    private let engine = Process()
    private let lifeline = Pipe()
    private let startup = Pipe()
    private var window: NSWindow!
    private var page: WKWebView!
    private var ready = false
    private var quitting = false
    private var checkingQuit = false
    private var browserOpened = false
    private var downloads: [ObjectIdentifier: (temporary: URL, destination: MacExportDestination)] = [:]
    private let port = Int(ProcessInfo.processInfo.environment["SAVEGARAGE_PORT"] ?? "7387") ?? 7387
    private let token = UUID().uuidString + UUID().uuidString
    private var base: URL { URL(string: "http://127.0.0.1:\(port)")! }
    private var entry: URL { URL(string: "/?sg_token=\(token)", relativeTo: base)!.absoluteURL }

    func applicationDidFinishLaunching(_ notification: Notification) {
        let menu = NSMenu()
        func submenu(_ name: String) -> NSMenu {
            let item = NSMenuItem()
            menu.addItem(item)
            let sub = NSMenu(title: name)
            item.submenu = sub
            return sub
        }
        let appMenu = submenu(title)
        appMenu.addItem(withTitle: "Quit " + title, action: #selector(NSApplication.terminate(_:)), keyEquivalent: "q")
        let edit = submenu("Edit")
        for (name, action, key) in [("Undo", "undo:", "z"), ("Cut", "cut:", "x"), ("Copy", "copy:", "c"), ("Paste", "paste:", "v"), ("Select All", "selectAll:", "a")] {
            edit.addItem(withTitle: name, action: Selector(action), keyEquivalent: key)
        }
        let view = submenu("View")
        view.addItem(withTitle: "Show Editor", action: #selector(showEditor), keyEquivalent: "1").target = self
        let browser = view.addItem(withTitle: "Open in Browser", action: #selector(openBrowser), keyEquivalent: "o")
        browser.keyEquivalentModifierMask = [.shift, .command]
        browser.target = self
        NSApp.mainMenu = menu

        let configuration = WKWebViewConfiguration()
        configuration.userContentController.addScriptMessageHandler(self, contentWorld: .page, name: "modelFolder")
        page = WKWebView(frame: .zero, configuration: configuration)
        page.navigationDelegate = self
        page.uiDelegate = self
        window = NSWindow(contentRect: NSRect(x: 0, y: 0, width: 1160, height: 800),
                          styleMask: [.titled, .closable, .miniaturizable, .resizable], backing: .buffered, defer: false)
        window.title = title
        window.minSize = NSSize(width: 520, height: 420)
        window.isReleasedWhenClosed = false
        window.contentView = page
        window.center()
        window.setFrameAutosaveName("GarageEditorWindow")
        showEditor()
        page.loadHTMLString("<body style='background:#18162a;color:white;font:18px system-ui;padding:3em'>Opening the editor…</body>", baseURL: nil)

        guard let executable = Bundle.main.executableURL else { return fail("The application bundle is incomplete.") }
        engine.executableURL = executable.deletingLastPathComponent().appendingPathComponent("GarageDevBuild")
        var env = ProcessInfo.processInfo.environment
        let support = FileManager.default.urls(for: .applicationSupportDirectory, in: .userDomainMask).first!
        let data = URL(fileURLWithPath: env["GARAGEDEV_DATA_DIR"] ?? support.appendingPathComponent("GarageDevBuild").path).standardizedFileURL.path
        env["GARAGEDEV_DATA_DIR"] = data
        env["SAVEGARAGE_DATA"] = data
        env["SAVEGARAGE_HOST"] = "127.0.0.1"
        env["SAVEGARAGE_ALLOW"] = "127.0.0.0/8"
        env["SAVEGARAGE_PORT"] = String(port)
        env["SAVEGARAGE_TOKEN"] = token
        env["SAVEGARAGE_SHELL"] = "macos/1.0"
        env["SAVEGARAGE_NO_BROWSER"] = "1"
        env["SAVEGARAGE_LIFELINE"] = "stdin"
        engine.environment = env
        engine.standardInput = lifeline
        engine.standardOutput = startup
        engine.terminationHandler = { [weak self] _ in
            DispatchQueue.main.async {
                guard let self = self, !self.quitting else { return }
                if self.ready { if !self.checkingQuit { NSApp.terminate(nil) } }
                else { self.fail("The editor could not start. Quit any earlier development build that is running, then reopen this app.") }
            }
        }
        do { try engine.run() } catch { return fail(error.localizedDescription) }
        // Authenticate only after our own child confirms it successfully bound the port.
        DispatchQueue.global().async {
            let input = self.startup.fileHandleForReading
            var lines = Data(), announced = false
            while true {
                let chunk = input.availableData
                if chunk.isEmpty { break }
                if announced { continue }
                lines.append(chunk)
                let expected = "Save Garage running: " + self.base.absoluteString
                if String(decoding: lines, as: UTF8.self).components(separatedBy: "\n").contains(expected) {
                    announced = true
                    DispatchQueue.main.async { self.waitForEditor(until: Date().addingTimeInterval(60)) }
                } else if lines.count > 65536 { lines.removeFirst(32768) }
            }
        }
        DispatchQueue.main.asyncAfter(deadline: .now() + 65) {
            if !self.ready && !self.quitting { self.fail("The local editor could not start within one minute.") }
        }
    }

    private func waitForEditor(until deadline: Date) {
        var request = URLRequest(url: base.appendingPathComponent("api/state"))
        request.setValue(token, forHTTPHeaderField: "X-SaveGarage-Token")
        request.timeoutInterval = 2
        URLSession.shared.dataTask(with: request) { data, response, _ in
            DispatchQueue.main.async {
                guard self.engine.isRunning, !self.quitting else { return }
                if (response as? HTTPURLResponse)?.statusCode == 200, let data = data,
                   let state = (try? JSONSerialization.jsonObject(with: data)) as? [String: Any],
                   state["shell"] as? String == "macos/1.0" {
                    self.ready = true
                    self.page.load(URLRequest(url: self.entry))
                } else if Date() < deadline {
                    DispatchQueue.main.asyncAfter(deadline: .now() + 0.3) { self.waitForEditor(until: deadline) }
                } else { self.fail("The local editor did not become ready. Quit the earlier build if it is still running, then reopen this app.") }
            }
        }.resume()
    }
    private func fail(_ message: String) {
        guard !quitting else { return }
        quitting = true
        let alert = NSAlert()
        alert.messageText = title
        alert.informativeText = message
        alert.runModal()
        NSApp.terminate(nil)
    }
    @objc func showEditor() { window.makeKeyAndOrderFront(nil); NSApp.activate(ignoringOtherApps: true) }
    @objc func openBrowser() { if ready { browserOpened = true; NSWorkspace.shared.open(entry) } }
    func applicationShouldHandleReopen(_ sender: NSApplication, hasVisibleWindows flag: Bool) -> Bool { showEditor(); return true }
    func applicationShouldTerminate(_ sender: NSApplication) -> NSApplication.TerminateReply {
        guard ready, engine.isRunning, !quitting else { return .terminateNow }
        if checkingQuit { return .terminateLater }
        checkingQuit = true
        // Ask the editor about pending edits and use its ordinary guarded Quit endpoint.
        page.evaluateJavaScript("window.dispatchEvent(new Event('beforeunload', {cancelable: true}))") { clean, _ in
            if (clean as? Bool) != true || !self.downloads.isEmpty || self.browserOpened {
                let alert = NSAlert()
                alert.messageText = "Quit the editor?"
                alert.informativeText = "An edit or export may still be in progress."
                alert.addButton(withTitle: "Keep Editing")
                alert.addButton(withTitle: "Quit")
                guard alert.runModal() == .alertSecondButtonReturn else {
                    self.checkingQuit = false; sender.reply(toApplicationShouldTerminate: false); return
                }
            }
            var req = URLRequest(url: self.base.appendingPathComponent("api/quit"))
            req.httpMethod = "POST"
            req.httpBody = Data("{}".utf8)
            req.timeoutInterval = 5
            req.setValue("application/json", forHTTPHeaderField: "Content-Type")
            req.setValue(self.token, forHTTPHeaderField: "X-SaveGarage-Token")
            URLSession.shared.dataTask(with: req) { _, response, _ in
                DispatchQueue.main.async {
                    let allowed = !self.engine.isRunning || (response as? HTTPURLResponse)?.statusCode == 200
                    self.checkingQuit = false; self.quitting = allowed
                    if !allowed {
                        let alert = NSAlert()
                        alert.messageText = "The editor is still running"
                        alert.informativeText = "Check the current operation in the editor and quit again when it finishes."
                        alert.runModal()
                    }
                    sender.reply(toApplicationShouldTerminate: allowed)
                }
            }.resume()
        }
        return .terminateLater
    }
    func applicationWillTerminate(_ notification: Notification) {
        quitting = true
        lifeline.fileHandleForWriting.closeFile()
        for file in downloads.values { try? FileManager.default.removeItem(at: file.temporary) }
    }
    func webView(_ webView: WKWebView, didFinish navigation: WKNavigation!) {
        guard let url = webView.url, local(url) else { return }
        // Confirm that the actual editor scripts loaded in WebKit. Avoid logging session URLs.
        webView.evaluateJavaScript("Boolean(document.querySelector('main') && window.SGEditorPreview && window.SG_CAR_MODELS)") { value, _ in
            if value as? Bool == true {
                FileHandle.standardOutput.write(Data("Native editor loaded in WebKit\n".utf8))
            }
        }
    }
    private func local(_ url: URL) -> Bool { url.scheme == "http" && url.host == "127.0.0.1" && url.port == port }
    func webView(_ webView: WKWebView, decidePolicyFor action: WKNavigationAction, decisionHandler: @escaping (WKNavigationActionPolicy) -> Void) {
        guard let url = action.request.url else { return decisionHandler(.cancel) }
        if action.shouldPerformDownload && (local(url) || url.scheme == "blob") { return decisionHandler(.download) }
        if local(url) || url.absoluteString == "about:blank" {
            if action.targetFrame == nil { webView.load(action.request); return decisionHandler(.cancel) }
            return decisionHandler(.allow)
        }
        if ["https", "http", "mailto"].contains(url.scheme), action.navigationType == .linkActivated || action.targetFrame == nil {
            NSWorkspace.shared.open(url)
        }
        decisionHandler(.cancel)
    }
    func webView(_ webView: WKWebView, decidePolicyFor response: WKNavigationResponse, decisionHandler: @escaping (WKNavigationResponsePolicy) -> Void) {
        let disposition = (response.response as? HTTPURLResponse)?.value(forHTTPHeaderField: "Content-Disposition") ?? ""
        decisionHandler(disposition.lowercased().hasPrefix("attachment") || !response.canShowMIMEType ? .download : .allow)
    }
    func webView(_ webView: WKWebView, navigationAction: WKNavigationAction, didBecome download: WKDownload) { download.delegate = self }
    func webView(_ webView: WKWebView, navigationResponse: WKNavigationResponse, didBecome download: WKDownload) { download.delegate = self }
    func download(_ download: WKDownload, decideDestinationUsing response: URLResponse, suggestedFilename: String, completionHandler: @escaping (URL?) -> Void) {
        let panel = NSSavePanel()
        panel.nameFieldStringValue = (suggestedFilename as NSString).lastPathComponent
        panel.beginSheetModal(for: window) { answer in
            guard answer == .OK, let final = panel.url else { return completionHandler(nil) }
            let temporary = final.deletingLastPathComponent().appendingPathComponent(".garage-export-" + UUID().uuidString)
            do {
                let destination = try MacExportDestination(final)
                self.downloads[ObjectIdentifier(download)] = (temporary, destination)
                completionHandler(temporary)
            } catch {
                completionHandler(nil)
                NSAlert(error: error).beginSheetModal(for: self.window)
            }
        }
    }
    func downloadDidFinish(_ download: WKDownload) {
        guard let file = downloads.removeValue(forKey: ObjectIdentifier(download)) else { return }
        do {
            try file.destination.publish(from: file.temporary)
        } catch {
            try? FileManager.default.removeItem(at: file.temporary)
            NSAlert(error: error).beginSheetModal(for: window)
        }
    }
    func download(_ download: WKDownload, didFailWithError error: Error, resumeData: Data?) {
        guard let file = downloads.removeValue(forKey: ObjectIdentifier(download)) else { return }
        try? FileManager.default.removeItem(at: file.temporary)
        NSAlert(error: error).beginSheetModal(for: window)
    }
    func userContentController(_ userContentController: WKUserContentController,
                               didReceive message: WKScriptMessage,
                               replyHandler: @escaping (Any?, String?) -> Void) {
        guard message.frameInfo.isMainFrame,
              let url = message.frameInfo.request.url,
              url.scheme == base.scheme, url.host == base.host, url.port == base.port,
              let body = message.body as? [String: String], let path = body["path"],
              (path.hasPrefix("/") || path.isEmpty) else {
            replyHandler(nil, "The model chooser requires the local editor.")
            return
        }
        let kind = body["kind"] ?? "destination"
        guard ["zip", "folder", "destination"].contains(kind) else {
            replyHandler(nil, "Unknown model selection.")
            return
        }
        let zip = kind == "zip", install = kind == "destination"
        let panel = NSOpenPanel()
        panel.title = install ? "Choose model storage" : "Import models"
        panel.message = install ? "Choose where to store Car Editor Studio models." : "Choose the downloaded ZIP or extracted model folder."
        panel.prompt = zip ? "Choose ZIP" : "Choose folder"
        panel.canChooseDirectories = !zip
        panel.canChooseFiles = zip
        if zip { panel.allowedContentTypes = [.zip] }
        panel.canCreateDirectories = install
        panel.allowsMultipleSelection = false
        let downloads = FileManager.default.urls(for: .downloadsDirectory, in: .userDomainMask).first
        var directory = path.isEmpty ? (downloads ?? FileManager.default.homeDirectoryForCurrentUser) : URL(fileURLWithPath: path, isDirectory: true)
        while !FileManager.default.fileExists(atPath: directory.path) && directory.path != "/" {
            directory.deleteLastPathComponent()
        }
        panel.directoryURL = directory
        panel.beginSheetModal(for: window) { answer in
            replyHandler(["path": answer == .OK ? (panel.url?.path as Any? ?? NSNull()) : NSNull()], nil)
        }
    }

    func webView(_ webView: WKWebView, runOpenPanelWith parameters: WKOpenPanelParameters, initiatedByFrame frame: WKFrameInfo, completionHandler: @escaping ([URL]?) -> Void) {
        let panel = NSOpenPanel()
        panel.allowsMultipleSelection = parameters.allowsMultipleSelection
        panel.canChooseDirectories = parameters.allowsDirectories
        panel.beginSheetModal(for: window) { answer in completionHandler(answer == .OK ? panel.urls : nil) }
    }
    func webView(_ webView: WKWebView, runJavaScriptConfirmPanelWithMessage message: String, initiatedByFrame frame: WKFrameInfo, completionHandler: @escaping (Bool) -> Void) {
        let alert = NSAlert()
        alert.messageText = message
        alert.addButton(withTitle: "OK")
        alert.addButton(withTitle: "Cancel")
        alert.beginSheetModal(for: window) { completionHandler($0 == .alertFirstButtonReturn) }
    }
    func webView(_ webView: WKWebView, runJavaScriptAlertPanelWithMessage message: String, initiatedByFrame frame: WKFrameInfo, completionHandler: @escaping () -> Void) {
        let alert = NSAlert()
        alert.messageText = message
        alert.beginSheetModal(for: window) { _ in completionHandler() }
    }
}

@main
private enum GarageApplication {
    static func main() {
        let application = NSApplication.shared
        let delegate = GarageWindow()
        application.delegate = delegate
        application.setActivationPolicy(.regular)
        withExtendedLifetime(delegate) { application.run() }
    }
}
