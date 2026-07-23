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
    @State private var showShareSheet = false
    @State private var shareItems: [Any] = []
    @State private var exportErrorMessage: String?
    @State private var correctionText = ""

    @AppStorage(ThemeOption.storageKey) private var themeRaw = ThemeOption.blush.rawValue
    @AppStorage("companion_name") private var companionName = "Luna"
    private var theme: ThemeOption { ThemeOption(rawValue: themeRaw) ?? .blush }

    var body: some View {
        ZStack(alignment: .top) {
            theme.bg.ignoresSafeArea()

            VStack(spacing: 0) {
                chatHeader
                thinDivider
                messageList
                thinDivider
                inputBar
                petalStrip
            }

            PetalRainView(color: theme.petalColor)
                .frame(height: 100)
                .allowsHitTesting(false)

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
            await TimezoneSync.syncIfNeeded()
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
        .sheet(isPresented: $showShareSheet) {
            ActivityShareSheet(items: shareItems)
        }
        .sheet(item: $viewModel.correctionTarget) { target in
            CorrectionSheet(
                bubbleText: target.text,
                correctionText: $correctionText
            ) {
                Task { await viewModel.submitCorrection(correctionText) }
            }
        }
        .alert("导出失败", isPresented: exportErrorPresented) {
            Button("好", role: .cancel) { exportErrorMessage = nil }
        } message: {
            Text(exportErrorMessage ?? "")
        }
        .confirmationDialog(
            "Remember this?",
            isPresented: Binding(
                get: { !viewModel.pendingProposals.isEmpty },
                set: { if !$0 { viewModel.dismissProposals() } }
            ),
            titleVisibility: .visible
        ) {
            if let proposal = viewModel.pendingProposals.first {
                Button("Yes, remember") {
                    Task { await viewModel.confirmProposal(proposal) }
                }
                Button("No", role: .destructive) {
                    Task { await viewModel.rejectProposal(proposal) }
                }
                Button("Decide later", role: .cancel) {
                    viewModel.dismissProposals()
                }
            }
        } message: {
            if let proposal = viewModel.pendingProposals.first {
                Text("\(proposal.kind): \(proposal.content)")
            }
        }
    }

    private var exportErrorPresented: Binding<Bool> {
        Binding(
            get: { exportErrorMessage != nil },
            set: { if !$0 { exportErrorMessage = nil } }
        )
    }

    // MARK: - Header

    private var chatHeader: some View {
        HStack(spacing: 0) {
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

            VStack(spacing: 3) {
                ZStack(alignment: .bottomTrailing) {
                    Image("BellisLogo")
                        .resizable()
                        .scaledToFill()
                        .frame(width: 40, height: 40)
                        .clipShape(Circle())
                        .overlay(Circle().stroke(theme.border, lineWidth: 1))

                    Circle()
                        .fill(Color(hex: 0x6BC97E))
                        .frame(width: 9, height: 9)
                        .overlay(Circle().stroke(theme.bg, lineWidth: 1.5))
                }

                HStack(spacing: 4) {
                    Text(companionName)
                        .font(.system(size: 14, weight: .medium, design: .serif))
                        .foregroundStyle(theme.textPrimary)
                }

                Text("在呢")
                    .font(.system(size: 10))
                    .foregroundStyle(theme.textLight)
            }

            Spacer()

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
            Divider().overlay(theme.border)
            menuRow("导出聊天", systemImage: "square.and.arrow.up") {
                exportCurrentChat(); withAnimation { showMenu = false }
            }
        }
        .frame(width: 150)
        .background(
            RoundedRectangle(cornerRadius: 13)
                .fill(theme.cardBg)
                .shadow(color: Color.black.opacity(0.10), radius: 14, x: 0, y: 6)
        )
        .clipShape(RoundedRectangle(cornerRadius: 13))
        .padding(.leading, 14)
        .padding(.top, 62)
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
                    let lastAssistantID = viewModel.messages.last(where: { $0.role == .assistant })?.id
                    ForEach(viewModel.messages) { message in
                        if message.role == .typing {
                            TypingIndicatorView()
                                .id(message.id)
                                .transition(.opacity.combined(with: .scale(scale: 0.9, anchor: .leading)))
                        } else {
                            MessageBubbleView(
                                message: message,
                                rating: viewModel.bubbleRatings[message.id],
                                isLastAssistant: message.id == lastAssistantID && !viewModel.isSending,
                                onLike: message.role == .assistant ? {
                                    Task { await viewModel.rateBubble(message, rating: 1) }
                                } : nil,
                                onDislike: message.role == .assistant ? {
                                    Task { await viewModel.rateBubble(message, rating: -1) }
                                } : nil,
                                onRetry: (message.id == lastAssistantID && !viewModel.isSending) ? {
                                    Task { await viewModel.regenerateLast() }
                                } : nil,
                                onCorrect: message.role == .assistant ? {
                                    correctionText = ""
                                    viewModel.correctionTarget = message
                                } : nil
                            )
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
                .padding(.horizontal, 14)
                .padding(.vertical, 14)
            }
            .background(
                ZStack {
                    theme.bg
                    chatTexture
                }
            )
            .onChange(of: viewModel.messages) { _, newMessages in
                if let lastID = newMessages.last?.id {
                    withAnimation {
                        proxy.scrollTo(lastID, anchor: .bottom)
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

    private func exportCurrentChat() {
        do {
            shareItems = try ChatMessageExporter.makeExportFiles(
                messages: viewModel.messages,
                options: .init(
                    companionName: companionName,
                    userID: APIConfig.userID
                )
            )
            showShareSheet = true
        } catch {
            exportErrorMessage = error.localizedDescription
        }
    }

    private var canSend: Bool {
        !viewModel.isSending
            && !viewModel.inputText.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty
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
                .padding(.horizontal, 14)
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

                Button {
                    Task { await viewModel.sendMessage() }
                } label: {
                    Image(systemName: "paperplane.fill")
                        .font(.system(size: 13))
                        .foregroundStyle(.white)
                        .offset(x: 1)
                        .frame(width: 36, height: 36)
                        .background(theme.primary.opacity(canSend ? 1 : 0.45))
                        .clipShape(Circle())
                }
                .disabled(!canSend)
            }
            .padding(.horizontal, 13)
            .padding(.top, 9)
            .padding(.bottom, 10)
            .background(theme.inputBarBg)
        }
    }
    // MARK: - Sakura decorations

    private var chatTexture: some View {
        let primary = theme.primary
        return Canvas { context, size in
            let spots: [(x: Double, y: Double, w: Double, h: Double, a: Double)] = [
                (0.15, 0.20, 6, 4, 0.22), (0.70, 0.08, 5, 3, 0.18),
                (0.85, 0.35, 7, 5, 0.15), (0.30, 0.55, 4, 3, 0.13),
                (0.55, 0.80, 6, 4, 0.10), (0.90, 0.65, 5, 3, 0.12),
                (0.45, 0.42, 4, 3, 0.09), (0.10, 0.70, 6, 4, 0.10),
                (0.60, 0.25, 5, 3, 0.14), (0.25, 0.88, 4, 3, 0.09),
            ]
            for s in spots {
                let rect = CGRect(x: s.x * size.width - s.w/2, y: s.y * size.height - s.h/2,
                                  width: s.w, height: s.h)
                context.fill(Path(ellipseIn: rect), with: .color(primary.opacity(s.a)))
            }
        }
    }

    private var petalStrip: some View {
        LinearGradient(
            stops: [
                .init(color: theme.primaryFaint,  location: 0),
                .init(color: theme.primary,        location: 0.35),
                .init(color: theme.petalColor,     location: 0.65),
                .init(color: theme.primaryFaint,   location: 1),
            ],
            startPoint: .leading, endPoint: .trailing
        )
        .frame(height: 4)
        .opacity(0.55)
    }
}

private struct PetalRainView: View {
    let color: Color

    private static let config: [(x: Double, size: Double, dur: Double, delay: Double, rot0: Double)] = [
        (0.08, 5.0, 3.5, 0.0, 0),   (0.18, 4.0, 4.2, 0.8, 45),
        (0.32, 6.0, 5.0, 1.5, 90),  (0.45, 4.0, 3.8, 2.3, 135),
        (0.55, 7.0, 4.7, 0.3, 20),  (0.65, 5.0, 5.5, 1.0, 60),
        (0.72, 4.0, 3.2, 2.8, 200), (0.82, 6.0, 4.0, 0.5, 270),
        (0.90, 5.0, 5.2, 1.8, 150), (0.15, 7.0, 4.5, 3.2, 30),
        (0.38, 4.0, 3.7, 0.2, 110), (0.60, 5.0, 4.9, 1.2, 240),
    ]

    var body: some View {
        TimelineView(.animation) { tl in
            Canvas { context, size in
                let t = tl.date.timeIntervalSinceReferenceDate
                for p in Self.config {
                    let progress = ((t + p.delay).truncatingRemainder(dividingBy: p.dur)) / p.dur
                    let y  = CGFloat(progress) * (size.height + 24) - 12
                    let x  = CGFloat(p.x) * size.width
                    let rot = CGFloat((p.rot0 + progress * 180) * .pi / 180)
                    let alpha = progress < 0.1 ? progress / 0.1
                                : progress > 0.85 ? (1.0 - progress) / 0.15
                                : 0.55
                    let w = CGFloat(p.size), h = w * 0.7
                    let transform = CGAffineTransform(rotationAngle: rot)
                        .concatenating(CGAffineTransform(translationX: x, y: y))
                    let ellipse = Path(ellipseIn: CGRect(x: -w/2, y: -h/2, width: w, height: h))
                        .applying(transform)
                    context.fill(ellipse, with: .color(color.opacity(alpha)))
                }
            }
        }
    }
}

#Preview {
    ChatViewContent()
}
