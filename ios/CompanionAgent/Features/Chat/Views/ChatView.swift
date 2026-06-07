import SwiftUI

struct ChatView: View {
    @AppStorage("use_mock_chat") private var useMockChat = false

    var body: some View {
        ChatViewContent()
            .id(useMockChat)
    }
}

private struct ChatViewContent: View {
    @State private var viewModel = ChatViewModel()

    var body: some View {
        NavigationStack {
            VStack(spacing: 0) {
                messageList
                inputBar
            }
            .navigationTitle("聊天")
            .navigationBarTitleDisplayMode(.inline)
            .task {
                if viewModel.messages.isEmpty {
                    await viewModel.loadMessages()
                }
            }
        }
    }

    private var messageList: some View {
        ScrollViewReader { proxy in
            ScrollView {
                LazyVStack(spacing: AppTheme.messageSpacing) {
                    if viewModel.isLoading && viewModel.messages.isEmpty {
                        ProgressView("加载中…")
                            .frame(maxWidth: .infinity)
                            .padding(.top, 40)
                    } else if !viewModel.isLoading && viewModel.messages.isEmpty {
                        emptyState
                    }

                    ForEach(viewModel.messages) { message in
                        MessageBubbleView(message: message)
                            .id(message.id)
                    }

                    if viewModel.isSending {
                        typingIndicator
                            .id("typing")
                    }
                }
                .padding(AppTheme.screenPadding)
            }
            .onChange(of: viewModel.messages.count) { _, _ in
                if let lastID = viewModel.messages.last?.id {
                    withAnimation {
                        proxy.scrollTo(lastID, anchor: .bottom)
                    }
                }
            }
            .onChange(of: viewModel.isSending) { _, sending in
                if sending {
                    withAnimation {
                        proxy.scrollTo("typing", anchor: .bottom)
                    }
                }
            }
        }
    }

    private var emptyState: some View {
        VStack(spacing: 12) {
            Image(systemName: "bubble.left.and.bubble.right")
                .font(.system(size: 40))
                .foregroundStyle(.tertiary)
            Text("说点什么吧，我在这里。")
                .font(.subheadline)
                .foregroundStyle(.secondary)
        }
        .frame(maxWidth: .infinity)
        .padding(.top, 80)
    }

    private var typingIndicator: some View {
        HStack {
            HStack(spacing: 4) {
                ForEach(0..<3, id: \.self) { i in
                    TypingDot(delay: Double(i) * 0.2)
                }
            }
            .padding(.horizontal, AppTheme.bubbleHorizontalPadding)
            .padding(.vertical, AppTheme.bubbleVerticalPadding)
            .background(AppTheme.assistantBubbleColor)
            .clipShape(RoundedRectangle(cornerRadius: AppTheme.bubbleCornerRadius))

            Spacer(minLength: 48)
        }
    }

    private var inputBar: some View {
        VStack(spacing: 8) {
            if let errorMessage = viewModel.errorMessage {
                HStack {
                    Text(errorMessage)
                        .font(.caption)
                        .foregroundStyle(.red)
                        .frame(maxWidth: .infinity, alignment: .leading)
                    Button {
                        viewModel.clearError()
                    } label: {
                        Image(systemName: "xmark.circle.fill")
                            .foregroundStyle(.secondary)
                    }
                }
                .padding(.horizontal, AppTheme.screenPadding)
            }

            HStack(spacing: 12) {
                TextField("说点什么…", text: $viewModel.inputText, axis: .vertical)
                    .lineLimit(1 ... 5)
                    .textFieldStyle(.roundedBorder)
                    .disabled(viewModel.isSending)

                Button {
                    Task { await viewModel.sendMessage() }
                } label: {
                    if viewModel.isSending {
                        ProgressView()
                            .frame(width: 28, height: 28)
                    } else {
                        Image(systemName: "arrow.up.circle.fill")
                            .font(.system(size: 28))
                    }
                }
                .disabled(
                    viewModel.isSending
                        || viewModel.inputText.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty
                )
            }
            .padding(.horizontal, AppTheme.screenPadding)
            .padding(.vertical, 10)
            .background(.bar)
        }
    }
}

private struct TypingDot: View {
    let delay: Double
    @State private var scale: CGFloat = 0.5

    var body: some View {
        Circle()
            .fill(Color.secondary.opacity(0.5))
            .frame(width: 8, height: 8)
            .scaleEffect(scale)
            .onAppear {
                withAnimation(
                    .easeInOut(duration: 0.5)
                    .repeatForever()
                    .delay(delay)
                ) {
                    scale = 1.0
                }
            }
    }
}

#Preview {
    ChatViewContent()
}
