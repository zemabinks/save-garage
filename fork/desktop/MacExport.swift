// Unofficial contribution build. GPL-3.0 with the additional terms in NOTICE.
import Darwin
import Foundation

/// The destination accepted by NSSavePanel, including its standard replacement confirmation.
struct MacExportDestination {
    private struct Fingerprint: Equatable {
        let device: dev_t
        let inode: ino_t
        let size: off_t
        let seconds: Int
        let nanos: Int
    }

    private let final: URL
    private let approved: Fingerprint?

    private static func fileError(_ number: Int32, _ url: URL) -> NSError {
        NSError(domain: NSPOSIXErrorDomain, code: Int(number), userInfo: [NSFilePathErrorKey: url.path])
    }

    private static func fingerprint(_ url: URL) throws -> Fingerprint? {
        var info = stat()
        guard lstat(url.path, &info) == 0 else {
            let code = errno
            if code == ENOENT { return nil }
            throw fileError(code, url)
        }
        return Fingerprint(device: info.st_dev, inode: info.st_ino, size: info.st_size,
                           seconds: info.st_mtimespec.tv_sec, nanos: info.st_mtimespec.tv_nsec)
    }

    init(_ url: URL) throws {
        final = url
        approved = try Self.fingerprint(url)
    }

    func publish(from temporary: URL) throws {
        if let approved = approved, let current = try Self.fingerprint(final) {
            guard approved == current else {
                throw NSError(domain: NSCocoaErrorDomain, code: NSFileWriteFileExistsError,
                              userInfo: [NSLocalizedDescriptionKey: "The destination changed after you chose it. Choose a filename and export again."])
            }
            _ = try FileManager.default.replaceItemAt(final, withItemAt: temporary)
            return
        }
        // The temporary and final names share a directory. Reserve the new name atomically.
        guard renamex_np(temporary.path, final.path, UInt32(RENAME_EXCL)) == 0 else {
            throw Self.fileError(errno, final)
        }
    }
}
