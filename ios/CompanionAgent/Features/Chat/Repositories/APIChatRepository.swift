import Foundation

final class APIChatRepository: ChatRepository {
    private let client = APIClient()

    func loadMessages() async throws -> [Message] {
        let response: MessagesResponseBody = try await client.get(
            "/messages",
            query: ["user_id": APIConfig.userID],
            as: MessagesResponseBody.self
        )
        return response.messages.map { $0.toMessage() }
    }

    func send(_ text: String) async throws -> Message {
        let trimmed = text.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !trimmed.isEmpty else { throw ChatError.emptyMessage }

        let response: ChatResponseBody = try await client.post(
            "/chat",
            body: ChatRequestBody(userId: APIConfig.userID, message: trimmed),
            as: ChatResponseBody.self
        )
        return Message(
            id: response.messageId,
            role: .assistant,
            text: response.reply,
            timestamp: Date(),
            mode: response.mode
        )
    }
}
