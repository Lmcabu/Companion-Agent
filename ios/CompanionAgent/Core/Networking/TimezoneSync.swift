import Foundation

enum TimezoneSync {
    private static let lastSyncKey = "timezone_last_sync"
    private static let minIntervalSeconds: TimeInterval = 3600

    static func syncIfNeeded() async {
        let last = UserDefaults.standard.double(forKey: lastSyncKey)
        let now = Date().timeIntervalSince1970
        guard now - last > minIntervalSeconds else { return }

        let tz = TimeZone.current.identifier
        struct Body: Encodable {
            let user_id: String
            let timezone: String
        }
        struct Ack: Decodable {}

        _ = try? await APIClient().post(
            "/user/timezone",
            body: Body(user_id: APIConfig.userID, timezone: tz),
            as: Ack.self
        )
        UserDefaults.standard.set(now, forKey: lastSyncKey)
    }
}
