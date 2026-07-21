import Foundation

struct PlanwiseDirection: Identifiable, Hashable {
    let id: String
    let direction: String
    let userDefinedMeaning: String?
    var status: String
    let createdAt: Date
}

struct PlanwiseExperiment: Identifiable {
    let id: String
    let directionId: String
    let description: String
    let optional: Bool
    var status: String
    var reflection: String?
    let createdAt: Date
}

struct PlanwiseSuggestion {
    let description: String
    let optional: Bool
}
