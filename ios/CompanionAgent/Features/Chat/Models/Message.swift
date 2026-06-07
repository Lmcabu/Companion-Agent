import Foundation

enum MessageRole: String, Codable {
    case user
    case assistant
    case typing  // local only — never persisted or decoded from server
}

struct Message: Identifiable, Equatable, Codable {
    let id: UUID
    let role: MessageRole
    let text: String
    let timestamp: Date
    var mode: String?

    init(
        id: UUID = UUID(),
        role: MessageRole,
        text: String,
        timestamp: Date = Date(),
        mode: String? = nil
    ) {
        self.id = id
        self.role = role
        self.text = text
        self.timestamp = timestamp
        self.mode = mode
    }
}
