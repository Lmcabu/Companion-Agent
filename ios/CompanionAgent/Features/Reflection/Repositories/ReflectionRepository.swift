import Foundation

final class ReflectionRepository {
    private let client = APIClient()

    func createSession(journeyType: ReflectionJourneyType) async throws -> ReflectionSession {
        let dto: ReflectionSessionDTO = try await client.post(
            "/reflection/sessions",
            body: ReflectionSessionCreateBody(userId: APIConfig.userID, journeyType: journeyType.rawValue),
            as: ReflectionSessionDTO.self
        )
        return dto.toSession()
    }

    func sendMessage(sessionId: String, content: String) async throws -> ReflectionTurnDTO {
        try await client.post(
            "/reflection/sessions/\(sessionId)/messages",
            body: ReflectionMessageBody(userId: APIConfig.userID, content: content),
            as: ReflectionTurnDTO.self
        )
    }

    func pause(sessionId: String) async throws {
        struct Empty: Encodable {}
        let _: EmptyResponse = try await client.post(
            "/reflection/sessions/\(sessionId)/pause",
            body: Empty(),
            as: EmptyResponse.self
        )
    }

    func stop(sessionId: String) async throws {
        struct Empty: Encodable {}
        let _: EmptyResponse = try await client.post(
            "/reflection/sessions/\(sessionId)/stop",
            body: Empty(),
            as: EmptyResponse.self
        )
    }

    func confirmHypothesis(sessionId: String, hypothesisId: String) async throws -> ReflectionHypothesis {
        let dto: ReflectionHypothesisDTO = try await client.post(
            "/reflection/sessions/\(sessionId)/hypotheses/\(hypothesisId)/confirm",
            body: HypothesisRespondBody(userId: APIConfig.userID),
            as: ReflectionHypothesisDTO.self
        )
        return dto.toHypothesis()
    }

    func rejectHypothesis(sessionId: String, hypothesisId: String) async throws -> ReflectionHypothesis {
        let dto: ReflectionHypothesisDTO = try await client.post(
            "/reflection/sessions/\(sessionId)/hypotheses/\(hypothesisId)/reject",
            body: HypothesisRespondBody(userId: APIConfig.userID),
            as: ReflectionHypothesisDTO.self
        )
        return dto.toHypothesis()
    }

    func loadInsights() async throws -> [ReflectionHypothesis] {
        let dto: InsightListDTO = try await client.get(
            "/reflection/insights",
            query: ["user_id": APIConfig.userID],
            as: InsightListDTO.self
        )
        return dto.insights.map { $0.toHypothesis() }
    }

    func deleteInsight(id: String) async throws {
        try await client.delete(
            "/reflection/insights/\(id)",
            query: ["user_id": APIConfig.userID]
        )
    }
}

// MARK: - Request bodies

private struct ReflectionSessionCreateBody: Encodable {
    let userId: String
    let journeyType: String
    enum CodingKeys: String, CodingKey {
        case userId = "user_id"
        case journeyType = "journey_type"
    }
}

private struct ReflectionMessageBody: Encodable {
    let userId: String
    let content: String
    enum CodingKeys: String, CodingKey {
        case userId = "user_id"
        case content
    }
}

private struct HypothesisRespondBody: Encodable {
    let userId: String
    enum CodingKeys: String, CodingKey { case userId = "user_id" }
}

private struct EmptyResponse: Decodable {}

// MARK: - Response DTOs

struct ReflectionSessionDTO: Decodable {
    let id: String
    let journeyType: String
    let status: String
    let messages: [ReflectionMessageDTO]
    let hypotheses: [ReflectionHypothesisDTO]
    let openingQuestion: String

    enum CodingKeys: String, CodingKey {
        case id
        case journeyType = "journey_type"
        case status, messages, hypotheses
        case openingQuestion = "opening_question"
    }

    func toSession() -> ReflectionSession {
        ReflectionSession(
            id: id,
            journeyType: journeyType,
            status: status,
            messages: messages.map { ReflectionMessage(role: $0.role, content: $0.content) },
            hypotheses: hypotheses.map { $0.toHypothesis() },
            openingQuestion: openingQuestion
        )
    }
}

struct ReflectionMessageDTO: Decodable {
    let role: String
    let content: String
}

struct ReflectionHypothesisDTO: Decodable {
    let id: String
    let statement: String
    let evidence: [String]
    let counterEvidence: [String]
    let alternativeExplanations: [String]
    let confidence: String
    let userResponse: String

    enum CodingKeys: String, CodingKey {
        case id, statement, evidence, confidence
        case counterEvidence = "counter_evidence"
        case alternativeExplanations = "alternative_explanations"
        case userResponse = "user_response"
    }

    func toHypothesis() -> ReflectionHypothesis {
        ReflectionHypothesis(
            id: id,
            statement: statement,
            evidence: evidence,
            counterEvidence: counterEvidence,
            alternativeExplanations: alternativeExplanations,
            confidence: confidence,
            userResponse: userResponse
        )
    }
}

struct ReflectionTurnDTO: Decodable {
    let question: String?
    let hypothesis: ReflectionHypothesisDTO?
    let isReadyForHypothesis: Bool

    enum CodingKeys: String, CodingKey {
        case question, hypothesis
        case isReadyForHypothesis = "is_ready_for_hypothesis"
    }
}

private struct InsightListDTO: Decodable {
    let insights: [ReflectionHypothesisDTO]
}
