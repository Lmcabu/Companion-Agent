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

    func send(_ text: String) async throws -> ChatSendResult {
        let trimmed = text.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !trimmed.isEmpty else { throw ChatError.emptyMessage }

        let language = UserDefaults.standard.string(forKey: "app_language")
        let response: ChatResponseBody = try await client.post(
            "/chat",
            body: ChatRequestBody(userId: APIConfig.userID, message: trimmed, language: language),
            as: ChatResponseBody.self
        )
        let serverIDs = response.bubbleIds ?? [response.messageId]
        let bubbles = zip(response.bubbles, serverIDs).map { text, sid in
            Message(role: .assistant, text: text, mode: response.mode, serverID: sid)
        }
        return ChatSendResult(bubbles: bubbles, proposals: response.proposals ?? [])
    }

    func sendStream(_ text: String) -> AsyncThrowingStream<ChatStreamEvent, Error> {
        let trimmed = text.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !trimmed.isEmpty else {
            return AsyncThrowingStream { $0.finish(throwing: ChatError.emptyMessage) }
        }
        let language = UserDefaults.standard.string(forKey: "app_language")
        let body = ChatRequestBody(userId: APIConfig.userID, message: trimmed, language: language)

        return AsyncThrowingStream { continuation in
            Task {
                do {
                    for try await json in client.stream("/chat/stream", body: body) {
                        if let event = ChatStreamEvent.parse(json) {
                            continuation.yield(event)
                            if case .done = event { break }
                            if case .error = event { break }
                        }
                    }
                    continuation.finish()
                } catch {
                    continuation.finish(throwing: error)
                }
            }
        }
    }

    func submitFeedback(messageID: String, messageContent: String?, rating: Int, correction: String?, trigger: String) async {
        struct Ack: Decodable { let id: String }
        _ = try? await client.post(
            "/feedback",
            body: FeedbackRequestBody(
                userId: APIConfig.userID,
                messageId: messageID,
                messageContent: messageContent,
                rating: rating,
                correction: correction,
                trigger: trigger
            ),
            as: Ack.self
        )
    }

    func regenerate() async throws -> ChatSendResult {
        let language = UserDefaults.standard.string(forKey: "app_language")
        let response: RegenerateResponseBody = try await client.post(
            "/chat/regenerate",
            body: RegenerateRequestBody(userId: APIConfig.userID, language: language),
            as: RegenerateResponseBody.self
        )
        let serverIDs = response.bubbleIds ?? []
        let bubbles = zip(response.bubbles, serverIDs).map { text, sid in
            Message(role: .assistant, text: text, mode: response.mode, serverID: sid)
        }
        return ChatSendResult(bubbles: bubbles, proposals: [])
    }
}
