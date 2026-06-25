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

        // 1. Show user message immediately (optimistic)
        let pendingUser = Message(role: .user, text: text)
        messages.append(pendingUser)

        // 2. Show typing indicator while waiting for API response
        let waitIndicator = Message(role: .typing, text: "")
        messages.append(waitIndicator)

        do {
            let bubbles = try await repository.send(text)
            messages.removeAll { $0.id == waitIndicator.id }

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
        } catch {
            messages.removeAll { $0.id == pendingUser.id }
            messages.removeAll { $0.role == .typing }
            errorMessage = error.localizedDescription
            inputText = text
        }

        isSending = false
    }

    func fetchPendingProactive() async {
        guard !isLoading, !isSending else { return }
        do {
            let groups = try await repository.fetchPending()
            guard !groups.isEmpty else { return }

            // Brief pause before the first message — feels like they just sent it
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
