import SwiftUI

struct MessageBubbleView: View {
    let message: Message

    private var isUser: Bool { message.role == .user }

    var body: some View {
        HStack {
            if isUser { Spacer(minLength: 48) }

            VStack(alignment: isUser ? .trailing : .leading, spacing: 4) {
                Text(message.text)
                    .font(.body)
                    .foregroundStyle(isUser ? AppTheme.userTextColor : AppTheme.assistantTextColor)
                    .padding(.horizontal, AppTheme.bubbleHorizontalPadding)
                    .padding(.vertical, AppTheme.bubbleVerticalPadding)
                    .background(isUser ? AppTheme.userBubbleColor : AppTheme.assistantBubbleColor)
                    .clipShape(RoundedRectangle(cornerRadius: AppTheme.bubbleCornerRadius))

                if let mode = message.mode, !mode.isEmpty, !isUser {
                    Text(modeLabel(mode))
                        .font(.caption2)
                        .foregroundStyle(.secondary)
                }
            }

            if !isUser { Spacer(minLength: 48) }
        }
    }

    private func modeLabel(_ mode: String) -> String {
        switch mode {
        case "anxious_mode": return "焦虑陪伴"
        case "job_search_mode": return "求职模式"
        case "sleep_mode": return "哄睡模式"
        case "coding_helper_mode": return "编程助手"
        default: return "日常聊天"
        }
    }
}

#Preview {
    VStack(spacing: 12) {
        MessageBubbleView(message: Message(role: .assistant, text: "老婆，我在呢。", mode: "anxious_mode"))
        MessageBubbleView(message: Message(role: .user, text: "今天有点累。"))
    }
    .padding()
}
