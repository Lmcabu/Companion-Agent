import SwiftUI

struct ReflectionSessionView: View {
    let journey: ReflectionJourneyType

    @AppStorage(ThemeOption.storageKey) private var themeRaw = ThemeOption.blush.rawValue
    private var theme: ThemeOption { ThemeOption(rawValue: themeRaw) ?? .blush }

    @State private var viewModel = ReflectionSessionViewModel()
    @State private var showStopAlert = false
    @Environment(\.dismiss) private var dismiss

    var body: some View {
        Group {
            if viewModel.isLoading {
                ProgressView("正在开始…")
                    .tint(theme.primary)
                    .frame(maxWidth: .infinity, maxHeight: .infinity)
            } else if let hyp = viewModel.pendingHypothesis {
                ReflectionSummaryView(
                    hypothesis: hyp,
                    theme: theme,
                    onConfirm: {
                        Task { await viewModel.confirmHypothesis() }
                    },
                    onPartlyConfirm: {
                        Task { await viewModel.confirmHypothesis() }
                    },
                    onReject: {
                        Task { await viewModel.rejectHypothesis() }
                    }
                )
            } else if viewModel.session?.status == "completed" {
                completedState
            } else {
                sessionContent
            }
        }
        .navigationTitle(journey.displayName)
        .navigationBarTitleDisplayMode(.inline)
        .toolbar {
            ToolbarItem(placement: .topBarTrailing) {
                sessionControls
            }
        }
        .background(theme.bg.ignoresSafeArea())
        .task { await viewModel.startSession(journey: journey) }
        .alert("停止探索", isPresented: $showStopAlert) {
            Button("停止", role: .destructive) {
                Task {
                    await viewModel.stop()
                    dismiss()
                }
            }
            Button("取消", role: .cancel) {}
        } message: {
            Text("进度不会保存。确定要停止吗？")
        }
        .alert("出错了", isPresented: Binding(
            get: { viewModel.errorMessage != nil },
            set: { if !$0 { viewModel.errorMessage = nil } }
        )) {
            Button("好") { viewModel.errorMessage = nil }
        } message: {
            Text(viewModel.errorMessage ?? "")
        }
    }

    // MARK: - Session content

    private var sessionContent: some View {
        VStack(spacing: 0) {
            messageList
            controlBar
            inputArea
        }
    }

    private var messageList: some View {
        ScrollViewReader { proxy in
            ScrollView {
                LazyVStack(alignment: .leading, spacing: 16) {
                    ForEach(displayMessages) { msg in
                        ReflectionBubble(message: msg, theme: theme)
                            .id(msg.id)
                    }
                    if viewModel.isSending {
                        HStack(spacing: 4) {
                            ForEach(0..<3, id: \.self) { _ in
                                Circle()
                                    .fill(theme.primary.opacity(0.5))
                                    .frame(width: 7, height: 7)
                            }
                        }
                        .padding(.horizontal, 16)
                    }
                }
                .padding(.horizontal, 16)
                .padding(.vertical, 16)
            }
            .onChange(of: viewModel.session?.messages.count) { _, _ in
                if let last = displayMessages.last {
                    withAnimation { proxy.scrollTo(last.id, anchor: .bottom) }
                }
            }
        }
    }

    private var displayMessages: [ReflectionMessage] {
        viewModel.session?.messages ?? []
    }

    private var controlBar: some View {
        HStack(spacing: 12) {
            controlButton("暂停", icon: "pause.circle") {
                Task { await viewModel.pause(); dismiss() }
            }
            controlButton("不知道", icon: "questionmark.circle") {
                Task {
                    viewModel.inputText = "我不知道。"
                    await viewModel.sendAnswer()
                }
            }
            controlButton("停止", icon: "xmark.circle") {
                showStopAlert = true
            }
        }
        .padding(.horizontal, 16)
        .padding(.vertical, 8)
    }

    private func controlButton(_ label: String, icon: String, action: @escaping () -> Void) -> some View {
        Button(action: action) {
            HStack(spacing: 4) {
                Image(systemName: icon)
                    .font(.system(size: 12))
                Text(label)
                    .font(.system(size: 12))
            }
            .foregroundStyle(theme.textMid)
            .padding(.horizontal, 10)
            .padding(.vertical, 6)
            .background(theme.primaryFaint)
            .clipShape(Capsule())
        }
    }

    private var inputArea: some View {
        HStack(spacing: 10) {
            TextField("回应…", text: $viewModel.inputText, axis: .vertical)
                .lineLimit(1...4)
                .font(.system(size: 14))
                .foregroundStyle(theme.textPrimary)
                .padding(.horizontal, 14)
                .padding(.vertical, 9)
                .background(theme.cardBg)
                .overlay(Capsule().stroke(theme.borderMid, lineWidth: 1))
                .clipShape(Capsule())

            Button {
                Task { await viewModel.sendAnswer() }
            } label: {
                Image(systemName: "arrow.up")
                    .font(.system(size: 13, weight: .semibold))
                    .foregroundStyle(.white)
                    .frame(width: 36, height: 36)
                    .background(canSend ? theme.primary : theme.primary.opacity(0.4))
                    .clipShape(Circle())
            }
            .disabled(!canSend)
        }
        .padding(.horizontal, 14)
        .padding(.vertical, 10)
        .background(theme.inputBarBg)
    }

    private var canSend: Bool {
        !viewModel.isSending
            && !viewModel.inputText.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty
    }

    // MARK: - Session controls (toolbar)

    private var sessionControls: some View {
        EmptyView()
    }

    // MARK: - Completed state

    private var completedState: some View {
        VStack(spacing: 20) {
            Image(systemName: "checkmark.circle.fill")
                .font(.system(size: 48))
                .foregroundStyle(theme.primary)
            Text("探索完成")
                .font(.system(size: 20, weight: .medium, design: .serif))
                .foregroundStyle(theme.textPrimary)
            Text("你的洞察已保存。你可以在设置里查看或删除它。")
                .font(.system(size: 14))
                .foregroundStyle(theme.textLight)
                .multilineTextAlignment(.center)
            Button("返回") { dismiss() }
                .foregroundStyle(theme.primary)
        }
        .padding(32)
        .frame(maxWidth: .infinity, maxHeight: .infinity)
    }
}

private struct ReflectionBubble: View {
    let message: ReflectionMessage
    let theme: ThemeOption

    var body: some View {
        HStack(alignment: .top, spacing: 8) {
            if message.role == "assistant" {
                Image(systemName: "sparkles")
                    .font(.system(size: 13))
                    .foregroundStyle(theme.primary)
                    .frame(width: 24, height: 24)
                    .background(theme.primaryFaint)
                    .clipShape(Circle())
                    .padding(.top, 2)
            }

            Text(message.content)
                .font(.system(size: 15, design: message.role == "assistant" ? .serif : .default))
                .foregroundStyle(theme.textPrimary)
                .padding(.horizontal, 14)
                .padding(.vertical, 10)
                .background(
                    message.role == "assistant"
                        ? theme.primaryFaint
                        : theme.cardBg
                )
                .clipShape(RoundedRectangle(cornerRadius: 14))
                .overlay(
                    RoundedRectangle(cornerRadius: 14)
                        .stroke(theme.border, lineWidth: message.role == "user" ? 1 : 0)
                )
                .frame(
                    maxWidth: UIScreen.main.bounds.width * 0.78,
                    alignment: message.role == "user" ? .trailing : .leading
                )

            if message.role == "user" { Spacer() }
        }
        .frame(maxWidth: .infinity, alignment: message.role == "user" ? .trailing : .leading)
    }
}

#Preview {
    NavigationStack {
        ReflectionSessionView(journey: .limitingBelief)
    }
}
