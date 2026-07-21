import Foundation

enum ReflectionJourneyType: String, CaseIterable, Identifiable, Hashable {
    case limitingBelief = "limiting_belief"
    case patterns = "patterns"
    case outsideView = "outside_view"
    case futureSelf = "future_self"
    case avoidedQuestion = "avoided_question"

    var id: String { rawValue }

    var displayName: String {
        switch self {
        case .limitingBelief:   return "找到阻碍我的信念"
        case .patterns:         return "理解我的模式"
        case .outsideView:      return "从外面看自己"
        case .futureSelf:       return "遇见未来的自己"
        case .avoidedQuestion:  return "我可能在回避的问题"
        }
    }

    var description: String {
        switch self {
        case .limitingBelief:   return "探索可能在限制你的深层信念"
        case .patterns:         return "观察反复出现的情绪和行为模式"
        case .outsideView:      return "用旁观者的视角观察自己"
        case .futureSelf:       return "探索当前模式可能带来的未来"
        case .avoidedQuestion:  return "轻柔地触碰你可能在回避的问题"
        }
    }

    var icon: String {
        switch self {
        case .limitingBelief:   return "lock.open"
        case .patterns:         return "arrow.triangle.2.circlepath"
        case .outsideView:      return "eye"
        case .futureSelf:       return "clock.arrow.circlepath"
        case .avoidedQuestion:  return "questionmark.circle"
        }
    }
}

struct ReflectionMessage: Identifiable {
    let id = UUID()
    let role: String
    let content: String
}

struct ReflectionHypothesis: Identifiable {
    let id: String
    let statement: String
    let evidence: [String]
    let counterEvidence: [String]
    let alternativeExplanations: [String]
    let confidence: String
    var userResponse: String
}

struct ReflectionSession: Identifiable {
    let id: String
    let journeyType: String
    var status: String
    var messages: [ReflectionMessage]
    var hypotheses: [ReflectionHypothesis]
    let openingQuestion: String
}
