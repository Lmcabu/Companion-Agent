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
    @AppStorage(ThemeOption.storageKey) private var themeRaw = ThemeOption.blush.rawValue
    @AppStorage("companion_name") private var companionName = "Luna"

    private var theme: ThemeOption { ThemeOption(rawValue: themeRaw) ?? .blush }

    var body: some View {
        VStack(spacing: 0) {
            chatHeader
            divider
            messageList
            divider
            inputBar
        }
        .background(theme.bg.ignoresSafeArea())
        .task {
            if viewModel.messages.isEmpty {
                await viewModel.loadMessages()
            }
        }
    }

    // MARK: - Header

    private var chatHeader: some View {
        HStack(spacing: 0) {
            Color.clear.frame(width: 36)

            Spacer()

            Text(companionName)
                .font(.system(size: 16, weight: .medium, design: .serif))
                .foregroundStyle(theme.textPrimary)

            Spacer()

            Button(action: {}) {
                Image(systemName: "ellipsis")
                    .font(.system(size: 15))
                    .foregroundStyle(theme.textLight)
            }
            .frame(width: 36)
        }
        .padding(.horizontal, 16)
        .padding(.vertical, 11)
        .background(theme.bg)
    }

    private var divider: some View {
        Rectangle()
            .fill(theme.border)
            .frame(height: 0.5)
    }

    // MARK: - Messages

    private var messageList: some View {
        ScrollViewReader { proxy in
            ScrollView {
                LazyVStack(spacing: 10) {
                    if viewModel.isLoading && viewModel.messages.isEmpty {
                        ProgressView()
                            .tint(theme.primary)
                            .frame(maxWidth: .infinity)
                            .padding(.top, 48)
                    }

                    ForEach(viewModel.messages) { message in
                        MessageBubbleView(message: message)
                            .id(message.id)
                    }
                }
                .padding(.horizontal, 14)
                .padding(.vertical, 14)
            }
            .background(theme.bg)
            .onChange(of: viewModel.messages.count) { _, _ in
                if let lastID = viewModel.messages.last?.id {
                    withAnimation(.easeOut(duration: 0.2)) {
                        proxy.scrollTo(lastID, anchor: .bottom)
                    }
                }
            }
        }
    }

    // MARK: - Input bar

    private var inputBar: some View {
        VStack(spacing: 6) {
            if let err = viewModel.errorMessage {
                Text(err)
                    .font(.caption)
                    .foregroundStyle(.red)
                    .frame(maxWidth: .infinity, alignment: .leading)
                    .padding(.horizontal, 16)
                    .padding(.top, 6)
            }

            HStack(spacing: 10) {
                TextField("跟我说说…", text: $viewModel.inputText, axis: .vertical)
                    .lineLimit(1...5)
                    .font(.system(size: 14))
                    .foregroundStyle(theme.textPrimary)
                    .padding(.horizontal, 14)
                    .padding(.vertical, 9)
                    .background(theme.cardBg)
                    .overlay(
                        Capsule().stroke(theme.borderMid, lineWidth: 1)
                    )
                    .clipShape(Capsule())
                    .disabled(viewModel.isSending)

                Button {
                    Task { await viewModel.sendMessage() }
                } label: {
                    Group {
                        if viewModel.isSending {
                            ProgressView().tint(.white)
                        } else {
                            Image(systemName: "paperplane.fill")
                                .font(.system(size: 13))
                                .foregroundStyle(.white)
                                .offset(x: 1)
                        }
                    }
                    .frame(width: 35, height: 35)
                    .background(theme.primary)
                    .clipShape(Circle())
                }
                .disabled(viewModel.isSending || viewModel.inputText.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty)
            }
            .padding(.horizontal, 13)
            .padding(.vertical, 9)
            .background(theme.bg)
        }
    }
}

#Preview {
    ChatViewContent()
}
