// Actual filesystem checks for the same publication code used by the macOS export dialog.
import Foundation

@main
private enum MacExportCheck {
    static func main() throws {
        let files = FileManager.default
        let root = files.temporaryDirectory.appendingPathComponent("garage-export-check-" + UUID().uuidString)
        try files.createDirectory(at: root, withIntermediateDirectories: false)
        defer { try? files.removeItem(at: root) }

        let final = root.appendingPathComponent("export")
        let temporary = root.appendingPathComponent("incoming")
        let incoming = Data("completed export".utf8)
        let other = Data("a different user's file".utf8)
        func verify(_ condition: Bool, _ message: String) throws {
            if !condition { throw NSError(domain: "MacExportCheck", code: 1, userInfo: [NSLocalizedDescriptionKey: message]) }
        }
        func mustPreserve(_ destination: MacExportDestination) throws {
            do {
                try destination.publish(from: temporary)
            } catch {
                try verify(Data(contentsOf: final) == other && Data(contentsOf: temporary) == incoming,
                           "A collision changed the destination or incoming file.")
                return
            }
            try verify(false, "An unapproved replacement succeeded.")
        }

        let fresh = try MacExportDestination(final)
        try incoming.write(to: temporary)
        try fresh.publish(from: temporary)
        try verify(Data(contentsOf: final) == incoming && !files.fileExists(atPath: temporary.path), "Fresh publication failed.")

        let confirmed = try MacExportDestination(final)
        try other.write(to: temporary)
        try confirmed.publish(from: temporary)
        try verify(Data(contentsOf: final) == other && !files.fileExists(atPath: temporary.path), "Confirmed replacement failed.")

        try files.removeItem(at: final)
        let initiallyVacant = try MacExportDestination(final)
        try other.write(to: final)
        try incoming.write(to: temporary)
        try mustPreserve(initiallyVacant)

        try incoming.write(to: final)
        let beforeEdit = try MacExportDestination(final)
        try other.write(to: final)
        try mustPreserve(beforeEdit)

        print("Mac exports passed new, confirmed replacement, late collision and changed destination checks.")
    }
}
