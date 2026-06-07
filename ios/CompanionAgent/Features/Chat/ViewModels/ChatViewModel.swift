import Foundation
import Observation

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
        let savedText = text
        inputText = ""

        let pendingUser = Message(role: .user, text: savedText)
        messages.append(pendingUser)

        do {
            _ = try await repository.send(savedText)
            messages = try await repository.loadMessages()
        } catch {
            messages.removeAll { $0.id == pendingUser.id }
            errorMessage = error.localizedDescription
            inputText = savedText
        }

        isSending = false
    }
}
