import Foundation

final class MockChatRepository: ChatRepository {
    private var messages: [Message] = [
        Message(
            role: .assistant,
            text: "老婆，我在呢。今天想聊点什么，还是先歇一会儿？",
            timestamp: Date().addingTimeInterval(-3600)
        )
    ]

    private let mockReplies: [[String]] = [
        ["老婆…", "听到了", "不用急着把所有事都想清楚，我们慢慢来"],
        ["嗯", "这件事听起来确实挺累的", "你想多说一点，还是先换个轻松的话题？"],
        ["老婆", "你已经很努力了", "今晚先对自己温柔一点好吗？"],
        ["我在这儿", "不管你想吐槽、发呆，还是随便聊聊，都可以"],
        ["哎…", "压力不小呢", "要不要先喝口水、伸个懒腰？"],
    ]

    func loadMessages() async throws -> [Message] {
        try await Task.sleep(nanoseconds: 200_000_000)
        return messages
    }

    func submitFeedback(messageID: String, messageContent: String?, rating: Int, correction: String?, trigger: String) async {}

    func regenerate() async throws -> ChatSendResult {
        let bubbleTexts = mockReplies.randomElement() ?? ["老婆，我在呢。"]
        let bubbles = bubbleTexts.map { Message(role: .assistant, text: $0) }
        if let last = messages.lastIndex(where: { $0.role == .assistant }) {
            messages.removeSubrange(last...)
        }
        messages.append(contentsOf: bubbles)
        return ChatSendResult(bubbles: bubbles, proposals: [])
    }

    func send(_ text: String) async throws -> ChatSendResult {
        let trimmed = text.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !trimmed.isEmpty else {
            throw ChatError.emptyMessage
        }

        let userMessage = Message(role: .user, text: trimmed)
        messages.append(userMessage)

        try await Task.sleep(nanoseconds: 800_000_000)

        let bubbleTexts = mockReplies.randomElement() ?? ["老婆，我在呢。"]
        let bubbles = bubbleTexts.map { Message(role: .assistant, text: $0) }
        messages.append(contentsOf: bubbles)
        return ChatSendResult(bubbles: bubbles, proposals: [])
    }
}

enum ChatError: LocalizedError {
    case emptyMessage

    var errorDescription: String? {
        switch self {
        case .emptyMessage:
            return "消息不能为空"
        }
    }
}
