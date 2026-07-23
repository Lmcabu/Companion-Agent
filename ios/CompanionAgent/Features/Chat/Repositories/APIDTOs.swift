import Foundation

// MARK: - Chat (API_SPEC)

struct ChatRequestBody: Encodable {
    let userId: String
    let message: String
    let language: String?

    enum CodingKeys: String, CodingKey {
        case userId = "user_id"
        case message
        case language
    }
}

struct MemoryProposalDTO: Decodable, Identifiable {
    let id: String
    let kind: String
    let content: String
    let key: String?
}

struct ChatResponseBody: Decodable {
    let reply: String
    let bubbles: [String]
    let bubbleIds: [UUID]?
    let mode: String
    let messageId: UUID
    let proposals: [MemoryProposalDTO]?

    enum CodingKeys: String, CodingKey {
        case reply
        case bubbles
        case bubbleIds = "bubble_ids"
        case mode
        case messageId = "message_id"
        case proposals = "memory_proposals"
    }
}

struct RegenerateRequestBody: Encodable {
    let userId: String
    let language: String?
    enum CodingKeys: String, CodingKey {
        case userId = "user_id"
        case language
    }
}

struct RegenerateResponseBody: Decodable {
    let bubbles: [String]
    let bubbleIds: [UUID]?
    let mode: String
    let messageId: String
    enum CodingKeys: String, CodingKey {
        case bubbles, mode
        case bubbleIds = "bubble_ids"
        case messageId = "message_id"
    }
}

struct FeedbackRequestBody: Encodable {
    let userId: String
    let messageId: String
    let messageContent: String?
    let rating: Int
    let correction: String?
    let trigger: String
    enum CodingKeys: String, CodingKey {
        case userId = "user_id"
        case messageId = "message_id"
        case messageContent = "message_content"
        case rating, correction, trigger
    }
}

struct FeedbackResponseBody: Decodable {
    let id: String
}

// MARK: - SSE streaming

enum ChatStreamEvent {
    case token(delta: String)
    case done(bubbles: [String], bubbleIds: [String], mode: String, messageId: String)
    case error(detail: String)

    static func parse(_ jsonString: String) -> ChatStreamEvent? {
        guard let data = jsonString.data(using: .utf8),
              let obj = try? JSONSerialization.jsonObject(with: data) as? [String: Any],
              let type = obj["type"] as? String else { return nil }
        switch type {
        case "token":
            return (obj["delta"] as? String).map { .token(delta: $0) }
        case "done":
            let bubbles = obj["bubbles"] as? [String] ?? []
            let ids = obj["bubble_ids"] as? [String] ?? []
            let mode = obj["mode"] as? String ?? ""
            let messageId = obj["message_id"] as? String ?? ""
            return .done(bubbles: bubbles, bubbleIds: ids, mode: mode, messageId: messageId)
        case "error":
            return (obj["detail"] as? String).map { .error(detail: $0) }
        default:
            return nil
        }
    }
}

// MARK: - Messages

struct MessagesResponseBody: Decodable {
    let messages: [MessageDTO]
}

struct MessageDTO: Decodable {
    let id: UUID
    let role: MessageRole
    let content: String
    let mode: String?
    let createdAt: Date

    enum CodingKeys: String, CodingKey {
        case id
        case role
        case content
        case mode
        case createdAt = "created_at"
    }

    func toMessage() -> Message {
        Message(
            id: id,
            role: role,
            text: content,
            timestamp: createdAt,
            mode: mode
        )
    }
}

// MARK: - Memory

struct MemoryDTO: Decodable {
    let id: UUID
    let userId: UUID
    let memoryKey: String
    let memoryValue: String
    let createdAt: Date
    let updatedAt: Date

    enum CodingKeys: String, CodingKey {
        case id
        case userId = "user_id"
        case memoryKey = "memory_key"
        case memoryValue = "memory_value"
        case createdAt = "created_at"
        case updatedAt = "updated_at"
    }
}

struct MemoryListDTO: Decodable {
    let memories: [MemoryDTO]
}

struct MemoryUpsertRequest: Encodable {
    let userId: String
    let memoryKey: String
    let memoryValue: String

    enum CodingKeys: String, CodingKey {
        case userId = "user_id"
        case memoryKey = "memory_key"
        case memoryValue = "memory_value"
    }
}

// MARK: - Proactive check-ins

struct PendingCheckInResponse: Decodable {
    let messages: [PendingCheckInItem]
}

struct PendingCheckInItem: Decodable {
    let id: String
    let triggerType: String
    let bubbles: [String]

    enum CodingKeys: String, CodingKey {
        case id
        case triggerType = "trigger_type"
        case bubbles
    }
}

// MARK: - Mood (API_SPEC)

struct MoodLogRequestBody: Encodable {
    let userId: String
    let moodScore: Int
    let anxietySource: String
    let desiredSupport: String
    let note: String?

    enum CodingKeys: String, CodingKey {
        case userId = "user_id"
        case moodScore = "mood_score"
        case anxietySource = "anxiety_source"
        case desiredSupport = "desired_support"
        case note
    }
}

struct MoodLogDTO: Decodable {
    let id: UUID
    let userId: UUID
    let moodScore: Int
    let anxietySource: String
    let desiredSupport: String
    let note: String?
    let createdAt: Date

    enum CodingKeys: String, CodingKey {
        case id
        case userId = "user_id"
        case moodScore = "mood_score"
        case anxietySource = "anxiety_source"
        case desiredSupport = "desired_support"
        case note
        case createdAt = "created_at"
    }

    func toEntry() -> MoodEntry {
        MoodEntry(
            id: id,
            moodScore: moodScore,
            anxietySource: AnxietySource(rawValue: anxietySource) ?? .other,
            desiredSupport: DesiredSupport(rawValue: desiredSupport) ?? .comfort,
            note: note ?? "",
            createdAt: createdAt
        )
    }
}
