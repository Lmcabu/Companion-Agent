import Foundation
import Observation

@Observable
final class MoodTimelineViewModel {
    private(set) var entries: [MoodEntry] = []
    private(set) var isLoading = false
    var errorMessage: String?

    private let client = APIClient()

    func loadHistory() async {
        isLoading = true
        defer { isLoading = false }
        do {
            let response: MoodHistoryDTO = try await client.get(
                "/mood/history",
                query: ["user_id": APIConfig.userID, "limit": "50"],
                as: MoodHistoryDTO.self
            )
            entries = response.entries.map { $0.toEntry() }
        } catch {
            errorMessage = error.localizedDescription
        }
    }

    func deleteEntry(_ entry: MoodEntry) async {
        do {
            try await client.delete(
                "/mood/\(entry.id.uuidString.lowercased())",
                query: ["user_id": APIConfig.userID]
            )
            entries.removeAll { $0.id == entry.id }
        } catch {
            errorMessage = error.localizedDescription
        }
    }
}

// MARK: - DTOs

private struct MoodHistoryDTO: Decodable {
    let entries: [MoodLogDTO]
}
