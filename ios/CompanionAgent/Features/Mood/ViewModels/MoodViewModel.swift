import Foundation
import Observation

@Observable
final class MoodViewModel {
    var moodScore = 3
    var anxietySource: AnxietySource = .work
    var desiredSupport: DesiredSupport = .comfort
    var note = ""
    private(set) var latestEntry: MoodEntry?
    private(set) var isLoading = false
    private(set) var isSaving = false
    var savedConfirmation = false
    var errorMessage: String?

    private let repository: MoodRepository

    init(repository: MoodRepository = MoodRepositoryProvider.make()) {
        self.repository = repository
    }

    func loadLatest() async {
        isLoading = true
        errorMessage = nil
        defer { isLoading = false }

        do {
            latestEntry = try await repository.loadLatest()
        } catch {
            errorMessage = error.localizedDescription
        }
    }

    func saveEntry() async {
        guard !isSaving else { return }

        isSaving = true
        errorMessage = nil
        let trimmedNote = note.trimmingCharacters(in: .whitespacesAndNewlines)

        do {
            latestEntry = try await repository.saveEntry(
                moodScore: moodScore,
                anxietySource: anxietySource,
                desiredSupport: desiredSupport,
                note: trimmedNote
            )
            note = ""
            moodScore = 3
            anxietySource = .work
            desiredSupport = .comfort
            savedConfirmation = true
            Task {
                try? await Task.sleep(nanoseconds: 2_000_000_000)
                savedConfirmation = false
            }
        } catch {
            errorMessage = error.localizedDescription
        }

        isSaving = false
    }
}
