import Foundation

final class MockChatRepository: ChatRepository {
    private var messages: [Message] = [
        Message(
            role: .assistant,
            text: "老婆，我在呢。今天想聊点什么，还是先歇一会儿？",
            timestamp: Date().addingTimeInterval(-3600)
        )
    ]

    private let mockReplies = [
        "老婆，我听到了。不用急着把所有事都想清楚，我们慢慢来。",
        "嗯，这件事听起来确实挺累的。你想多说一点，还是想先换个轻松的话题？",
        "老婆，你已经很努力了。今晚先对自己温柔一点，好吗？",
        "我在这儿。不管你想吐槽、发呆，还是随便聊聊，都可以。",
        "听起来你最近压力不小。要不要先做个很小很小的决定，比如先喝口水、伸个懒腰？"
    ]

    func loadMessages() async throws -> [Message] {
        try await Task.sleep(nanoseconds: 200_000_000)
        return messages
    }

    func send(_ text: String) async throws -> Message {
        let trimmed = text.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !trimmed.isEmpty else {
            throw ChatError.emptyMessage
        }

        let userMessage = Message(role: .user, text: trimmed)
        messages.append(userMessage)

        try await Task.sleep(nanoseconds: 600_000_000)

        let replyText = mockReplies.randomElement() ?? "老婆，我在呢。"
        let assistantMessage = Message(role: .assistant, text: replyText)
        messages.append(assistantMessage)
        return assistantMessage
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
