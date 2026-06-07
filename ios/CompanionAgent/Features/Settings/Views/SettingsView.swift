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

    private var theme: ThemeOption { ThemeOption(rawValue: themeRaw) ?? .blush }

    @Environment(\.dismiss) private var dismiss

    var body: some View {
        NavigationStack {
            Form {
                // MARK: Theme
                Section {
                    VStack(alignment: .leading, spacing: 12) {
                        HStack {
                            Text("外观颜色")
                                .font(.system(size: 14))
                            Spacer()
                            Text(theme.displayName)
                                .font(.system(size: 13))
                                .foregroundStyle(theme.primaryDeep)
                        }

                        HStack(spacing: 14) {
                            ForEach(ThemeOption.allCases, id: \.rawValue) { option in
                                let selected = themeRaw == option.rawValue
                                Button {
                                    withAnimation(.easeInOut(duration: 0.2)) {
                                        themeRaw = option.rawValue
                                    }
                                } label: {
                                    Circle()
                                        .fill(option.dotGradient)
                                        .frame(width: 26, height: 26)
                                        .overlay(
                                            Circle()
                                                .stroke(selected ? option.textMid : Color.clear, lineWidth: 2)
                                                .padding(-2)
                                        )
                                        .scaleEffect(selected ? 1.18 : 1.0)
                                }
                                .buttonStyle(.plain)
                                .animation(.spring(response: 0.25), value: selected)
                            }
                        }
                    }
                    .padding(.vertical, 4)
                } header: {
                    Text("主题")
                }

                // MARK: Companion
                Section("伴侣") {
                    TextField("伴侣名字", text: $companionName)
                }

                // MARK: Backend
                Section {
                    TextField("自定义 API 地址", text: $apiBaseURLOverride, prompt: Text(APIConfig.defaultBaseURLString))
                        .textInputAutocapitalization(.never)
                        .autocorrectionDisabled()
                        .keyboardType(.URL)

                    TextField("用户 ID (UUID)", text: $apiUserID)
                        .textInputAutocapitalization(.never)
                        .autocorrectionDisabled()
                        .font(.caption.monospaced())

                    LabeledContent("当前 API", value: APIConfig.baseURL.absoluteString)
                        .font(.caption)
                    LabeledContent("当前用户", value: String(APIConfig.userID.prefix(18)) + "…")
                        .font(.caption)

                    Text("模拟器默认连 127.0.0.1。真机填 Mac 局域网 IP，例如 http://192.168.1.42:8000。")
                        .font(.caption)
                        .foregroundStyle(.secondary)
                } header: {
                    Text("后端连接")
                }

                // MARK: Debug
                Section("调试") {
                    Toggle("使用本地模拟聊天", isOn: $useMockChat)
                    Toggle("心情仅保存到本机", isOn: $useLocalMood)
                }

                // MARK: Notifications
                Section("通知") {
                    Toggle("夜间主动提醒", isOn: $nightModeEnabled)
                    Toggle("暂停主动提醒（24小时）", isOn: $proactivePauseEnabled)
                }

                // MARK: About
                Section("关于") {
                    LabeledContent("版本", value: "1.0.0 (MVP)")
                }
            }
            .navigationTitle("设置")
            .toolbar {
                ToolbarItem(placement: .topBarTrailing) {
                    Button("完成") { dismiss() }
                }
            }
        }
    }
}

#Preview {
    SettingsView()
}
