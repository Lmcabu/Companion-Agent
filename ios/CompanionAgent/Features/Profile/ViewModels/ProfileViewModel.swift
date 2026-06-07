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
            preferredAddress      = map["profile.preferred_address"]      ?? ""
            languagePreference    = map["profile.preferred_language"]     ?? ""
            defaultStyle          = map["agent.default_style"]            ?? ""
            responseLengthDefault = map["agent.response_length_default"]  ?? ""
            emotionalPrimaryNeed  = map["emotional_support.primary_need"] ?? ""
            codingStyle           = map["coding.default_teaching_style"]  ?? ""
        } catch {
            errorMessage = error.localizedDescription
        }
    }

    func save() async {
        guard !isSaving else { return }
        isSaving = true
        errorMessage = nil
        defer { isSaving = false }

        let updates: [(String, String)] = [
            ("profile.preferred_address",      preferredAddress),
            ("profile.preferred_language",     languagePreference),
            ("agent.default_style",            defaultStyle),
            ("agent.response_length_default",  responseLengthDefault),
            ("emotional_support.primary_need", emotionalPrimaryNeed),
            ("coding.default_teaching_style",  codingStyle),
        ]

        do {
            for (key, value) in updates {
                let trimmed = value.trimmingCharacters(in: .whitespacesAndNewlines)
                guard !trimmed.isEmpty else { continue }
                _ = try await client.post(
                    "/memory",
                    body: MemoryUpsertRequest(userId: APIConfig.userID, memoryKey: key, memoryValue: trimmed),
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
