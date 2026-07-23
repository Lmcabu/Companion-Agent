import Foundation
import Observation

@Observable
final class ProfileViewModel {

    // MARK: - Editable fields (map to memory keys)

    // 称呼与身份
    var preferredAddress: String = ""       // profile.preferred_address  (primary name)
    var preferredNames: String = ""         // profile.preferred_names    (comma-separated list)
    var useDynamicName: Bool = true         // agent.use_dynamic_name     (rotate sweet nicknames)
    var languagePreference: String = ""     // profile.preferred_language

    // AI 风格
    var defaultStyle: String = ""           // agent.default_style
    var responseLengthDefault: String = ""  // agent.response_length_default

    // 情感支持
    var emotionalPrimaryNeed: String = ""   // emotional_support.primary_need

    // 编程助手
    var codingStyle: String = ""            // coding.default_teaching_style

    // MARK: - State

    private(set) var isLoading = false
    private(set) var isSaving = false
    var savedConfirmation = false
    var errorMessage: String?

    private let client = APIClient()

    // MARK: - Key mapping (String fields only)

    private let stringKeyFields: [(key: String, path: WritableKeyPath<ProfileViewModel, String>)] = [
        ("profile.preferred_address",       \.preferredAddress),
        ("profile.preferred_names",         \.preferredNames),
        ("profile.preferred_language",      \.languagePreference),
        ("agent.default_style",             \.defaultStyle),
        ("agent.response_length_default",   \.responseLengthDefault),
        ("emotional_support.primary_need",  \.emotionalPrimaryNeed),
        ("coding.default_teaching_style",   \.codingStyle),
    ]

    /// @Observable forbids `self[keyPath:] =` assignment; route writes explicitly.
    private func setStringField(_ path: WritableKeyPath<ProfileViewModel, String>, to value: String) {
        switch path {
        case \.preferredAddress: preferredAddress = value
        case \.preferredNames: preferredNames = value
        case \.languagePreference: languagePreference = value
        case \.defaultStyle: defaultStyle = value
        case \.responseLengthDefault: responseLengthDefault = value
        case \.emotionalPrimaryNeed: emotionalPrimaryNeed = value
        case \.codingStyle: codingStyle = value
        default: break
        }
    }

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
            for (key, path) in stringKeyFields {
                setStringField(path, to: map[key] ?? "")
            }
            useDynamicName = map["agent.use_dynamic_name"] != "false"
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
            for (key, path) in stringKeyFields {
                let value = self[keyPath: path].trimmingCharacters(in: .whitespacesAndNewlines)
                // Always save so users can clear a previously set field
                _ = try await client.post(
                    "/memory",
                    body: MemoryUpsertRequest(userId: APIConfig.userID, memoryKey: key, memoryValue: value),
                    as: MemoryDTO.self
                )
            }
            // Always persist the bool toggle
            _ = try await client.post(
                "/memory",
                body: MemoryUpsertRequest(
                    userId: APIConfig.userID,
                    memoryKey: "agent.use_dynamic_name",
                    memoryValue: useDynamicName ? "true" : "false"
                ),
                as: MemoryDTO.self
            )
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
