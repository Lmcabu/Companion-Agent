import SwiftUI

struct TypingIndicatorView: View {
    @AppStorage(ThemeOption.storageKey) private var themeRaw = ThemeOption.blush.rawValue
    private var theme: ThemeOption { ThemeOption(rawValue: themeRaw) ?? .blush }

    @State private var animating = false

    var body: some View {
        HStack(spacing: 5) {
            ForEach(0..<3, id: \.self) { i in
                Circle()
                    .fill(theme.textMid.opacity(0.75))
                    .frame(width: 7, height: 7)
                    .offset(y: animating ? -5 : 0)
                    .animation(
                        .easeInOut(duration: 0.42)
                            .repeatForever()
                            .delay(Double(i) * 0.14),
                        value: animating
                    )
            }
        }
        .padding(.horizontal, 14)
        .padding(.vertical, 14)
        .background(theme.cardBg)
        .overlay(
            BubbleShape(isUser: false, radius: 18)
                .stroke(theme.border, lineWidth: 1)
        )
        .clipShape(BubbleShape(isUser: false, radius: 18))
        .frame(maxWidth: .infinity, alignment: .leading)
        .onAppear { animating = true }
    }
}

#Preview {
    TypingIndicatorView()
        .padding()
        .background(ThemeOption.blush.bg)
}
