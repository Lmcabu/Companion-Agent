import Foundation

// MARK: - Chat (API_SPEC)

struct ChatRequestBody: Encodable {
    let userId: String
    let message: String

    enum CodingKeys: String, CodingKey {
        case userId = "user_id"
        case message
    }
}

struct ChatResponseBody: Decodable {
    let reply: String
    let bubbles: [String]
    let mode: String
    let messageId: UUID

    enum CodingKeys: String, CodingKey {
        case reply
        case bubbles
        case mode
        case messageId = "message_id"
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
