import SwiftUI

struct SettingsView: View {
    @AppStorage("night_mode_enabled") private var nightModeEnabled = false
    @AppStorage("proactive_pause_enabled") private var proactivePauseEnabled = false
    @AppStorage("use_mock_chat") private var useMockChat = false
    @AppStorage("use_local_mood") private var useLocalMood = false
    @AppStorage(APIConfig.baseURLOverrideKey) private var apiBaseURLOverride = ""
    @AppStorage(APIConfig.userIDKey) private var apiUserID = APIConfig.defaultUserID

    var body: some View {
        NavigationStack {
            Form {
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
                    LabeledContent("当前用户", value: APIConfig.userID)

                    Text("模拟器默认连 127.0.0.1。真机填 Mac 局域网 IP，例如 http://192.168.1.42:8000；backend 用 --host 0.0.0.0 启动。")
                        .font(.caption)
                        .foregroundStyle(.secondary)
                } header: {
                    Text("后端连接")
                }

                Section("聊天") {
                    Toggle("使用本地模拟（不连服务器）", isOn: $useMockChat)
                }

                Section("心情") {
                    Toggle("仅保存到本机（不连服务器）", isOn: $useLocalMood)
                }

                Section("通知偏好（本地预览）") {
                    Toggle("夜间模式", isOn: $nightModeEnabled)
                    Text("开启后允许凌晨 1:00 后的主动提醒（后续接入推送）")
                        .font(.caption)
                        .foregroundStyle(.secondary)

                    Toggle("暂停主动提醒（24小时）", isOn: $proactivePauseEnabled)
                        .font(.caption)
                        .foregroundStyle(.secondary)
                }

                Section("关于") {
                    LabeledContent("版本", value: "1.0.0 (MVP)")
                    LabeledContent("聊天", value: useMockChat ? "本地模拟" : "API_SPEC /chat")
                    LabeledContent("心情", value: useLocalMood ? "本机" : "API_SPEC /mood")
                }
            }
            .navigationTitle("设置")
        }
    }
}

#Preview {
    SettingsView()
}
