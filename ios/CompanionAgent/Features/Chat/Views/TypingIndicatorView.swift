import SwiftUI

struct TypingIndicatorView: View {
    @State private var animating = false

    var body: some View {
        HStack(spacing: 5) {
            ForEach(0..<3, id: \.self) { i in
                Circle()
                    .fill(Color.secondary.opacity(0.55))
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
        .padding(.horizontal, AppTheme.bubbleHorizontalPadding)
        .padding(.vertical, AppTheme.bubbleVerticalPadding + 4)
        .background(AppTheme.assistantBubbleColor)
        .clipShape(RoundedRectangle(cornerRadius: AppTheme.bubbleCornerRadius))
        .frame(maxWidth: .infinity, alignment: .leading)
        .padding(.leading, 0)
        .onAppear { animating = true }
    }
}

#Preview {
    TypingIndicatorView()
        .padding()
}
