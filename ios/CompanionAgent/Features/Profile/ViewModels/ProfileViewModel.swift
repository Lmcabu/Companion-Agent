import Foundation
import Observation

@Observable
final class ProfileViewModel {

    // MARK: - Editable fields (map to memory keys)

    // 称呼与身份
    var preferredAddress: String = ""
    var languagePreference: String = ""

    // AI 风格
    var defaultStyle: String = ""
    var responseLengthDefault: String = ""

    // 情感支持
    var emotionalPrimaryNeed: String = ""

    // 编程助手
    var codingStyle: String = ""

    // MARK: - State

    private(set) var isLoading = false
    private(set) var isSaving = false
    var savedConfirmation = false
    var errorMessage: String?

    private let client = APIClient()

    // MARK: - Key mapping

    private let keyFields: [(key: String, path: WritableKeyPath<ProfileViewModel, String>)] = [
        ("profile.preferred_address",       \.preferredAddress),
        ("profile.preferred_language",      \.languagePreference),
        ("agent.default_style",             \.defaultStyle),
        ("agent.response_length_default",   \.responseLengthDefault),
        ("emotional_support.primary_need",  \.emotionalPrimaryNeed),
        ("coding.default_teaching_style",   \.codingStyle),
    ]

    // MARK: - API

    func load() async {
        isLoading = true
        errorMessage = nil
        defer { isLoading = false }

        do {
            let response = try await client.get(
                "/memory",
                query: ["user_id": APIConfig.userID],
                as: MemoryListDTO.self
            )
            let map = Dictionary(uniqueKeysWithValues: response.memories.map { ($0.memoryKey, $0.memoryValue) })
            for (key, path) in keyFields {
                self[keyPath: path] = map[key] ?? ""
            }
        } catch {
            errorMessage = error.localizedDescription
        }
    }

    func save() async {
        guard !isSaving else { return }
        isSaving = true
        errorMessage = nil
        defer { isSaving = false }

        do {
            for (key, path) in keyFields {
                let value = self[keyPath: path].trimmingCharacters(in: .whitespacesAndNewlines)
                guard !value.isEmpty else { continue }
                _ = try await client.post(
                    "/memory",
                    body: MemoryUpsertRequest(userId: APIConfig.userID, memoryKey: key, memoryValue: value),
                    as: MemoryDTO.self
                )
            }
            savedConfirmation = true
            Task {
                try? await Task.sleep(nanoseconds: 2_000_000_000)
                savedConfirmation = false
            }
        } catch {
            errorMessage = error.localizedDescription
        }
    }
}
