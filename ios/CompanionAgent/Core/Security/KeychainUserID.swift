import Foundation
import Security

/// Generates a UUID on first launch and persists it in the Keychain.
/// Survives app reinstalls and app updates on the same device.
/// No special entitlements required.
enum KeychainUserID {
    private static let service = Bundle.main.bundleIdentifier ?? "com.companionagent.app"
    private static let account = "companion_user_id"

    /// The stable user ID for this installation. Generated once, never changes.
    static var id: String {
        if let existing = read() { return existing }
        let new = UUID().uuidString.lowercased()
        save(new)
        return new
    }

    private static func read() -> String? {
        let query: [CFString: Any] = [
            kSecClass:       kSecClassGenericPassword,
            kSecAttrService: service,
            kSecAttrAccount: account,
            kSecReturnData:  true,
            kSecMatchLimit:  kSecMatchLimitOne,
        ]
        var item: AnyObject?
        guard SecItemCopyMatching(query as CFDictionary, &item) == errSecSuccess,
              let data = item as? Data,
              let str  = String(data: data, encoding: .utf8)
        else { return nil }
        return str
    }

    private static func save(_ id: String) {
        guard let data = id.data(using: .utf8) else { return }
        // Delete any stale entry first
        let deleteQuery: [CFString: Any] = [
            kSecClass:       kSecClassGenericPassword,
            kSecAttrService: service,
            kSecAttrAccount: account,
        ]
        SecItemDelete(deleteQuery as CFDictionary)

        let addQuery: [CFString: Any] = [
            kSecClass:          kSecClassGenericPassword,
            kSecAttrService:    service,
            kSecAttrAccount:    account,
            kSecValueData:      data,
            // Device-only — no iCloud entitlement required; persists across reinstalls
            kSecAttrAccessible: kSecAttrAccessibleAfterFirstUnlockThisDeviceOnly,
        ]
        SecItemAdd(addQuery as CFDictionary, nil)
    }
}
