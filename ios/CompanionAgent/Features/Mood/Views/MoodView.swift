import SwiftUI

struct MoodView: View {
    @AppStorage("use_local_mood") private var useLocalMood = false

    var body: some View {
        MoodViewContent()
            .id(useLocalMood)
    }
}

private struct MoodViewContent: View {
    @State private var viewModel = MoodViewModel()

    var body: some View {
        NavigationStack {
            Form {
                Section("今天心情怎么样？") {
                    Stepper(
                        "心情分数：\(viewModel.moodScore)（\(scoreHint(viewModel.moodScore))）",
                        value: $viewModel.moodScore,
                        in: 1 ... 5
                    )

                    Picker(viewModel.moodScore <= 3 ? "焦虑来源" : "心情来源", selection: $viewModel.anxietySource) {
                        ForEach(AnxietySource.allCases) { source in
                            Text(source.label).tag(source)
                        }
                    }

                    Picker("想要的支持", selection: $viewModel.desiredSupport) {
                        ForEach(DesiredSupport.allCases) { support in
                            Text(support.label).tag(support)
                        }
                    }

                    TextField("想记一句的话（可选）", text: $viewModel.note, axis: .vertical)
                        .lineLimit(2 ... 5)
                }

                Section {
                    Button {
                        Task { await viewModel.saveEntry() }
                    } label: {
                        if viewModel.isSaving {
                            HStack {
                                ProgressView()
                                Text("保存中…")
                            }
                        } else {
                            Text("保存心情记录")
                        }
                    }
                    .disabled(viewModel.isSaving)

                    if viewModel.savedConfirmation {
                        Text("已保存")
                            .foregroundStyle(.green)
                    }

                    if let errorMessage = viewModel.errorMessage {
                        Text(errorMessage)
                            .font(.caption)
                            .foregroundStyle(.red)
                    }
                }

                if viewModel.isLoading && viewModel.latestEntry == nil {
                    Section {
                        ProgressView("加载中…")
                    }
                } else if let entry = viewModel.latestEntry {
                    Section("最近一次记录") {
                        VStack(alignment: .leading, spacing: 4) {
                            Text("分数 \(entry.moodScore) · \(entry.scoreLabel)")
                                .font(.headline)
                            Text("来源：\(entry.anxietySource.label) · 支持：\(entry.desiredSupport.label)")
                                .font(.subheadline)
                                .foregroundStyle(.secondary)
                            if !entry.note.isEmpty {
                                Text(entry.note)
                                    .font(.subheadline)
                            }
                            Text(entry.createdAt.formatted(date: .abbreviated, time: .shortened))
                                .font(.caption)
                                .foregroundStyle(.tertiary)
                        }
                    }
                }
            }
            .navigationTitle("心情")
            .task {
                await viewModel.loadLatest()
            }
        }
    }

    private func scoreHint(_ score: Int) -> String {
        switch score {
        case 1: return "很低"
        case 2: return "偏低"
        case 3: return "一般"
        case 4: return "不错"
        case 5: return "很好"
        default: return ""
        }
    }
}

#Preview {
    MoodViewContent()
}
