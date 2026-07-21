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
    @State private var memories: [MemoryItem] = []
    @State private var isLoadingMemories = false
    @State private var showMemories = false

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
                sectionHeader("连接")
                card {
                    infoRow(label: "用户 ID", value: APIConfig.userID)
                    cardDivider
                    infoRow(label: "时区", value: TimeZone.current.identifier)
                    #if DEBUG
                    cardDivider
                    settingsField(
                        label: "API 地址 (Debug)",
                        placeholder: APIConfig.defaultBaseURLString,
                        text: $apiBaseURLOverride,
                        keyboardType: .URL
                    )
                    cardDivider
                    settingsField(label: "覆盖用户 ID", placeholder: APIConfig.defaultUserID, text: $apiUserID, isMonospaced: true)
                    cardDivider
                    infoRow(label: "当前 API", value: APIConfig.baseURL.absoluteString)
                    #endif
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

                #if DEBUG
                // MARK: Debug
                sectionHeader("调试")
                card {
                    toggleRow(label: "本地模拟聊天", isOn: $useMockChat)
                    cardDivider
                    toggleRow(label: "心情仅保存本机", isOn: $useLocalMood)
                }
                #endif

                // MARK: Memory
                sectionHeader("记忆管理")
                card {
                    Button {
                        showMemories = true
                        Task { await loadMemories() }
                    } label: {
                        HStack {
                            Label("Bellis remembers", systemImage: "brain")
                                .font(.system(size: 14))
                                .foregroundStyle(theme.textPrimary)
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
                }

                // MARK: About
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
                        cardDivider
                        infoRow(label: "Build", value: AppBuildInfo.label)
                    }
                }

                Spacer(minLength: 40)
            }
        }
        .background(theme.bg.ignoresSafeArea())
        .sheet(isPresented: $showShareSheet) {
            ActivityShareSheet(items: shareItems)
        }
        .sheet(isPresented: $showMemories) {
            MemoryManagementSheet(memories: $memories, theme: theme) { memoryId in
                await deleteMemory(id: memoryId)
            }
            .presentationDragIndicator(.visible)
        }
        .alert("导出失败", isPresented: exportErrorPresented) {
            Button("好", role: .cancel) { exportErrorMessage = nil }
        } message: {
            Text(exportErrorMessage ?? "")
        }
        .task {
            await TimezoneSync.syncIfNeeded()
        }
    }

    private var exportErrorPresented: Binding<Bool> {
        Binding(
            get: { exportErrorMessage != nil },
            set: { if !$0 { exportErrorMessage = nil } }
        )
    }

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
                MemoryItem(
                    id: $0.id,
                    key: $0.key ?? $0.kind,
                    value: $0.content,
                    kind: $0.kind,
                    status: $0.status,
                    scope: $0.scope.joined(separator: ", ")
                )
            }
        } catch {
            // Fallback to legacy key/value list if items endpoint unavailable.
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
                memories = dto.memories.map {
                    MemoryItem(id: $0.id, key: $0.memory_key, value: $0.memory_value)
                }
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

// MARK: - Memory types

struct MemoryItem: Identifiable {
    let id: String
    let key: String
    let value: String
    var kind: String = ""
    var status: String = ""
    var scope: String = ""
}

private struct MemoryManagementSheet: View {
    @Binding var memories: [MemoryItem]
    let theme: ThemeOption
    let onDelete: (String) async -> Void
    @Environment(\.dismiss) private var dismiss

    var body: some View {
        NavigationStack {
            List {
                if memories.isEmpty {
                    Text("No saved memories yet")
                        .foregroundStyle(theme.textLight)
                        .font(.system(size: 14))
                        .listRowBackground(Color.clear)
                } else {
                    ForEach(memories) { item in
                        VStack(alignment: .leading, spacing: 4) {
                            HStack(spacing: 8) {
                                if !item.kind.isEmpty {
                                    Text(item.kind)
                                        .font(.system(size: 10, weight: .medium))
                                        .foregroundStyle(theme.primaryDeep)
                                }
                                if !item.status.isEmpty {
                                    Text(item.status)
                                        .font(.system(size: 10))
                                        .foregroundStyle(theme.textLight)
                                }
                                Spacer()
                            }
                            Text(item.key)
                                .font(.system(size: 11, design: .monospaced))
                                .foregroundStyle(theme.textLight)
                            Text(item.value)
                                .font(.system(size: 13))
                                .foregroundStyle(theme.textPrimary)
                                .lineLimit(4)
                            if !item.scope.isEmpty {
                                Text("scope: \(item.scope)")
                                    .font(.system(size: 10))
                                    .foregroundStyle(theme.textLight)
                            }
                        }
                        .padding(.vertical, 2)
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
            .navigationTitle("Bellis remembers")
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .topBarTrailing) {
                    Button("Done") { dismiss() }.foregroundStyle(theme.primary)
                }
            }
        }
    }
}

#Preview {
    SettingsView()
}
