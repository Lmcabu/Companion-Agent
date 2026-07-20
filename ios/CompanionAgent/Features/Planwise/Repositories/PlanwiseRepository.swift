import Foundation

final class PlanwiseRepository {
    private let client = APIClient()

    // MARK: - Directions

    func listDirections() async throws -> [PlanwiseDirection] {
        let dto: DirectionListDTO = try await client.get(
            "/planwise/directions",
            query: ["user_id": APIConfig.userID],
            as: DirectionListDTO.self
        )
        return dto.directions.map { $0.toModel() }
    }

    func createDirection(direction: String, meaning: String?) async throws -> PlanwiseDirection {
        let dto: DirectionDTO = try await client.post(
            "/planwise/directions",
            body: DirectionCreateBody(userId: APIConfig.userID, direction: direction, userDefinedMeaning: meaning),
            as: DirectionDTO.self
        )
        return dto.toModel()
    }

    func updateDirection(id: String, status: String) async throws -> PlanwiseDirection {
        let dto: DirectionDTO = try await client.patch(
            "/planwise/directions/\(id)",
            query: ["user_id": APIConfig.userID],
            body: DirectionUpdateBody(status: status),
            as: DirectionDTO.self
        )
        return dto.toModel()
    }

    func deleteDirection(id: String) async throws {
        try await client.delete("/planwise/directions/\(id)", query: ["user_id": APIConfig.userID])
    }

    // MARK: - Experiments

    func listExperiments(directionId: String) async throws -> [PlanwiseExperiment] {
        let dtos: [ExperimentDTO] = try await client.get(
            "/planwise/directions/\(directionId)/experiments",
            query: [:],
            as: [ExperimentDTO].self
        )
        return dtos.map { $0.toModel() }
    }

    func createExperiment(directionId: String, description: String) async throws -> PlanwiseExperiment {
        let dto: ExperimentDTO = try await client.post(
            "/planwise/directions/\(directionId)/experiments",
            body: ExperimentCreateBody(userId: APIConfig.userID, description: description),
            as: ExperimentDTO.self
        )
        return dto.toModel()
    }

    func updateExperiment(id: String, status: String?, reflection: String?) async throws -> PlanwiseExperiment {
        let dto: ExperimentDTO = try await client.patch(
            "/planwise/experiments/\(id)",
            query: ["user_id": APIConfig.userID],
            body: ExperimentUpdateBody(status: status, reflection: reflection),
            as: ExperimentDTO.self
        )
        return dto.toModel()
    }

    // MARK: - Suggestions

    func getSuggestions(directionId: String) async throws -> [PlanwiseSuggestion] {
        let dto: SuggestDTO = try await client.post(
            "/planwise/suggest",
            body: SuggestBody(userId: APIConfig.userID, directionId: directionId),
            as: SuggestDTO.self
        )
        return dto.suggestions.map { PlanwiseSuggestion(description: $0.description, optional: $0.optional) }
    }
}

// MARK: - DTOs

private struct DirectionListDTO: Decodable {
    let directions: [DirectionDTO]
}

private struct DirectionDTO: Decodable {
    let id: String
    let direction: String
    let userDefinedMeaning: String?
    let status: String
    let createdAt: Date
    enum CodingKeys: String, CodingKey {
        case id, direction, status
        case userDefinedMeaning = "user_defined_meaning"
        case createdAt = "created_at"
    }
    func toModel() -> PlanwiseDirection {
        PlanwiseDirection(id: id, direction: direction, userDefinedMeaning: userDefinedMeaning,
                          status: status, createdAt: createdAt)
    }
}

private struct ExperimentDTO: Decodable {
    let id: String
    let directionId: String
    let description: String
    let optional: Bool
    let status: String
    let reflection: String?
    let createdAt: Date
    enum CodingKeys: String, CodingKey {
        case id, description, optional, status, reflection
        case directionId = "direction_id"
        case createdAt = "created_at"
    }
    func toModel() -> PlanwiseExperiment {
        PlanwiseExperiment(id: id, directionId: directionId, description: description,
                           optional: optional, status: status, reflection: reflection, createdAt: createdAt)
    }
}

private struct SuggestDTO: Decodable {
    let suggestions: [SuggestionItemDTO]
    struct SuggestionItemDTO: Decodable {
        let description: String
        let optional: Bool
    }
}

private struct DirectionCreateBody: Encodable {
    let userId: String
    let direction: String
    let userDefinedMeaning: String?
    enum CodingKeys: String, CodingKey {
        case userId = "user_id"
        case direction
        case userDefinedMeaning = "user_defined_meaning"
    }
}

private struct DirectionUpdateBody: Encodable {
    let status: String
}

private struct ExperimentCreateBody: Encodable {
    let userId: String
    let description: String
    enum CodingKeys: String, CodingKey {
        case userId = "user_id"
        case description
    }
}

private struct ExperimentUpdateBody: Encodable {
    let status: String?
    let reflection: String?
}

private struct SuggestBody: Encodable {
    let userId: String
    let directionId: String
    enum CodingKeys: String, CodingKey {
        case userId = "user_id"
        case directionId = "direction_id"
    }
}
