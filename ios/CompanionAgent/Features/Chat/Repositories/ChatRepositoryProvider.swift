import Foundation

enum ChatRepositoryProvider {
    private static let useMockKey = "use_mock_chat"

    static func make() -> ChatRepository {
        if UserDefaults.standard.bool(forKey: useMockKey) {
            return MockChatRepository()
        }
        return APIChatRepository()
    }

    static var usesMock: Bool {
        get { UserDefaults.standard.bool(forKey: useMockKey) }
        set { UserDefaults.standard.set(newValue, forKey: useMockKey) }
    }
}
