import Foundation
import Observation
import SwiftUI

@Observable
final class ChatViewModel {
    private(set) var messages: [Message] = []
    var inputText = ""
    private(set) var isLoading = false
    private(set) var isSending = false
    var errorMessage: String?
    var pendingProposals: [MemoryProposalDTO] = []

    // RL feedback state
    private(set) var bubbleRatings: [UUID: Int] = [:]   // message.id → +1 / -1
    var correctionTarget: Message? = nil                  // bubble being corrected

    private let repository: ChatRepository

    init(repository: ChatRepository = ChatRepositoryProvider.make()) {
        self.repository = repository
    }

    func loadMessages() async {
        isLoading = true
        errorMessage = nil
        defer { isLoading = false }

        do {
            messages = try await repository.loadMessages()
        } catch {
            errorMessage = error.localizedDescription
        }
    }

    func clearError() {
        errorMessage = nil
    }

    func sendMessage() async {
        let text = inputText.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !text.isEmpty, !isSending else { return }

        isSending = true
        errorMessage = nil
        inputText = ""

        let pendingUser = Message(role: .user, text: text)
        messages.append(pendingUser)

        let waitIndicator = Message(role: .typing, text: "")
        messages.append(waitIndicator)

        var streamingMsgId: UUID? = nil
        var accumulatedRaw = ""

        do {
            for try await event in repository.sendStream(text) {
                switch event {
                case .token(let delta):
                    accumulatedRaw += delta
                    let displayText = liveDisplayText(from: accumulatedRaw)
                    if let sid = streamingMsgId {
                        if let idx = messages.firstIndex(where: { $0.id == sid }) {
                            messages[idx] = Message(id: sid, role: .streaming, text: displayText)
                        }
                    } else {
                        messages.removeAll { $0.id == waitIndicator.id }
                        let streamMsg = Message(role: .streaming, text: displayText)
                        streamingMsgId = streamMsg.id
                        messages.append(streamMsg)
                    }

                case .done(let bubbles, let bubbleIds, let mode, _):
                    if let sid = streamingMsgId {
                        messages.removeAll { $0.id == sid }
                    }
                    messages.removeAll { $0.id == waitIndicator.id }

                    let paddedIds = bubbleIds + Array(repeating: "", count: max(0, bubbles.count - bubbleIds.count))
                    let finalBubbles = zip(bubbles, paddedIds).map { bText, sid in
                        Message(role: .assistant, text: bText, mode: mode,
                                serverID: UUID(uuidString: sid))
                    }
                    for (i, bubble) in finalBubbles.enumerated() {
                        withAnimation(.spring(response: 0.28, dampingFraction: 0.8)) {
                            messages.append(bubble)
                        }
                        if i < finalBubbles.count - 1 {
                            try await Task.sleep(nanoseconds: Self.betweenBubblesNs)
                        }
                    }

                case .error(let detail):
                    messages.removeAll { $0.id == waitIndicator.id }
                    if let sid = streamingMsgId { messages.removeAll { $0.id == sid } }
                    messages.removeAll { $0.id == pendingUser.id }
                    errorMessage = detail
                    inputText = text
                }
            }
        } catch {
            messages.removeAll { $0.id == pendingUser.id }
            messages.removeAll { $0.role == .typing }
            if let sid = streamingMsgId { messages.removeAll { $0.id == sid } }
            errorMessage = error.localizedDescription
            inputText = text
        }

        isSending = false
    }

    private func liveDisplayText(from raw: String) -> String {
        var s = raw
        if s.hasPrefix("[\"") { s = String(s.dropFirst(2)) }
        if s.hasSuffix("\"]") { s = String(s.dropLast(2)) }
        s = s.replacingOccurrences(of: "\", \"", with: "\n\n")
        return s.trimmingCharacters(in: .whitespacesAndNewlines)
    }

    // MARK: - RL Feedback

    func rateBubble(_ message: Message, rating: Int) async {
        guard message.role == .assistant else { return }
        let newRating = bubbleRatings[message.id] == rating ? 0 : rating  // toggle off if same
        if newRating == 0 {
            bubbleRatings.removeValue(forKey: message.id)
        } else {
            bubbleRatings[message.id] = newRating
        }
        let serverID = (message.serverID ?? message.id).uuidString
        await repository.submitFeedback(
            messageID: serverID,
            messageContent: message.text,
            rating: newRating == 0 ? (rating == 1 ? -1 : 1) : newRating,
            correction: nil,
            trigger: "thumbs"
        )
    }

    func regenerateLast() async {
        guard !isSending else { return }
        isSending = true

        // Remove all trailing assistant bubbles
        while let last = messages.last, last.role == .assistant {
            messages.removeLast()
        }

        let indicator = Message(role: .typing, text: "")
        messages.append(indicator)

        do {
            let result = try await repository.regenerate()
            messages.removeAll { $0.id == indicator.id }

            if !result.bubbles.isEmpty {
                try await Task.sleep(nanoseconds: thinkingNanoseconds())
            }

            for (i, bubble) in result.bubbles.enumerated() {
                let typingMsg = Message(role: .typing, text: "")
                messages.append(typingMsg)
                try await Task.sleep(nanoseconds: typingNanoseconds(for: bubble.text))
                messages.removeAll { $0.id == typingMsg.id }
                withAnimation(.spring(response: 0.32, dampingFraction: 0.78)) {
                    messages.append(bubble)
                }
                if i < result.bubbles.count - 1 {
                    try await Task.sleep(nanoseconds: Self.betweenBubblesNs)
                }
            }
        } catch {
            messages.removeAll { $0.id == indicator.id }
            errorMessage = error.localizedDescription
        }

        isSending = false
    }

    func submitCorrection(_ correction: String) async {
        guard let target = correctionTarget else { return }
        let trimmed = correction.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !trimmed.isEmpty else { correctionTarget = nil; return }

        bubbleRatings[target.id] = -1
        let serverID = (target.serverID ?? target.id).uuidString
        await repository.submitFeedback(
            messageID: serverID,
            messageContent: target.text,
            rating: -1,
            correction: trimmed,
            trigger: "correction"
        )
        correctionTarget = nil
    }

    // MARK: - Memory proposals

    func confirmProposal(_ proposal: MemoryProposalDTO) async {
        await respondToProposal(proposal, action: "confirm")
    }

    func rejectProposal(_ proposal: MemoryProposalDTO) async {
        await respondToProposal(proposal, action: "reject")
    }

    private func respondToProposal(_ proposal: MemoryProposalDTO, action: String) async {
        struct Ack: Decodable {
            let id: String?
            let status: String?
        }
        struct Empty: Encodable {}
        _ = try? await APIClient().post(
            "/memory/items/\(proposal.id)/\(action)",
            query: ["user_id": APIConfig.userID],
            body: Empty(),
            as: Ack.self
        )
        pendingProposals.removeAll { $0.id == proposal.id }
    }

    func dismissProposals() {
        pendingProposals = []
    }

    func fetchPendingProactive() async {
        guard !isLoading, !isSending else { return }
        do {
            let groups = try await repository.fetchPending()
            guard !groups.isEmpty else { return }

            try await Task.sleep(nanoseconds: 2_000_000_000)

            for (gi, bubbles) in groups.enumerated() {
                if gi > 0 {
                    try await Task.sleep(nanoseconds: 1_400_000_000)
                }
                if !bubbles.isEmpty {
                    try await Task.sleep(nanoseconds: thinkingNanoseconds())
                }
                for (i, bubble) in bubbles.enumerated() {
                    let indicator = Message(role: .typing, text: "")
                    messages.append(indicator)
                    try await Task.sleep(nanoseconds: typingNanoseconds(for: bubble.text))
                    messages.removeAll { $0.id == indicator.id }
                    withAnimation(.spring(response: 0.32, dampingFraction: 0.78)) {
                        messages.append(bubble)
                    }
                    if i < bubbles.count - 1 {
                        try await Task.sleep(nanoseconds: Self.betweenBubblesNs)
                    }
                }
            }
        } catch {
            // Silently ignore — proactive polling is best-effort
        }
    }

    private static let betweenBubblesNs: UInt64 = 650_000_000

    private func typingNanoseconds(for text: String) -> UInt64 {
        let ms = (Double(text.count) * 58.0).clamped(to: 1_200...4_500)
        return UInt64(ms * 1_000_000)
    }

    private func thinkingNanoseconds() -> UInt64 {
        let ms = Double.random(in: 1_000...1_800)
        return UInt64(ms * 1_000_000)
    }
}

private extension Double {
    func clamped(to range: ClosedRange<Double>) -> Double {
        min(max(self, range.lowerBound), range.upperBound)
    }
}
