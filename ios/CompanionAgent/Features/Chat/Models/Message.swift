import Foundation

enum MessageRole: String, Codable {
    case user
    case assistant
    case typing    // local only — never persisted or decoded from server
    case streaming // local only — live token accumulation during SSE stream
}

struct Message: Identifiable, Equatable, Codable {
    let id: UUID
    let role: MessageRole
    let text: String
    let timestamp: Date
    var mode: String?
    /// Server-assigned UUID for this message row (used for feedback submission).
    /// Equals `id` for messages loaded from history; may differ for locally-created bubbles.
    var serverID: UUID?

    init(
        id: UUID = UUID(),
        role: MessageRole,
        text: String,
        timestamp: Date = Date(),
        mode: String? = nil,
        serverID: UUID? = nil
    ) {
        self.id = id
        self.role = role
        self.text = text
        self.timestamp = timestamp
        self.mode = mode
        self.serverID = serverID
    }
}
