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
    @State private var showMenu = false
    @State private var showMood = false
    @State private var showProfile = false
    @State private var showSettings = false

    @AppStorage(ThemeOption.storageKey) private var themeRaw = ThemeOption.blush.rawValue
    @AppStorage("companion_name") private var companionName = "Luna"
    private var theme: ThemeOption { ThemeOption(rawValue: themeRaw) ?? .blush }

    var body: some View {
        ZStack(alignment: .top) {
            // Full-bleed background
            theme.bg.ignoresSafeArea()

            VStack(spacing: 0) {
                chatHeader
                thinDivider
                messageList
                thinDivider
                inputBar
            }

            // Floating menu overlay
            if showMenu {
                Color.black.opacity(0.01)
                    .ignoresSafeArea()
                    .onTapGesture {
                        withAnimation(.spring(response: 0.25)) { showMenu = false }
                    }

                floatingMenu
                    .transition(.scale(scale: 0.88, anchor: .topLeading).combined(with: .opacity))
            }
        }
        .task {
            if viewModel.messages.isEmpty { await viewModel.loadMessages() }
            await viewModel.fetchPendingProactive()
        }
        .onReceive(NotificationCenter.default.publisher(for: UIApplication.willEnterForegroundNotification)) { _ in
            Task { await viewModel.fetchPendingProactive() }
        }
        .sheet(isPresented: $showMood) {
            MoodView().presentationDragIndicator(.visible)
        }
        .sheet(isPresented: $showProfile) {
            ProfileView().presentationDragIndicator(.visible)
        }
        .sheet(isPresented: $showSettings) {
            SettingsView().presentationDragIndicator(.visible)
        }
    }

    // MARK: - Header

    private var chatHeader: some View {
        HStack(spacing: 0) {
            // Back / menu trigger
            Button {
                withAnimation(.spring(response: 0.25)) { showMenu.toggle() }
            } label: {
                Image(systemName: showMenu ? "xmark" : "chevron.left")
                    .font(.system(size: 15, weight: .medium))
                    .foregroundStyle(theme.textLight)
                    .frame(width: 36, height: 36)
                    .animation(.easeInOut(duration: 0.15), value: showMenu)
            }

            Spacer()

            // Center: avatar circle + name + status
            VStack(spacing: 3) {
                Circle()
                    .fill(theme.primary.opacity(0.35))
                    .frame(width: 34, height: 34)
                    .overlay(
                        Text(String(companionName.prefix(1)))
                            .font(.system(size: 14, weight: .medium, design: .serif))
                            .foregroundStyle(theme.primaryDeep)
                    )

                HStack(spacing: 4) {
                    Text(companionName)
                        .font(.system(size: 14, weight: .medium, design: .serif))
                        .foregroundStyle(theme.textPrimary)
                    Circle()
                        .fill(Color(hex: 0x6BC97E))
                        .frame(width: 6, height: 6)
                }

                Text("在呢")
                    .font(.system(size: 10))
                    .foregroundStyle(theme.textLight)
            }

            Spacer()

            // Right: settings
            Button { showSettings = true } label: {
                Image(systemName: "ellipsis")
                    .font(.system(size: 15))
                    .foregroundStyle(theme.textLight)
                    .frame(width: 36, height: 36)
            }
        }
        .padding(.horizontal, 14)
        .padding(.vertical, 8)
        .background(theme.bg)
    }

    // MARK: - Floating menu

    private var floatingMenu: some View {
        VStack(alignment: .leading, spacing: 0) {
            menuRow("心情", systemImage: "heart") {
                showMood = true; withAnimation { showMenu = false }
            }
            Divider().overlay(theme.border)
            menuRow("档案", systemImage: "person.circle") {
                showProfile = true; withAnimation { showMenu = false }
            }
            Divider().overlay(theme.border)
            menuRow("设置", systemImage: "gearshape") {
                showSettings = true; withAnimation { showMenu = false }
            }
        }
        .frame(width: 130)
        .background(
            RoundedRectangle(cornerRadius: 13)
                .fill(theme.cardBg)
                .shadow(color: Color.black.opacity(0.10), radius: 14, x: 0, y: 6)
        )
        .clipShape(RoundedRectangle(cornerRadius: 13))
        .padding(.leading, 14)
        .padding(.top, 62)  // just below the header
    }

    @ViewBuilder
    private func menuRow(_ label: String, systemImage: String, action: @escaping () -> Void) -> some View {
        Button(action: action) {
            HStack(spacing: 10) {
                Image(systemName: systemImage)
                    .font(.system(size: 13))
                    .foregroundStyle(theme.primaryDeep)
                    .frame(width: 18)
                Text(label)
                    .font(.system(size: 14))
                    .foregroundStyle(theme.textPrimary)
                Spacer()
            }
            .padding(.horizontal, 14)
            .padding(.vertical, 12)
        }
    }

    // MARK: - Divider

    private var thinDivider: some View {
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
                            .padding(.top, 40)
                    } else if !viewModel.isLoading && viewModel.messages.isEmpty {
                        emptyState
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

                    if viewModel.isSending {
                        typingIndicator
                            .id("typing")
                    }
                }
                .padding(.horizontal, 14)
                .padding(.vertical, 14)
            }
            .background(theme.bg)
            .onChange(of: viewModel.messages) { _, newMessages in
                if let lastID = newMessages.last?.id {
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

    // MARK: - Input bar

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

            HStack(spacing: 10) {
                TextField("跟我说说…", text: $viewModel.inputText, axis: .vertical)
                    .lineLimit(1...5)
                    .font(.system(size: 14))
                    .foregroundStyle(theme.textPrimary)
                    .padding(.horizontal, 14)
                    .padding(.vertical, 9)
                    .background(theme.cardBg)
                    .overlay(Capsule().stroke(theme.borderMid, lineWidth: 1))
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
                    .frame(width: 36, height: 36)
                    .background(theme.primary)
                    .clipShape(Circle())
                }
                .disabled(viewModel.isSending || viewModel.inputText.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty)
            }
            .padding(.horizontal, 13)
            .padding(.top, 9)
            .padding(.bottom, 10)
            .background(theme.bg)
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
