import Foundation
import Observation

@Observable
final class ReflectionSessionViewModel {
    private(set) var session: ReflectionSession?
    private(set) var isLoading = false
    private(set) var isSending = false
    var inputText = ""
    var errorMessage: String?

    // Set when the AI is ready to present a hypothesis
    private(set) var pendingHypothesis: ReflectionHypothesis?

    private let repo = ReflectionRepository()

    func startSession(journey: ReflectionJourneyType) async {
        isLoading = true
        defer { isLoading = false }
        do {
            session = try await repo.createSession(journeyType: journey)
        } catch {
            errorMessage = error.localizedDescription
        }
    }

    func sendAnswer() async {
        let text = inputText.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !text.isEmpty, !isSending, let sid = session?.id else { return }

        isSending = true
        inputText = ""
        session?.messages.append(ReflectionMessage(role: "user", content: text))
        defer { isSending = false }

        do {
            let turn = try await repo.sendMessage(sessionId: sid, content: text)
            if turn.isReadyForHypothesis, let hyp = turn.hypothesis?.toHypothesis() {
                pendingHypothesis = hyp
            } else if let q = turn.question {
                session?.messages.append(ReflectionMessage(role: "assistant", content: q))
            }
        } catch {
            errorMessage = error.localizedDescription
        }
    }

    func pause() async {
        guard let sid = session?.id else { return }
        try? await repo.pause(sessionId: sid)
        session?.status = "paused"
    }

    func stop() async {
        guard let sid = session?.id else { return }
        try? await repo.stop(sessionId: sid)
        session?.status = "stopped"
    }

    func confirmHypothesis() async {
        guard let sid = session?.id, let hyp = pendingHypothesis else { return }
        do {
            let confirmed = try await repo.confirmHypothesis(sessionId: sid, hypothesisId: hyp.id)
            session?.hypotheses.append(confirmed)
            session?.status = "completed"
            pendingHypothesis = nil
        } catch {
            errorMessage = error.localizedDescription
        }
    }

    func rejectHypothesis() async {
        guard let sid = session?.id, let hyp = pendingHypothesis else { return }
        do {
            _ = try await repo.rejectHypothesis(sessionId: sid, hypothesisId: hyp.id)
            pendingHypothesis = nil
            // Return to Q&A — user can continue exploring
            session?.messages.append(ReflectionMessage(
                role: "assistant",
                content: "好的，这个想法可能不够准确。你还想继续探索吗？"
            ))
        } catch {
            errorMessage = error.localizedDescription
        }
    }
}

private extension ReflectionHypothesisDTO {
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
