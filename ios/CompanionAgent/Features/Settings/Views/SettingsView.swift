import SwiftUI

struct SettingsView: View {

    // MARK: - Preferences

    @AppStorage("companion_name") private var companionName = "Luna"
    @AppStorage("night_mode_enabled") private var proactiveEnabled = false
    @AppStorage("proactive_pause_enabled") private var proactivePauseEnabled = false
    @AppStorage("proactive_pause_until") private var proactivePauseUntil: Double = 0
    @AppStorage("use_local_mood") private var useLocalMood = false
    @AppStorage(ThemeOption.storageKey) private var themeRaw = ThemeOption.blush.rawValue

    // Debug-only preferences — not read in production UI
    @AppStorage(APIConfig.baseURLOverrideKey) private var apiBaseURLOverride = ""
    @AppStorage(APIConfig.userIDKey) private var apiUserID = APIConfig.defaultUserID
    @AppStorage("use_mock_chat") private var useMockChat = false

    @Environment(\.dismiss) private var dismiss

    // MARK: - Transient state

    @State private var isExporting = false
    @State private var showShareSheet = false
    @State private var shareItems: [Any] = []
    @State private var exportErrorMessage: String?
    @State private var memories: [MemoryItem] = []
    @State private var isLoadingMemories = false
    @State private var showMemories = false

    private var theme: ThemeOption { ThemeOption(rawValue: themeRaw) ?? .blush }

    // MARK: - Pause helpers

    private var isPaused: Bool {
        proactivePauseUntil > Date().timeIntervalSince1970
    }

    private var pauseUntilDate: Date {
        Date(timeIntervalSince1970: proactivePauseUntil)
    }

    private var pauseResumeLabel: String {
        let cal = Calendar.current
        let hm = DateFormatter()
        hm.dateFormat = "HH:mm"
        let time = hm.string(from: pauseUntilDate)
        if cal.isDateInToday(pauseUntilDate) { return "已暂停，今天 \(time) 恢复" }
        if cal.isDateInTomorrow(pauseUntilDate) { return "已暂停，明天 \(time) 恢复" }
        let full = DateFormatter(); full.dateFormat = "M月d日 HH:mm"
        return "已暂停，\(full.string(from: pauseUntilDate)) 恢复"
    }

    // MARK: - Body

    var body: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 0) {
                sheetHeader
                themeSection
                companionSection
                proactiveSection
                memoryPrivacySection
                dataSection
                aboutSection
                #if DEBUG
                devSection
                #endif
                Spacer(minLength: 40)
            }
        }
        .background(theme.bg.ignoresSafeArea())
        .sheet(isPresented: $showShareSheet) {
            ActivityShareSheet(items: shareItems)
        }
        .sheet(isPresented: $showMemories) {
            MemoryManagementSheet(memories: $memories, theme: theme) { id in
                await deleteMemory(id: id)
            }
            .presentationDragIndicator(.visible)
        }
        .alert("导出失败", isPresented: exportErrorPresented) {
            Button("好", role: .cancel) { exportErrorMessage = nil }
        } message: {
            Text(exportErrorMessage ?? "")
        }
        .task { await TimezoneSync.syncIfNeeded() }
    }

    // MARK: - Sections

    private var themeSection: some View {
        Group {
            sectionHeader("外观")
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
                                    .overlay(
                                        Circle()
                                            .stroke(selected ? option.textMid : Color.clear, lineWidth: 2)
                                            .padding(-3)
                                    )
                                    .scaleEffect(selected ? 1.18 : 1.0)
                            }
                            .buttonStyle(.plain)
                            .animation(.spring(response: 0.25), value: selected)
                        }
                    }
                }
                .padding(14)
            }
        }
    }

    private var companionSection: some View {
        Group {
            sectionHeader("伴侣")
            card {
                settingsField(label: "伴侣名字", placeholder: "Luna", text: $companionName)
            }
        }
    }

    private var proactiveSection: some View {
        Group {
            sectionHeader("主动陪伴")
            card {
                VStack(alignment: .leading, spacing: 4) {
                    Toggle(isOn: $proactiveEnabled) {
                        Text("允许 \(companionName) 主动联系我")
                            .font(.system(size: 14))
                            .foregroundStyle(theme.textPrimary)
                    }
                    .tint(theme.primary)
                    Text("开启后，\(companionName) 会在合适的时候主动来找你。")
                        .font(.system(size: 12))
                        .foregroundStyle(theme.textLight)
                }
                .padding(14)

                if proactiveEnabled {
                    cardDivider
                    pauseRow
                }
            }
        }
    }

    @ViewBuilder
    private var pauseRow: some View {
        if isPaused {
            HStack(spacing: 12) {
                VStack(alignment: .leading, spacing: 3) {
                    Text(pauseResumeLabel)
                        .font(.system(size: 14))
                        .foregroundStyle(theme.textPrimary)
                    Text("提前恢复后 \(companionName) 会正常联系你。")
                        .font(.system(size: 12))
                        .foregroundStyle(theme.textLight)
                }
                Spacer()
                Button("恢复") {
                    proactivePauseUntil = 0
                    proactivePauseEnabled = false
                }
                .font(.system(size: 14, weight: .medium))
                .foregroundStyle(theme.primary)
            }
            .padding(14)
        } else {
            VStack(alignment: .leading, spacing: 4) {
                Button {
                    proactivePauseUntil = Date().timeIntervalSince1970 + 86400
                    proactivePauseEnabled = true
                } label: {
                    Text("暂停主动联系 24 小时")
                        .font(.system(size: 14))
                        .foregroundStyle(theme.textPrimary)
                }
                .buttonStyle(.plain)
                Text("在接下来的 24 小时内，\(companionName) 不会主动发消息。")
                    .font(.system(size: 12))
                    .foregroundStyle(theme.textLight)
            }
            .padding(14)
        }
    }

    private var memoryPrivacySection: some View {
        Group {
            sectionHeader("记忆与隐私")
            card {
                Button {
                    showMemories = true
                    Task { await loadMemories() }
                } label: {
                    HStack {
                        VStack(alignment: .leading, spacing: 3) {
                            Text("Bellis 的记忆")
                                .font(.system(size: 14))
                                .foregroundStyle(theme.textPrimary)
                            Text("查看 \(companionName) 记住了什么，也可以删除不需要的记忆。")
                                .font(.system(size: 12))
                                .foregroundStyle(theme.textLight)
                        }
                        Spacer()
                        if isLoadingMemories {
                            ProgressView().tint(theme.primary)
                        } else {
                            Image(systemName: "chevron.right")
                                .font(.system(size: 12))
                                .foregroundStyle(theme.textLight)
                        }
                    }
                    .padding(14)
                }
                .buttonStyle(.plain)

                cardDivider

                VStack(alignment: .leading, spacing: 4) {
                    Toggle(isOn: $useLocalMood) {
                        Text("心情记录仅存本机")
                            .font(.system(size: 14))
                            .foregroundStyle(theme.textPrimary)
                    }
                    .tint(theme.primary)
                    Text(useLocalMood
                        ? "心情数据保存在这台设备上，不会上传。"
                        : "你可以决定心情记录是否离开这台设备。")
                        .font(.system(size: 12))
                        .foregroundStyle(theme.textLight)
                }
                .padding(14)
            }
        }
    }

    private var dataSection: some View {
        Group {
            sectionHeader("我的数据")
            card {
                Button {
                    Task { await exportAllMessages() }
                } label: {
                    HStack {
                        VStack(alignment: .leading, spacing: 3) {
                            Label("导出聊天记录", systemImage: "square.and.arrow.up")
                                .font(.system(size: 14))
                                .foregroundStyle(theme.textPrimary)
                            Text("导出你和 \(companionName) 的全部聊天记录。")
                                .font(.system(size: 12))
                                .foregroundStyle(theme.textLight)
                        }
                        Spacer()
                        if isExporting { ProgressView().tint(theme.primary) }
                    }
                    .padding(14)
                }
                .buttonStyle(.plain)
                .disabled(isExporting)
            }
        }
    }

    private var aboutSection: some View {
        Group {
            sectionHeader("关于")
            card {
                VStack(alignment: .leading, spacing: 0) {
                    VStack(alignment: .leading, spacing: 4) {
                        Text(Brand.name)
                            .font(.system(size: 15, weight: .medium, design: .serif))
                            .foregroundStyle(theme.textPrimary)
                        Text(Brand.philosophy)
                            .font(.system(size: 12, design: .serif))
                            .foregroundStyle(theme.textLight)
                            .italic()
                    }
                    .padding(14)
                    cardDivider
                    infoRow(label: "版本", value: "1.0.0")
                }
            }
        }
    }

    #if DEBUG
    private var devSection: some View {
        Group {
            sectionHeader("开发者工具")
            card {
                toggleRow(label: "本地模拟聊天", isOn: $useMockChat)
                cardDivider
                settingsField(
                    label: "API 地址",
                    placeholder: APIConfig.defaultBaseURLString,
                    text: $apiBaseURLOverride,
                    keyboardType: .URL
                )
                cardDivider
                settingsField(
                    label: "覆盖用户 ID",
                    placeholder: APIConfig.defaultUserID,
                    text: $apiUserID,
                    isMonospaced: true
                )
                cardDivider
                infoRow(label: "用户 ID", value: APIConfig.userID)
                cardDivider
                infoRow(label: "当前 API", value: APIConfig.baseURL.absoluteString)
                cardDivider
                infoRow(label: "时区", value: TimeZone.current.identifier)
                cardDivider
                infoRow(label: "Build", value: AppBuildInfo.label)
            }
        }
    }
    #endif

    // MARK: - Sheet header

    private var sheetHeader: some View {
        HStack {
            Text("设置")
                .font(.system(size: 22, weight: .medium, design: .serif))
                .foregroundStyle(theme.textPrimary)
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

    // MARK: - Primitive components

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

    private var exportErrorPresented: Binding<Bool> {
        Binding(
            get: { exportErrorMessage != nil },
            set: { if !$0 { exportErrorMessage = nil } }
        )
    }

    // MARK: - Data operations

    private func loadMemories() async {
        guard !isLoadingMemories else { return }
        isLoadingMemories = true
        defer { isLoadingMemories = false }
        do {
            struct MemoryItemListDTO: Decodable {
                let items: [ItemDTO]
                struct ItemDTO: Decodable {
                    let id: String
                    let kind: String
                    let key: String?
                    let content: String
                    let scope: [String]
                    let status: String
                    let confirmedByUser: Bool?
                    enum CodingKeys: String, CodingKey {
                        case id, kind, key, content, scope, status
                        case confirmedByUser = "confirmed_by_user"
                    }
                }
            }
            let dto: MemoryItemListDTO = try await APIClient().get(
                "/memory/items",
                query: ["user_id": APIConfig.userID],
                as: MemoryItemListDTO.self
            )
            memories = dto.items.map {
                MemoryItem(id: $0.id, key: $0.key ?? $0.kind, value: $0.content, kind: $0.kind, status: $0.status)
            }
        } catch {
            struct MemoryListDTO: Decodable {
                let memories: [MemoryDTO]
                struct MemoryDTO: Decodable {
                    let id: String
                    let memory_key: String
                    let memory_value: String
                }
            }
            if let dto: MemoryListDTO = try? await APIClient().get(
                "/memory",
                query: ["user_id": APIConfig.userID],
                as: MemoryListDTO.self
            ) {
                memories = dto.memories.map { MemoryItem(id: $0.id, key: $0.memory_key, value: $0.memory_value) }
            }
        }
    }

    private func deleteMemory(id: String) async {
        do {
            try await APIClient().delete("/memory/items/\(id)", query: ["user_id": APIConfig.userID])
        } catch {
            try? await APIClient().delete("/memory/\(id)", query: ["user_id": APIConfig.userID])
        }
        memories.removeAll { $0.id == id }
    }

    private func exportAllMessages() async {
        isExporting = true
        defer { isExporting = false }
        do {
            let messages = try await ChatRepositoryProvider.make().loadMessages()
            shareItems = try ChatMessageExporter.makeExportFiles(
                messages: messages,
                options: .init(companionName: companionName, userID: APIConfig.userID)
            )
            showShareSheet = true
        } catch {
            exportErrorMessage = error.localizedDescription
        }
    }
}

// MARK: - Memory types

struct MemoryItem: Identifiable {
    let id: String
    let key: String
    let value: String
    var kind: String = ""
    var status: String = ""
}

// MARK: - Memory management sheet

private struct MemoryManagementSheet: View {
    @Binding var memories: [MemoryItem]
    let theme: ThemeOption
    let onDelete: (String) async -> Void
    @Environment(\.dismiss) private var dismiss

    var body: some View {
        NavigationStack {
            List {
                if memories.isEmpty {
                    Text("暂时没有保存的记忆。")
                        .foregroundStyle(theme.textLight)
                        .font(.system(size: 14))
                        .listRowBackground(Color.clear)
                } else {
                    ForEach(memories) { item in
                        VStack(alignment: .leading, spacing: 5) {
                            if !item.kind.isEmpty {
                                Text(friendlyKind(item.kind))
                                    .font(.system(size: 10, weight: .medium))
                                    .foregroundStyle(theme.primaryDeep)
                            }
                            Text(item.value)
                                .font(.system(size: 14))
                                .foregroundStyle(theme.textPrimary)
                                .lineLimit(4)
                            Text(friendlyKey(item.key))
                                .font(.system(size: 11))
                                .foregroundStyle(theme.textLight)
                        }
                        .padding(.vertical, 3)
                        .listRowBackground(theme.cardBg)
                    }
                    .onDelete { indexSet in
                        for index in indexSet {
                            let item = memories[index]
                            Task { await onDelete(item.id) }
                        }
                    }
                }
            }
            .listStyle(.insetGrouped)
            .scrollContentBackground(.hidden)
            .background(theme.bg.ignoresSafeArea())
            .navigationTitle("Bellis 的记忆")
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .topBarTrailing) {
                    Button("完成") { dismiss() }.foregroundStyle(theme.primary)
                }
            }
        }
    }

    private func friendlyKind(_ kind: String) -> String {
        switch kind {
        case "fact": return "事实"
        case "preference": return "偏好"
        case "event": return "事件"
        case "profile": return "档案"
        case "emotion": return "情绪"
        default: return kind
        }
    }

    private func friendlyKey(_ key: String) -> String {
        let last = key.split(separator: ".").last.map(String.init) ?? key
        return last.replacingOccurrences(of: "_", with: " ")
    }
}

#Preview {
    SettingsView()
}
