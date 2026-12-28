// Local maintainer utility, built separately. Never linked into the editor or CI packages.
import AppKit
import CryptoKit
import Security
import LocalAuthentication

typealias Key = Curve25519.Signing.PrivateKey
let service = "io.github.zemabinks.garagedevbuild.release.v1"
let repository = "zemabinks/save-garage"
let indexName = "GarageDevBuild-updates.json"
let pinFile = Bundle.main.bundleURL.deletingLastPathComponent().appendingPathComponent("Update public key.txt")
let identity: [String: Any] = [
    kSecClass as String: kSecClassGenericPassword,
    kSecAttrAccount as String: repository,
    kSecAttrService as String: service
]

struct Refusal: LocalizedError {
    let reason: String
    init(_ reason: String) { self.reason = reason }
    var errorDescription: String? { reason }
}

func hex(_ bytes: some Sequence<UInt8>) -> String {
    bytes.map { String(format: "%02x", $0) }.joined()
}

func message(_ title: String, _ detail: String, _ action: String? = nil) -> Bool {
    let alert = NSAlert()
    alert.messageText = title
    alert.informativeText = detail
    alert.addButton(withTitle: action ?? "Done")
    if action != nil { alert.addButton(withTitle: "Cancel") }
    NSApp.activate(ignoringOtherApps: true)
    return alert.runModal() == .alertFirstButtonReturn
}

func ownerKey(create: Bool) throws -> Key {
    var query = identity
    query[kSecReturnData as String] = true
    query[kSecMatchLimit as String] = kSecMatchLimitOne
    var value: CFTypeRef?
    let status = SecItemCopyMatching(query as CFDictionary, &value)
    if status == errSecSuccess, let bytes = value as? Data {
        return try Key(rawRepresentation: bytes)
    }
    guard status == errSecItemNotFound && create else {
        throw Refusal("Your Mac could not open the signing key. Unlock your login Keychain and try again.")
    }
    guard !FileManager.default.fileExists(atPath: pinFile.path) else {
        throw Refusal("A public key already exists. Restore its original Keychain before continuing.")
    }
    let key = Key()
    var record = identity
    record[kSecAttrLabel as String] = "Garage Development Build · Release signing"
    record[kSecValueData as String] = key.rawRepresentation
    guard SecItemAdd(record as CFDictionary, nil) == errSecSuccess else {
        throw Refusal("Your Mac could not save the key in Keychain. No update was published.")
    }
    let saved = try ownerKey(create: false)
    guard saved.publicKey.rawRepresentation == key.publicKey.rawRepresentation else {
        throw Refusal("Keychain verification failed.")
    }
    return saved
}

func recordPublicKey(_ key: Key) throws {
    let check = Data("Garage Development Build key check".utf8)
    let proof = try key.signature(for: check)
    guard key.publicKey.isValidSignature(proof, for: check) else { throw Refusal("Signing check failed.") }
    let bytes = Data((hex(key.publicKey.rawRepresentation) + "\n").utf8)
    if FileManager.default.fileExists(atPath: pinFile.path) {
        guard try Data(contentsOf: pinFile) == bytes else {
            throw Refusal("The public key differs from the saved identity. No file was replaced.")
        }
    } else {
        try bytes.write(to: pinFile, options: .withoutOverwriting)
    }
}

struct Package: Decodable {
    let bytes: Int
    let sha256, tree: String
}
struct Release: Decodable {
    let repository, version: String
    let packages: [String: Package]
    let updateTargets: [String]?
    static let archives = ["windows-x64": "zip", "macos-x64": "zip",
                           "macos-arm64": "zip", "linux-x64": "tar.gz"]
    var targets: [String] { updateTargets ?? Self.archives.keys.sorted() }
    var platforms: String { targets.joined(separator: ", ") }
    let `protocol`: Int
}

func review(_ index: URL) throws -> (Release, Data) {
    let attributes = try index.resourceValues(forKeys: [.isRegularFileKey, .isSymbolicLinkKey, .fileSizeKey])
    guard index.lastPathComponent == indexName, attributes.isRegularFile == true,
          attributes.isSymbolicLink != true, let size = attributes.fileSize, (1...65536).contains(size) else {
        throw Refusal("Select the prepared update list.")
    }
    let data = try Data(contentsOf: index)
    let release = try JSONDecoder().decode(Release.self, from: data)
    guard release.repository == repository, release.protocol == 1, !release.targets.isEmpty,
          release.targets == Set(release.targets).sorted(), release.packages.count == release.targets.count,
          release.version.range(of: #"^(?:0|[1-9][0-9]{0,7})(?:\.(?:0|[1-9][0-9]{0,7})){2}-dev\.(?:0|[1-9][0-9]{0,7})\z"#,
                                options: .regularExpression) != nil else {
        throw Refusal("This is not a compatible development release.")
    }
    for target in release.targets {
        guard let ext = Release.archives[target] else { throw Refusal("Unknown update platform.") }
        let suffix = target + "." + ext
        let name = "GarageDevBuild-\(release.version)-\(suffix)"
        let file = index.deletingLastPathComponent().appendingPathComponent(name)
        let resource = try file.resourceValues(forKeys: [.isRegularFileKey, .isSymbolicLinkKey, .fileSizeKey])
        guard let package = release.packages[name], (1...104857600).contains(package.bytes),
              resource.isRegularFile == true, resource.isSymbolicLink != true, resource.fileSize == package.bytes,
              package.tree.range(of: #"^[a-f0-9]{64}\z"#, options: .regularExpression) != nil,
              hex(SHA256.hash(data: try Data(contentsOf: file, options: .mappedIfSafe))) == package.sha256 else {
            throw Refusal("The release files don’t match the update list. Nothing was signed.")
        }
    }
    return (release, data)
}

// Bind the native prompt to the exact release checked by sign_updates.py.
// No folder scanning, auto-selection by date or signing based on a URL event.
struct ReviewedRequest {
    let file: URL
    let version: String
    let data: Data
    let pin: String
    let platforms: String

    init(_ args: [String]) throws {
        guard args.count == 6, ["--sign-reviewed", "--check-reviewed"].contains(args[1]),
              args[2].hasPrefix("/"), args[5].range(of: #"^[a-f0-9]{64}\z"#, options: .regularExpression) != nil else {
            throw Refusal("Start signing from the release preparation command.")
        }
        file = URL(fileURLWithPath: args[2])
        version = args[3]
        pin = args[5]
        let (release, bytes) = try review(file)
        guard release.version == version, hex(SHA256.hash(data: bytes)) == args[4],
              try Data(contentsOf: pinFile) == Data((pin + "\n").utf8) else {
            throw Refusal("The reviewed release or signing identity changed.")
        }
        platforms = release.platforms
        data = bytes
        try requireUnsigned()
    }

    func requireUnsigned() throws {
        let path = file.appendingPathExtension("sig").path
        if FileManager.default.fileExists(atPath: path) ||
           (try? FileManager.default.destinationOfSymbolicLink(atPath: path)) != nil {
            throw Refusal("There is already a signature at this location.")
        }
    }

    func finish(using key: Key) throws {
        try requireUnsigned()
        guard hex(key.publicKey.rawRepresentation) == pin, try review(file).1 == data else {
            throw Refusal("The signing key or release changed during approval.")
        }
        try writeSignature(key, data, file)
    }
}

func writeSignature(_ key: Key, _ data: Data, _ file: URL) throws {
    let signature = try key.signature(for: data)
    guard key.publicKey.isValidSignature(signature, for: data), try Data(contentsOf: file) == data else {
        throw Refusal("The update list changed. Nothing was written.")
    }
    try signature.write(to: file.appendingPathExtension("sig"), options: .withoutOverwriting)
}

func signRelease() throws {
    let panel = NSOpenPanel()
    panel.message = "Choose the reviewed update list beside the release packages."
    panel.canChooseDirectories = false
    guard panel.runModal() == .OK, let file = panel.url else { return }
    let (release, data) = try review(file)
    guard message("Sign \(release.version)?",
                  "Approve verified downloads for \(release.platforms). Signing is separate from publishing.",
                  "Sign Release") else { return }
    let context = LAContext()
    context.evaluatePolicy(.deviceOwnerAuthentication, localizedReason: "Sign development build \(release.version)") { ok, _ in
        DispatchQueue.main.async {
            defer { NSApp.stop(nil) }
            guard ok else { return }
            do {
                let key = try ownerKey(create: false)
                try recordPublicKey(key)
                try writeSignature(key, data, file)
                _ = message("Release signed", "The signature is beside the update list. Nothing was uploaded.")
            } catch { _ = message("Couldn’t sign", error.localizedDescription) }
        }
    }
    NSApp.run()
}

#if DIRECT_SIGNING
// This companion has no setup flow. It can only use an already enrolled key.
do {
    let request = try ReviewedRequest(CommandLine.arguments)
    if CommandLine.arguments[1] == "--check-reviewed" { exit(0) }
    let app = NSApplication.shared
    app.setActivationPolicy(.regular)
    app.activate(ignoringOtherApps: true)
    let context = LAContext()
    let reason = "Sign Garage Development Build \(request.version) for \(request.platforms)."
    context.evaluatePolicy(.deviceOwnerAuthentication, localizedReason: reason) { ok, _ in
        DispatchQueue.main.async {
            guard ok else {
                fputs("Signing cancelled or authentication failed.\n", stderr)
                exit(2)
            }
            do {
                try request.finish(using: ownerKey(create: false))
                exit(0)
            } catch {
                fputs("Could not sign: \(error.localizedDescription)\n", stderr)
                exit(1)
            }
        }
    }
    app.run()
    exit(2)
} catch {
    fputs("Could not prepare signing: \(error.localizedDescription)\n", stderr)
    exit(1)
}
#elseif OWNER_FIXTURE
// In-memory only. This target never contacts the user's Keychain or writes production files.
let key = Key()
let (release, index) = try review(URL(fileURLWithPath: CommandLine.arguments[1]))
let signature = try key.signature(for: index)
guard key.publicKey.isValidSignature(signature, for: index) else { exit(1) }
print(release.version, hex(key.publicKey.rawRepresentation), hex(signature))
#else
let app = NSApplication.shared
app.setActivationPolicy(.regular)
do {
    if FileManager.default.fileExists(atPath: pinFile.path) {
        if message("Update signing is set up", "This Mac keeps your signing key in Keychain. Only sign a release you have reviewed.", "Choose Release…") {
            try signRelease()
        }
    } else if message("Set up updates for your fork?",
                      "Your Mac will keep the private key in Keychain. You can use it later to approve releases. Nothing is published or changed in your installed app.",
                      "Set Up Updates") {
        try recordPublicKey(ownerKey(create: true))
        _ = message("Setup complete", "You can close this window. Your Mac saved the public information for the build. There’s nothing to copy or send.")
    }
} catch { _ = message("Couldn’t finish", error.localizedDescription) }
#endif
