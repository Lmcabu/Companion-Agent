import Foundation

enum APIConfig {
    static let baseURLOverrideKey = "api_base_url_override"
    static let userIDKey = "api_user_id"

    /// Stable identity for this user/device. Keychain-persisted; survives reinstalls.
    static var defaultUserID: String { KeychainUserID.id }

    static var userID: String {
        // 1. Debug override from Settings
        let stored = UserDefaults.standard.string(forKey: userIDKey)?
            .trimmingCharacters(in: .whitespacesAndNewlines)
        if let stored, !stored.isEmpty { return stored }
        // 2. Authenticated user (Sign in with Apple)
        if let sessionUID = KeychainSession.userID { return sessionUID }
        // 3. Fallback device UUID (dev / pre-auth)
        return KeychainUserID.id
    }

    /// Default DEBUG URL uses 127.0.0.1 — works in the **simulator** only.
    /// On a **physical iPhone**, set a custom URL in Settings (Mac LAN IP).
    static var baseURL: URL {
        if let override = UserDefaults.standard.string(forKey: baseURLOverrideKey)?
            .trimmingCharacters(in: .whitespacesAndNewlines),
           !override.isEmpty,
           let url = URL(string: override) {
            return url
        }
        return URL(string: defaultBaseURLString)!
    }

    static var defaultBaseURLString: String {
        #if DEBUG
        return "http://127.0.0.1:8000"
        #else
        return "https://companion-v1-production.up.railway.app"
        #endif
    }
}
