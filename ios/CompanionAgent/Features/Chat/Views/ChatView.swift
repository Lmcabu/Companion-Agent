import Combine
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
                await viewModel.fetchPendingProactive()
            }
            .onReceive(NotificationCenter.default.publisher(for: UIApplication.willEnterForegroundNotification)) { _ in
                Task { await viewModel.fetchPendingProactive() }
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
                    }

                    ForEach(viewModel.messages) { message in
                        if message.role == .typing {
                            TypingIndicatorView()
                                .id(message.id)
                                .transition(.opacity.combined(with: .scale(scale: 0.9, anchor: .leading)))
                        } else {
                            MessageBubbleView(message: message)
                                .id(message.id)
                                .transition(.asymmetric(
                                    insertion: .scale(
                                        scale: 0.88,
                                        anchor: message.role == .user ? .bottomTrailing : .bottomLeading
                                    ).combined(with: .opacity),
                                    removal: .opacity
                                ))
                        }
                    }
                }
                .padding(AppTheme.screenPadding)
            }
            .onChange(of: viewModel.messages) { _, newMessages in
                if let lastID = newMessages.last?.id {
                    withAnimation {
                        proxy.scrollTo(lastID, anchor: .bottom)
                    }
                }
            }
        }
    }

    private var inputBar: some View {
        VStack(spacing: 8) {
            if let errorMessage = viewModel.errorMessage {
                Text(errorMessage)
                    .font(.caption)
                    .foregroundStyle(.red)
                    .frame(maxWidth: .infinity, alignment: .leading)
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

#Preview {
    ChatViewContent()
}
