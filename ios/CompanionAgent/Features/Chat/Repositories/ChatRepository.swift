import Foundation

protocol ChatRepository {
    func loadMessages() async throws -> [Message]
    func send(_ text: String) async throws -> [Message]
    func fetchPending() async throws -> [[Message]]
}

extension ChatRepository {
    func fetchPending() async throws -> [[Message]] { [] }
}
