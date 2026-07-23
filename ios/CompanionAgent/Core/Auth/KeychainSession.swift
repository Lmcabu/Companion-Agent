import Foundation
import Security

/// Stores the Bellis session token and user ID in the Keychain after Apple sign-in.
/// Survives app updates and reinstalls; cleared only on explicit sign-out.
enum KeychainSession {
    private static let service = Bundle.main.bundleIdentifier ?? "com.companionagent.app"
    private static let tokenAccount  = "bellis_session_token"
    private static let userIDAccount = "bellis_session_user_id"

    static var isSignedIn: Bool { token != nil }
    static var token: String?  { read(account: tokenAccount) }
    static var userID: String? { read(account: userIDAccount) }

    static func save(token: String, userID: String) {
        write(token,  account: tokenAccount)
        write(userID, account: userIDAccount)
    }

    static func clear() {
        delete(account: tokenAccount)
        delete(account: userIDAccount)
    }

    // MARK: - Keychain primitives

    private static func read(account: String) -> String? {
        let query: [CFString: Any] = [
            kSecClass:       kSecClassGenericPassword,
            kSecAttrService: service,
            kSecAttrAccount: account,
            kSecReturnData:  true,
            kSecMatchLimit:  kSecMatchLimitOne,
        ]
        var item: AnyObject?
        guard SecItemCopyMatching(query as CFDictionary, &item) == errSecSuccess,
              let data = item as? Data else { return nil }
        return String(data: data, encoding: .utf8)
    }

    private static func write(_ value: String, account: String) {
        guard let data = value.data(using: .utf8) else { return }
        delete(account: account)
        let query: [CFString: Any] = [
            kSecClass:          kSecClassGenericPassword,
            kSecAttrService:    service,
            kSecAttrAccount:    account,
            kSecValueData:      data,
            kSecAttrAccessible: kSecAttrAccessibleAfterFirstUnlockThisDeviceOnly,
        ]
        SecItemAdd(query as CFDictionary, nil)
    }

    private static func delete(account: String) {
        let query: [CFString: Any] = [
            kSecClass:       kSecClassGenericPassword,
            kSecAttrService: service,
            kSecAttrAccount: account,
        ]
        SecItemDelete(query as CFDictionary)
    }
}
