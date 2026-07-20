import Foundation
import Observation

@Observable
final class PlanwiseViewModel {
    private(set) var directions: [PlanwiseDirection] = []
    private(set) var isLoading = false
    var errorMessage: String?

    private let repo = PlanwiseRepository()

    func load() async {
        isLoading = true
        defer { isLoading = false }
        do {
            directions = try await repo.listDirections()
        } catch {
            errorMessage = error.localizedDescription
        }
    }

    func createDirection(direction: String, meaning: String?) async {
        do {
            let d = try await repo.createDirection(direction: direction, meaning: meaning?.isEmpty == true ? nil : meaning)
            directions.insert(d, at: 0)
        } catch {
            errorMessage = error.localizedDescription
        }
    }

    func archive(_ direction: PlanwiseDirection) async {
        do {
            let updated = try await repo.updateDirection(id: direction.id, status: "archived")
            if let idx = directions.firstIndex(where: { $0.id == direction.id }) {
                directions[idx] = updated
            }
        } catch {
            errorMessage = error.localizedDescription
        }
    }

    func delete(_ direction: PlanwiseDirection) async {
        do {
            try await repo.deleteDirection(id: direction.id)
            directions.removeAll { $0.id == direction.id }
        } catch {
            errorMessage = error.localizedDescription
        }
    }
}

@Observable
final class DirectionDetailViewModel {
    let direction: PlanwiseDirection
    private(set) var experiments: [PlanwiseExperiment] = []
    private(set) var suggestions: [PlanwiseSuggestion] = []
    private(set) var isLoading = false
    private(set) var isSuggesting = false
    var errorMessage: String?

    private let repo = PlanwiseRepository()

    init(direction: PlanwiseDirection) {
        self.direction = direction
    }

    func load() async {
        isLoading = true
        defer { isLoading = false }
        do {
            experiments = try await repo.listExperiments(directionId: direction.id)
        } catch {
            errorMessage = error.localizedDescription
        }
    }

    func loadSuggestions() async {
        isSuggesting = true
        defer { isSuggesting = false }
        do {
            suggestions = try await repo.getSuggestions(directionId: direction.id)
        } catch {
            errorMessage = error.localizedDescription
        }
    }

    func addExperiment(description: String) async {
        do {
            let e = try await repo.createExperiment(directionId: direction.id, description: description)
            experiments.append(e)
        } catch {
            errorMessage = error.localizedDescription
        }
    }

    func markDone(_ experiment: PlanwiseExperiment, reflection: String?) async {
        do {
            let updated = try await repo.updateExperiment(id: experiment.id, status: "done", reflection: reflection)
            if let idx = experiments.firstIndex(where: { $0.id == experiment.id }) {
                experiments[idx] = updated
            }
        } catch {
            errorMessage = error.localizedDescription
        }
    }

    func skip(_ experiment: PlanwiseExperiment) async {
        do {
            let updated = try await repo.updateExperiment(id: experiment.id, status: "skipped", reflection: nil)
            if let idx = experiments.firstIndex(where: { $0.id == experiment.id }) {
                experiments[idx] = updated
            }
        } catch {
            errorMessage = error.localizedDescription
        }
    }
}
