import Foundation

protocol ChatRepository {
    func loadMessages() async throws -> [Message]
    func send(_ text: String) async throws -> [Message]
}
