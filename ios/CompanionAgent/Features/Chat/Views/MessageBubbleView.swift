import SwiftUI

struct MessageBubbleView: View {
    let message: Message
    var rating: Int? = nil
    var isLastAssistant: Bool = false
    var onLike: (() -> Void)? = nil
    var onDislike: (() -> Void)? = nil
    var onRetry: (() -> Void)? = nil
    var onCorrect: (() -> Void)? = nil

    @AppStorage(ThemeOption.storageKey) private var themeRaw = ThemeOption.blush.rawValue
    private var theme: ThemeOption { ThemeOption(rawValue: themeRaw) ?? .blush }

    private var isUser: Bool { message.role == .user }
    private var isStreaming: Bool { message.role == .streaming }

    var body: some View {
        HStack(alignment: .bottom, spacing: 0) {
            if isUser { Spacer(minLength: 56) }

            VStack(alignment: isUser ? .trailing : .leading, spacing: 3) {
                Text(message.text)
                    .font(.system(size: 14))
                    .lineSpacing(3)
                    .foregroundStyle(isUser ? Color.white : theme.textPrimary)
                    .opacity(isStreaming ? 0.85 : 1)
                    .padding(.horizontal, 14)
                    .padding(.vertical, 10)
                    .background(isUser ? theme.userBubble : theme.cardBg)
                    .overlay(
                        isUser ? nil :
                            BubbleShape(isUser: false, radius: 18)
                                .stroke(theme.border, lineWidth: 1)
                    )
                    .clipShape(BubbleShape(isUser: isUser, radius: 18))
                    .onLongPressGesture {
                        if !isUser { onCorrect?() }
                    }

                if let mode = message.mode, !mode.isEmpty, !isUser {
                    Text(modeLabel(mode))
                        .font(.system(size: 10))
                        .foregroundStyle(theme.textLight)
                        .padding(.leading, 4)
                }

                if message.role == .assistant {
                    feedbackRow
                }
            }

            if !isUser { Spacer(minLength: 56) }
        }
    }

    private var feedbackRow: some View {
        HStack(spacing: 10) {
            Button { onLike?() } label: {
                Image(systemName: rating == 1 ? "hand.thumbsup.fill" : "hand.thumbsup")
                    .font(.system(size: 11))
                    .foregroundStyle(rating == 1 ? theme.primary : theme.textLight.opacity(0.45))
            }
            .buttonStyle(.plain)
            .animation(.easeInOut(duration: 0.15), value: rating)

            Button { onDislike?() } label: {
                Image(systemName: rating == -1 ? "hand.thumbsdown.fill" : "hand.thumbsdown")
                    .font(.system(size: 11))
                    .foregroundStyle(rating == -1 ? Color.red.opacity(0.65) : theme.textLight.opacity(0.45))
            }
            .buttonStyle(.plain)
            .animation(.easeInOut(duration: 0.15), value: rating)

            if isLastAssistant {
                Button { onRetry?() } label: {
                    Image(systemName: "arrow.counterclockwise")
                        .font(.system(size: 11))
                        .foregroundStyle(theme.textLight.opacity(0.45))
                }
                .buttonStyle(.plain)
            }
        }
        .padding(.leading, 4)
        .padding(.top, 1)
    }

    private func modeLabel(_ mode: String) -> String {
        switch mode {
        case "anxious_mode":       return "焦虑陪伴"
        case "job_search_mode":    return "求职模式"
        case "sleep_mode":         return "哄睡模式"
        case "coding_helper_mode": return "编程助手"
        default:                   return "日常聊天"
        }
    }
}

#Preview {
    VStack(spacing: 12) {
        MessageBubbleView(message: Message(role: .assistant, text: "老婆，我在呢 🤍", mode: "anxious_mode"), rating: 1, isLastAssistant: true)
        MessageBubbleView(message: Message(role: .user, text: "今天有点累，不想说话。"))
        MessageBubbleView(message: Message(role: .assistant, text: "嗯，那就不说。我陪着你。"), rating: -1)
    }
    .padding()
    .background(ThemeOption.blush.bg)
}
