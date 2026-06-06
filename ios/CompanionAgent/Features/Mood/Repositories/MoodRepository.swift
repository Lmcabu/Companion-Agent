import Foundation

protocol MoodRepository {
    func loadLatest() async throws -> MoodEntry?
    func saveEntry(
        moodScore: Int,
        anxietySource: AnxietySource,
        desiredSupport: DesiredSupport,
        note: String
    ) async throws -> MoodEntry
}

final class APIMoodRepository: MoodRepository {
    private let client = APIClient()

    func loadLatest() async throws -> MoodEntry? {
        do {
            let response: MoodLogDTO = try await client.get(
                "/mood/latest",
                query: ["user_id": APIConfig.userID],
                as: MoodLogDTO.self
            )
            return response.toEntry()
        } catch let error as APIError {
            if case .serverError(let code, _) = error, code == 404 {
                return nil
            }
            throw error
        }
    }

    func saveEntry(
        moodScore: Int,
        anxietySource: AnxietySource,
        desiredSupport: DesiredSupport,
        note: String
    ) async throws -> MoodEntry {
        let trimmedNote = note.trimmingCharacters(in: .whitespacesAndNewlines)
        let response: MoodLogDTO = try await client.post(
            "/mood",
            body: MoodLogRequestBody(
                userId: APIConfig.userID,
                moodScore: moodScore,
                anxietySource: anxietySource.rawValue,
                desiredSupport: desiredSupport.rawValue,
                note: trimmedNote.isEmpty ? nil : trimmedNote
            ),
            as: MoodLogDTO.self
        )
        return response.toEntry()
    }
}

final class LocalMoodRepository: MoodRepository {
    func loadLatest() async throws -> MoodEntry? {
        MoodStorage.load().first
    }

    func saveEntry(
        moodScore: Int,
        anxietySource: AnxietySource,
        desiredSupport: DesiredSupport,
        note: String
    ) async throws -> MoodEntry {
        let entry = MoodEntry(
            moodScore: moodScore,
            anxietySource: anxietySource,
            desiredSupport: desiredSupport,
            note: note
        )
        MoodStorage.append(entry)
        return entry
    }
}

enum MoodRepositoryProvider {
    private static let useLocalKey = "use_local_mood"

    static func make() -> MoodRepository {
        if UserDefaults.standard.bool(forKey: useLocalKey) {
            return LocalMoodRepository()
        }
        return APIMoodRepository()
    }
}
