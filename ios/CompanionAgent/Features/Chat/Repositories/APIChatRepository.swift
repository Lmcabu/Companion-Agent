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

    func fetchPending() async throws -> [[Message]] {
        let response: PendingCheckInResponse = try await client.get(
            "/check-in/pending",
            query: ["user_id": APIConfig.userID],
            as: PendingCheckInResponse.self
        )
        return response.messages.map { item in
            item.bubbles.map { Message(role: .assistant, text: $0) }
        }
    }

    func send(_ text: String) async throws -> [Message] {
        let trimmed = text.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !trimmed.isEmpty else { throw ChatError.emptyMessage }

        let response: ChatResponseBody = try await client.post(
            "/chat",
            body: ChatRequestBody(userId: APIConfig.userID, message: trimmed),
            as: ChatResponseBody.self
        )
        return response.bubbles.map { bubble in
            Message(role: .assistant, text: bubble, mode: response.mode)
        }
    }
}
