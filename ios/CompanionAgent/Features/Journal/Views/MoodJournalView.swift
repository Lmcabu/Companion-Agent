import SwiftUI

struct MoodJournalView: View {
    @AppStorage(ThemeOption.storageKey) private var themeRaw = ThemeOption.blush.rawValue
    private var theme: ThemeOption { ThemeOption(rawValue: themeRaw) ?? .blush }

    @State private var viewModel = MoodTimelineViewModel()
    @State private var showNewEntry = false
    @State private var patternSummary: String?
    @State private var patternLoaded = false

    var body: some View {
        NavigationStack {
            Group {
                if viewModel.isLoading && viewModel.entries.isEmpty {
                    ProgressView().tint(theme.primary)
                        .frame(maxWidth: .infinity, maxHeight: .infinity)
                } else if viewModel.entries.isEmpty {
                    emptyState
                } else {
                    entryList
                }
            }
            .navigationTitle(Brand.Module.journal)
            .navigationBarTitleDisplayMode(.large)
            .toolbar {
                ToolbarItem(placement: .topBarTrailing) {
                    Button {
                        showNewEntry = true
                    } label: {
                        Image(systemName: "plus")
                            .foregroundStyle(theme.primary)
                    }
                }
            }
            .background(theme.bg.ignoresSafeArea())
        }
        .sheet(isPresented: $showNewEntry) {
            MoodView()
                .presentationDragIndicator(.visible)
                .onDisappear {
                    Task { await viewModel.loadHistory() }
                }
        }
        .task {
            await viewModel.loadHistory()
            await loadPattern()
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

    // MARK: - Pattern

    private func loadPattern() async {
        guard viewModel.entries.count >= 5, !patternLoaded else { return }
        patternLoaded = true
        do {
            struct PatternDTO: Decodable {
                let has_pattern: Bool
                let summary: String?
            }
            let dto: PatternDTO = try await APIClient().get(
                "/mood/patterns",
                query: ["user_id": APIConfig.userID],
                as: PatternDTO.self
            )
            if dto.has_pattern { patternSummary = dto.summary }
        } catch {}
    }

    private var emptyState: some View {
        VStack(spacing: 16) {
            Image(systemName: "heart.text.square")
                .font(.system(size: 44))
                .foregroundStyle(theme.primary.opacity(0.5))
            Text("还没有记录")
                .font(.system(size: 17, weight: .medium, design: .serif))
                .foregroundStyle(theme.textPrimary)
            Text("点击右上角＋，记录现在的感受")
                .font(.system(size: 14))
                .foregroundStyle(theme.textLight)
                .multilineTextAlignment(.center)
        }
        .frame(maxWidth: .infinity, maxHeight: .infinity)
        .padding()
    }

    private var entryList: some View {
        List {
            if let summary = patternSummary {
                Section {
                    HStack(alignment: .top, spacing: 10) {
                        Image(systemName: "eye").font(.system(size: 13)).foregroundStyle(theme.primary).padding(.top, 1)
                        VStack(alignment: .leading, spacing: 4) {
                            Text("观察到的模式").font(.system(size: 10, weight: .medium)).foregroundStyle(theme.textLight).textCase(.uppercase).kerning(1)
                            Text(summary).font(.system(size: 13)).foregroundStyle(theme.textMid)
                            Text("这只是一个观察，不是结论。").font(.system(size: 11)).foregroundStyle(theme.textLight)
                        }
                    }
                    .padding(.vertical, 4)
                }
                .listRowBackground(theme.primaryFaint)
            }

            ForEach(viewModel.entries) { entry in
                MoodEntryRow(entry: entry, theme: theme)
                    .listRowBackground(theme.cardBg)
                    .listRowSeparatorTint(theme.border)
            }
            .onDelete { indexSet in
                for index in indexSet {
                    let entry = viewModel.entries[index]
                    Task { await viewModel.deleteEntry(entry) }
                }
            }
        }
        .listStyle(.insetGrouped)
        .scrollContentBackground(.hidden)
        .background(theme.bg.ignoresSafeArea())
    }
}

private struct MoodEntryRow: View {
    let entry: MoodEntry
    let theme: ThemeOption

    private let emojis = ["😔", "😕", "😐", "🙂", "😊"]

    var body: some View {
        HStack(alignment: .top, spacing: 12) {
            Text(emojis[max(0, min(entry.moodScore - 1, 4))])
                .font(.system(size: 28))

            VStack(alignment: .leading, spacing: 3) {
                HStack {
                    Text(entry.scoreLabel)
                        .font(.system(size: 14, weight: .medium))
                        .foregroundStyle(theme.textPrimary)
                    Spacer()
                    Text(entry.createdAt.formatted(date: .abbreviated, time: .omitted))
                        .font(.system(size: 11))
                        .foregroundStyle(theme.textLight)
                }

                Text("\(entry.anxietySource.label) · \(entry.desiredSupport.label)")
                    .font(.system(size: 12))
                    .foregroundStyle(theme.textMid)

                if !entry.note.isEmpty {
                    Text(entry.note)
                        .font(.system(size: 13))
                        .foregroundStyle(theme.textMid)
                        .lineLimit(2)
                        .padding(.top, 2)
                }
            }
        }
        .padding(.vertical, 4)
    }
}

#Preview {
    MoodJournalView()
}
