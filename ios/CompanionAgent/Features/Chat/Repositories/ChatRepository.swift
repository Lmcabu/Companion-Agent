import Foundation

struct ChatSendResult {
    let bubbles: [Message]
    let proposals: [MemoryProposalDTO]
}

protocol ChatRepository {
    func loadMessages() async throws -> [Message]
    func send(_ text: String) async throws -> ChatSendResult
    func sendStream(_ text: String) -> AsyncThrowingStream<ChatStreamEvent, Error>
    func fetchPending() async throws -> [[Message]]
    func submitFeedback(messageID: String, messageContent: String?, rating: Int, correction: String?, trigger: String) async
    func regenerate() async throws -> ChatSendResult
}

extension ChatRepository {
    func fetchPending() async throws -> [[Message]] { [] }

    // Default: wrap the non-streaming send() so mock/test repos work without changes
    func sendStream(_ text: String) -> AsyncThrowingStream<ChatStreamEvent, Error> {
        AsyncThrowingStream { continuation in
            Task {
                do {
                    let result = try await send(text)
                    let bubbles = result.bubbles.map { $0.text }
                    let ids = result.bubbles.compactMap { $0.serverID?.uuidString }
                    let mode = result.bubbles.first?.mode ?? ""
                    let messageId = ids.first ?? ""
                    continuation.yield(.done(bubbles: bubbles, bubbleIds: ids, mode: mode, messageId: messageId))
                    continuation.finish()
                } catch {
                    continuation.finish(throwing: error)
                }
            }
        }
    }
}
