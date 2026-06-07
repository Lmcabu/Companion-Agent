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
    @AppStorage(ThemeOption.storageKey) private var themeRaw = ThemeOption.blush.rawValue
    @Environment(\.dismiss) private var dismiss
    private var theme: ThemeOption { ThemeOption(rawValue: themeRaw) ?? .blush }

    private let faces: [(emoji: String, label: String)] = [
        ("😔", "很难过"),
        ("😕", "有点低落"),
        ("😐", "还好"),
        ("🙂", "不错"),
        ("😊", "很开心"),
    ]

    var body: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 0) {
                // Title
                VStack(alignment: .leading, spacing: 2) {
                    Text("心情")
                        .font(.system(size: 22, weight: .medium, design: .serif))
                        .foregroundStyle(theme.textPrimary)
                    Text("今天感觉怎么样？")
                        .font(.system(size: 13))
                        .foregroundStyle(theme.textLight)
                }
                .padding(.horizontal, 16)
                .padding(.top, 20)
                .padding(.bottom, 16)

                // Mood face selector
                moodFaceCard

                // Pickers
                pickerCard

                // Note
                noteCard

                // Save button
                saveButton
                    .padding(.horizontal, 16)
                    .padding(.top, 12)

                // Recent entry
                if viewModel.isLoading && viewModel.latestEntry == nil {
                    ProgressView().tint(theme.primary)
                        .frame(maxWidth: .infinity)
                        .padding(.top, 20)
                } else if let entry = viewModel.latestEntry {
                    recentCard(entry)
                }

                Spacer(minLength: 32)
            }
        }
        .background(theme.bg.ignoresSafeArea())
        .task { await viewModel.loadLatest() }
        .safeAreaInset(edge: .top) {
            HStack {
                Spacer()
                Button { dismiss() } label: {
                    Image(systemName: "xmark.circle.fill")
                        .font(.system(size: 22))
                        .foregroundStyle(theme.textLight)
                        .padding([.top, .trailing], 16)
                }
            }
            .background(theme.bg)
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

    // MARK: - Cards

    private var moodFaceCard: some View {
        VStack(spacing: 10) {
            Text("选一个最接近的")
                .font(.system(size: 10, weight: .medium))
                .foregroundStyle(theme.textLight)
                .kerning(1)
                .textCase(.uppercase)
                .frame(maxWidth: .infinity, alignment: .leading)

            HStack(spacing: 0) {
                ForEach(Array(faces.enumerated()), id: \.offset) { index, face in
                    let score = index + 1
                    let selected = viewModel.moodScore == score

                    Button {
                        withAnimation(.spring(response: 0.25)) {
                            viewModel.moodScore = score
                        }
                    } label: {
                        Text(face.emoji)
                            .font(.system(size: 30))
                            .frame(maxWidth: .infinity)
                            .padding(.vertical, 8)
                            .background(selected ? theme.primaryFaint : Color.clear)
                            .overlay(
                                Circle()
                                    .stroke(selected ? theme.primary : Color.clear, lineWidth: 1.5)
                                    .padding(2)
                            )
                            .clipShape(Circle())
                            .scaleEffect(selected ? 1.12 : 1.0)
                    }
                }
            }

            Divider().overlay(theme.border)

            HStack {
                Spacer()
                VStack(spacing: 2) {
                    Text("\(viewModel.moodScore)")
                        .font(.system(size: 28, weight: .medium, design: .serif))
                        .foregroundStyle(theme.textPrimary)
                    Text(faces[viewModel.moodScore - 1].label)
                        .font(.system(size: 12))
                        .foregroundStyle(theme.textMid)
                }
                Spacer()
            }
            .padding(.top, 4)
        }
        .padding(15)
        .background(theme.cardBg)
        .clipShape(RoundedRectangle(cornerRadius: 16))
        .overlay(RoundedRectangle(cornerRadius: 16).stroke(theme.border, lineWidth: 1))
        .padding(.horizontal, 16)
        .padding(.bottom, 10)
    }

    private var pickerCard: some View {
        VStack(spacing: 0) {
            pickerRow(label: viewModel.moodScore <= 3 ? "焦虑来源" : "心情来源") {
                Picker("", selection: $viewModel.anxietySource) {
                    ForEach(AnxietySource.allCases) { s in
                        Text(s.label).tag(s)
                    }
                }
                .labelsHidden()
            }
            Divider().overlay(theme.border).padding(.leading, 14)
            pickerRow(label: "想要的支持") {
                Picker("", selection: $viewModel.desiredSupport) {
                    ForEach(DesiredSupport.allCases) { s in
                        Text(s.label).tag(s)
                    }
                }
                .labelsHidden()
            }
        }
        .background(theme.cardBg)
        .clipShape(RoundedRectangle(cornerRadius: 16))
        .overlay(RoundedRectangle(cornerRadius: 16).stroke(theme.border, lineWidth: 1))
        .padding(.horizontal, 16)
        .padding(.bottom, 10)
    }

    @ViewBuilder
    private func pickerRow<Content: View>(label: String, @ViewBuilder content: () -> Content) -> some View {
        HStack {
            Text(label)
                .font(.system(size: 14))
                .foregroundStyle(theme.textPrimary)
            Spacer()
            content()
                .font(.system(size: 13))
                .foregroundStyle(theme.primaryDeep)
        }
        .padding(.horizontal, 14)
        .padding(.vertical, 2)
    }

    private var noteCard: some View {
        VStack(alignment: .leading, spacing: 6) {
            Text("随手记一句（可选）")
                .font(.system(size: 10, weight: .medium))
                .foregroundStyle(theme.textLight)
                .kerning(1)
                .textCase(.uppercase)

            TextField("今天…", text: $viewModel.note, axis: .vertical)
                .lineLimit(2...5)
                .font(.system(size: 14))
                .foregroundStyle(theme.textPrimary)
        }
        .padding(14)
        .background(theme.cardBg)
        .clipShape(RoundedRectangle(cornerRadius: 16))
        .overlay(RoundedRectangle(cornerRadius: 16).stroke(theme.border, lineWidth: 1))
        .padding(.horizontal, 16)
        .padding(.bottom, 2)
    }

    private var saveButton: some View {
        Button {
            Task { await viewModel.saveEntry() }
        } label: {
            HStack {
                Spacer()
                if viewModel.isSaving {
                    ProgressView().tint(.white)
                } else if viewModel.savedConfirmation {
                    Label("已保存", systemImage: "checkmark.circle.fill")
                        .foregroundStyle(.white)
                } else {
                    Text("保存心情记录")
                        .foregroundStyle(.white)
                        .fontWeight(.medium)
                }
                Spacer()
            }
            .font(.system(size: 15))
            .padding(.vertical, 13)
            .background(viewModel.savedConfirmation ? theme.primaryDeep : theme.primary)
            .clipShape(RoundedRectangle(cornerRadius: 13))
        }
        .disabled(viewModel.isSaving)
        .animation(.easeInOut(duration: 0.2), value: viewModel.savedConfirmation)
    }

    @ViewBuilder
    private func recentCard(_ entry: MoodEntry) -> some View {
        VStack(alignment: .leading, spacing: 6) {
            Text("最近一次")
                .font(.system(size: 10, weight: .medium))
                .foregroundStyle(theme.textLight)
                .kerning(1)
                .textCase(.uppercase)

            Text("\(entry.moodScore) · \(entry.scoreLabel)")
                .font(.system(size: 15, weight: .medium, design: .serif))
                .foregroundStyle(theme.textPrimary)

            Text("来源：\(entry.anxietySource.label) · 支持：\(entry.desiredSupport.label)")
                .font(.system(size: 12))
                .foregroundStyle(theme.textMid)

            if !entry.note.isEmpty {
                Text("\"\(entry.note)\"")
                    .font(.system(size: 13))
                    .italic()
                    .foregroundStyle(theme.textMid)
            }

            Text(entry.createdAt.formatted(date: .abbreviated, time: .shortened))
                .font(.system(size: 11))
                .foregroundStyle(theme.textLight)
        }
        .padding(13)
        .frame(maxWidth: .infinity, alignment: .leading)
        .background(theme.primaryFaint)
        .clipShape(RoundedRectangle(cornerRadius: 13))
        .overlay(RoundedRectangle(cornerRadius: 13).stroke(theme.border, lineWidth: 1))
        .padding(.horizontal, 16)
        .padding(.top, 12)
    }
}

#Preview {
    MoodViewContent()
}
