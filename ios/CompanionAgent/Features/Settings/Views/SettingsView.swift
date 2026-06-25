import SwiftUI

struct SettingsView: View {
    @AppStorage("night_mode_enabled") private var nightModeEnabled = false
    @AppStorage("proactive_pause_enabled") private var proactivePauseEnabled = false
    @AppStorage("use_mock_chat") private var useMockChat = false
    @AppStorage("use_local_mood") private var useLocalMood = false
    @AppStorage(APIConfig.baseURLOverrideKey) private var apiBaseURLOverride = ""
    @AppStorage(APIConfig.userIDKey) private var apiUserID = APIConfig.defaultUserID
    @AppStorage(ThemeOption.storageKey) private var themeRaw = ThemeOption.blush.rawValue
    @AppStorage("companion_name") private var companionName = "Luna"
    @Environment(\.dismiss) private var dismiss
    @State private var isExporting = false
    @State private var showShareSheet = false
    @State private var shareItems: [Any] = []
    @State private var exportErrorMessage: String?

    private var theme: ThemeOption { ThemeOption(rawValue: themeRaw) ?? .blush }

    var body: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 0) {
                sheetHeader

                // MARK: Theme
                sectionHeader("主题")
                card {
                    VStack(alignment: .leading, spacing: 12) {
                        HStack {
                            Text("外观颜色")
                                .font(.system(size: 14))
                                .foregroundStyle(theme.textPrimary)
                            Spacer()
                            Text(theme.displayName)
                                .font(.system(size: 13))
                                .foregroundStyle(theme.primaryDeep)
                        }
                        HStack(spacing: 14) {
                            ForEach(ThemeOption.allCases, id: \.rawValue) { option in
                                let selected = themeRaw == option.rawValue
                                Button {
                                    withAnimation(.spring(response: 0.25)) { themeRaw = option.rawValue }
                                } label: {
                                    Circle()
                                        .fill(option.dotGradient)
                                        .frame(width: 28, height: 28)
                                        .overlay(Circle().stroke(selected ? option.textMid : Color.clear, lineWidth: 2).padding(-3))
                                        .scaleEffect(selected ? 1.18 : 1.0)
                                }
                                .buttonStyle(.plain)
                                .animation(.spring(response: 0.25), value: selected)
                            }
                        }
                    }
                    .padding(14)
                }

                // MARK: Companion
                sectionHeader("伴侣")
                card {
                    settingsField(label: "伴侣名字", placeholder: "Luna", text: $companionName)
                }

                // MARK: Backend
                sectionHeader("后端连接")
                card {
                    settingsField(
                        label: "API 地址",
                        placeholder: APIConfig.defaultBaseURLString,
                        text: $apiBaseURLOverride,
                        keyboardType: .URL
                    )
                    cardDivider
                    settingsField(label: "用户 ID", placeholder: APIConfig.defaultUserID, text: $apiUserID, isMonospaced: true)
                    cardDivider
                    infoRow(label: "当前 API", value: APIConfig.baseURL.absoluteString)
                    cardDivider
                    Text("模拟器默认连 127.0.0.1。真机填 Mac 局域网 IP，例如 http://192.168.1.42:8000。")
                        .font(.system(size: 11))
                        .foregroundStyle(theme.textLight)
                        .padding(14)
                }

                // MARK: Data
                sectionHeader("数据")
                card {
                    Button {
                        Task { await exportAllMessages() }
                    } label: {
                        HStack {
                            Label("导出聊天记录", systemImage: "square.and.arrow.up")
                                .font(.system(size: 14))
                                .foregroundStyle(theme.textPrimary)
                            Spacer()
                            if isExporting {
                                ProgressView().tint(theme.primary)
                            }
                        }
                        .padding(14)
                    }
                    .disabled(isExporting)
                }

                // MARK: Notifications
                sectionHeader("通知")
                card {
                    toggleRow(label: "夜间主动提醒", isOn: $nightModeEnabled)
                    cardDivider
                    toggleRow(label: "暂停主动提醒（24小时）", isOn: $proactivePauseEnabled)
                }

                // MARK: Debug
                sectionHeader("调试")
                card {
                    toggleRow(label: "本地模拟聊天", isOn: $useMockChat)
                    cardDivider
                    toggleRow(label: "心情仅保存本机", isOn: $useLocalMood)
                }

                // MARK: About
                sectionHeader("关于")
                card {
                    infoRow(label: "版本", value: "1.0.0 (MVP)")
                    cardDivider
                    infoRow(label: "Build", value: AppBuildInfo.label)
                }

                Spacer(minLength: 40)
            }
        }
        .background(theme.bg.ignoresSafeArea())
        .sheet(isPresented: $showShareSheet) {
            ActivityShareSheet(items: shareItems)
        }
        .alert("导出失败", isPresented: exportErrorPresented) {
            Button("好", role: .cancel) { exportErrorMessage = nil }
        } message: {
            Text(exportErrorMessage ?? "")
        }
    }

    private var exportErrorPresented: Binding<Bool> {
        Binding(
            get: { exportErrorMessage != nil },
            set: { if !$0 { exportErrorMessage = nil } }
        )
    }

    private func exportAllMessages() async {
        isExporting = true
        defer { isExporting = false }

        do {
            let messages = try await ChatRepositoryProvider.make().loadMessages()
            shareItems = try ChatMessageExporter.makeExportFiles(
                messages: messages,
                options: .init(
                    companionName: companionName,
                    userID: apiUserID
                )
            )
            showShareSheet = true
        } catch {
            exportErrorMessage = error.localizedDescription
        }
    }

    // MARK: - Sheet header

    private var sheetHeader: some View {
        HStack {
            VStack(alignment: .leading, spacing: 2) {
                Text("设置")
                    .font(.system(size: 22, weight: .medium, design: .serif))
                    .foregroundStyle(theme.textPrimary)
            }
            Spacer()
            Button { dismiss() } label: {
                Image(systemName: "xmark.circle.fill")
                    .font(.system(size: 22))
                    .foregroundStyle(theme.textLight.opacity(0.7))
            }
        }
        .padding(.horizontal, 16)
        .padding(.top, 20)
        .padding(.bottom, 14)
    }

    // MARK: - Helpers

    private func sectionHeader(_ title: String) -> some View {
        Text(title)
            .font(.system(size: 11, weight: .medium))
            .foregroundStyle(theme.textLight)
            .textCase(.uppercase)
            .kerning(0.5)
            .padding(.horizontal, 16)
            .padding(.top, 18)
            .padding(.bottom, 6)
    }

    @ViewBuilder
    private func card<Content: View>(@ViewBuilder content: () -> Content) -> some View {
        VStack(spacing: 0) { content() }
            .background(theme.cardBg)
            .clipShape(RoundedRectangle(cornerRadius: 14))
            .overlay(RoundedRectangle(cornerRadius: 14).stroke(theme.border, lineWidth: 1))
            .padding(.horizontal, 16)
    }

    private var cardDivider: some View {
        Rectangle().fill(theme.border).frame(height: 0.5).padding(.leading, 14)
    }

    @ViewBuilder
    private func settingsField(
        label: String,
        placeholder: String,
        text: Binding<String>,
        keyboardType: UIKeyboardType = .default,
        isMonospaced: Bool = false
    ) -> some View {
        VStack(alignment: .leading, spacing: 4) {
            Text(label)
                .font(.system(size: 11, weight: .medium))
                .foregroundStyle(theme.textLight)
            TextField(placeholder, text: text)
                .font(isMonospaced ? .system(size: 13, design: .monospaced) : .system(size: 14))
                .foregroundStyle(theme.textPrimary)
                .textInputAutocapitalization(.never)
                .autocorrectionDisabled()
                .keyboardType(keyboardType)
        }
        .padding(14)
    }

    private func infoRow(label: String, value: String) -> some View {
        HStack {
            Text(label)
                .font(.system(size: 14))
                .foregroundStyle(theme.textPrimary)
            Spacer()
            Text(value)
                .font(.system(size: 12))
                .foregroundStyle(theme.textLight)
                .lineLimit(1)
                .truncationMode(.middle)
        }
        .padding(14)
    }

    private func toggleRow(label: String, isOn: Binding<Bool>) -> some View {
        Toggle(isOn: isOn) {
            Text(label)
                .font(.system(size: 14))
                .foregroundStyle(theme.textPrimary)
        }
        .tint(theme.primary)
        .padding(14)
    }
}

#Preview {
    SettingsView()
}
