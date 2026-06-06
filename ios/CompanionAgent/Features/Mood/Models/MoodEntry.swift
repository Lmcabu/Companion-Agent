import Foundation

enum AnxietySource: String, CaseIterable, Identifiable, Codable {
    case work
    case relationship
    case future
    case body
    case other

    var id: String { rawValue }

    var label: String {
        switch self {
        case .work: return "工作"
        case .relationship: return "感情"
        case .future: return "未来"
        case .body: return "身体"
        case .other: return "其他"
        }
    }
}

enum DesiredSupport: String, CaseIterable, Identifiable, Codable {
    case comfort
    case analysis
    case sleep
    case action

    var id: String { rawValue }

    var label: String {
        switch self {
        case .comfort: return "陪伴安慰"
        case .analysis: return "帮我理清"
        case .sleep: return "哄睡放松"
        case .action: return "小步行动"
        }
    }
}

struct MoodEntry: Identifiable, Codable {
    let id: UUID
    let moodScore: Int
    let anxietySource: AnxietySource
    let desiredSupport: DesiredSupport
    let note: String
    let createdAt: Date

    init(
        id: UUID = UUID(),
        moodScore: Int,
        anxietySource: AnxietySource,
        desiredSupport: DesiredSupport,
        note: String,
        createdAt: Date = Date()
    ) {
        self.id = id
        self.moodScore = moodScore
        self.anxietySource = anxietySource
        self.desiredSupport = desiredSupport
        self.note = note
        self.createdAt = createdAt
    }

    var scoreLabel: String {
        switch moodScore {
        case 1: return "很低"
        case 2: return "偏低"
        case 3: return "一般"
        case 4: return "不错"
        case 5: return "很好"
        default: return "\(moodScore)"
        }
    }
}
