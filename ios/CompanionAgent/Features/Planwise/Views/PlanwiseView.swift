import SwiftUI

struct PlanwiseView: View {
    @AppStorage(ThemeOption.storageKey) private var themeRaw = ThemeOption.blush.rawValue
    private var theme: ThemeOption { ThemeOption(rawValue: themeRaw) ?? .blush }

    @State private var viewModel = PlanwiseViewModel()
    @State private var showAddDirection = false
    @State private var selectedDirection: PlanwiseDirection?

    var body: some View {
        NavigationStack {
            Group {
                if viewModel.isLoading && viewModel.directions.isEmpty {
                    ProgressView().tint(theme.primary)
                        .frame(maxWidth: .infinity, maxHeight: .infinity)
                } else if viewModel.directions.filter({ $0.status != "archived" }).isEmpty {
                    emptyState
                } else {
                    directionList
                }
            }
            .navigationTitle(Brand.Module.plan)
            .navigationBarTitleDisplayMode(.large)
            .toolbar {
                ToolbarItem(placement: .topBarTrailing) {
                    Button { showAddDirection = true } label: {
                        Image(systemName: "plus").foregroundStyle(theme.primary)
                    }
                }
            }
            .background(theme.bg.ignoresSafeArea())
            .navigationDestination(item: $selectedDirection) { dir in
                DirectionDetailView(direction: dir)
            }
        }
        .sheet(isPresented: $showAddDirection) {
            AddDirectionSheet(theme: theme) { direction, meaning in
                Task { await viewModel.createDirection(direction: direction, meaning: meaning) }
            }
            .presentationDragIndicator(.visible)
            .presentationDetents([.medium])
        }
        .task { await viewModel.load() }
        .alert("出错了", isPresented: Binding(
            get: { viewModel.errorMessage != nil },
            set: { if !$0 { viewModel.errorMessage = nil } }
        )) {
            Button("好") { viewModel.errorMessage = nil }
        } message: {
            Text(viewModel.errorMessage ?? "")
        }
    }

    private var emptyState: some View {
        VStack(spacing: 16) {
            Image(systemName: "map").font(.system(size: 44)).foregroundStyle(theme.primary.opacity(0.5))
            Text("还没有方向").font(.system(size: 17, weight: .medium, design: .serif)).foregroundStyle(theme.textPrimary)
            Text("当你想探索一个生活方向时，\n点击右上角 ＋ 开始。\n不需要立刻行动。")
                .font(.system(size: 14)).foregroundStyle(theme.textLight).multilineTextAlignment(.center)
        }
        .frame(maxWidth: .infinity, maxHeight: .infinity).padding()
    }

    private var directionList: some View {
        List {
            let active = viewModel.directions.filter { $0.status == "active" }
            let paused = viewModel.directions.filter { $0.status == "paused" }

            if !active.isEmpty {
                Section("进行中") {
                    ForEach(active) { dir in
                        directionRow(dir)
                    }
                }
            }
            if !paused.isEmpty {
                Section("暂停") {
                    ForEach(paused) { dir in
                        directionRow(dir)
                    }
                }
            }
        }
        .listStyle(.insetGrouped)
        .scrollContentBackground(.hidden)
        .background(theme.bg.ignoresSafeArea())
    }

    private func directionRow(_ dir: PlanwiseDirection) -> some View {
        Button { selectedDirection = dir } label: {
            HStack {
                VStack(alignment: .leading, spacing: 4) {
                    Text(dir.direction)
                        .font(.system(size: 15, weight: .medium, design: .serif))
                        .foregroundStyle(theme.textPrimary)
                    if let meaning = dir.userDefinedMeaning, !meaning.isEmpty {
                        Text(meaning)
                            .font(.system(size: 12))
                            .foregroundStyle(theme.textLight)
                            .lineLimit(1)
                    }
                }
                Spacer()
                Image(systemName: "chevron.right").font(.system(size: 12)).foregroundStyle(theme.textLight)
            }
            .padding(.vertical, 2)
        }
        .listRowBackground(theme.cardBg)
        .swipeActions(edge: .trailing, allowsFullSwipe: false) {
            Button(role: .destructive) {
                Task { await viewModel.delete(dir) }
            } label: { Label("删除", systemImage: "trash") }

            Button {
                Task { await viewModel.archive(dir) }
            } label: { Label("归档", systemImage: "archivebox") }
                .tint(theme.textMid)
        }
    }
}

// MARK: - Add Direction Sheet

private struct AddDirectionSheet: View {
    let theme: ThemeOption
    let onAdd: (String, String?) -> Void
    @Environment(\.dismiss) private var dismiss
    @State private var direction = ""
    @State private var meaning = ""

    var body: some View {
        NavigationStack {
            VStack(alignment: .leading, spacing: 0) {
                VStack(alignment: .leading, spacing: 16) {
                    VStack(alignment: .leading, spacing: 6) {
                        Text("方向").font(.system(size: 11, weight: .medium)).foregroundStyle(theme.textLight).textCase(.uppercase).kerning(1)
                        TextField("例：找到感觉可持续的工作", text: $direction, axis: .vertical)
                            .lineLimit(1...3)
                            .font(.system(size: 15))
                            .foregroundStyle(theme.textPrimary)
                    }
                    VStack(alignment: .leading, spacing: 6) {
                        Text("对你意味着什么（可选）").font(.system(size: 11, weight: .medium)).foregroundStyle(theme.textLight).textCase(.uppercase).kerning(1)
                        TextField("例：不再每天耗尽自己", text: $meaning, axis: .vertical)
                            .lineLimit(1...3)
                            .font(.system(size: 14))
                            .foregroundStyle(theme.textMid)
                    }
                }
                .padding(16)

                Text("方向不是目标，是一个感觉有意义的探索空间。")
                    .font(.system(size: 12)).foregroundStyle(theme.textLight).padding(.horizontal, 16)

                Spacer()

                Button {
                    let t = direction.trimmingCharacters(in: .whitespacesAndNewlines)
                    guard !t.isEmpty else { return }
                    onAdd(t, meaning.trimmingCharacters(in: .whitespacesAndNewlines))
                    dismiss()
                } label: {
                    Text("添加方向")
                        .frame(maxWidth: .infinity)
                        .font(.system(size: 15, weight: .medium))
                        .foregroundStyle(.white)
                        .padding(.vertical, 13)
                        .background(direction.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty ? theme.primary.opacity(0.4) : theme.primary)
                        .clipShape(RoundedRectangle(cornerRadius: 13))
                }
                .disabled(direction.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty)
                .padding(16)
            }
            .background(theme.bg.ignoresSafeArea())
            .navigationTitle("新方向")
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .topBarLeading) {
                    Button("取消") { dismiss() }.foregroundStyle(theme.textMid)
                }
            }
        }
    }
}

// MARK: - Direction Detail

struct DirectionDetailView: View {
    let direction: PlanwiseDirection
    @AppStorage(ThemeOption.storageKey) private var themeRaw = ThemeOption.blush.rawValue
    private var theme: ThemeOption { ThemeOption(rawValue: themeRaw) ?? .blush }

    @State private var viewModel: DirectionDetailViewModel
    @State private var showReflection: PlanwiseExperiment?
    @State private var reflectionText = ""

    init(direction: PlanwiseDirection) {
        self.direction = direction
        _viewModel = State(initialValue: DirectionDetailViewModel(direction: direction))
    }

    var body: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 20) {
                if let meaning = direction.userDefinedMeaning, !meaning.isEmpty {
                    meaningCard(meaning)
                }

                if viewModel.isSuggesting {
                    HStack { Spacer(); ProgressView().tint(theme.primary); Spacer() }
                } else if !viewModel.suggestions.isEmpty {
                    suggestionsSection
                } else {
                    getSuggestionsButton
                }

                if !viewModel.experiments.isEmpty {
                    experimentsSection
                }
            }
            .padding(16)
        }
        .navigationTitle(direction.direction)
        .navigationBarTitleDisplayMode(.inline)
        .background(theme.bg.ignoresSafeArea())
        .task { await viewModel.load() }
        .sheet(item: $showReflection) { exp in
            ReflectionAfterExperimentSheet(experiment: exp, theme: theme) { text in
                Task { await viewModel.markDone(exp, reflection: text.isEmpty ? nil : text) }
            }
            .presentationDragIndicator(.visible)
            .presentationDetents([.medium])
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

    private func meaningCard(_ meaning: String) -> some View {
        VStack(alignment: .leading, spacing: 4) {
            Text("对我意味着").font(.system(size: 10, weight: .medium)).foregroundStyle(theme.textLight).textCase(.uppercase).kerning(1)
            Text(meaning).font(.system(size: 14, design: .serif)).foregroundStyle(theme.textMid).italic()
        }
        .padding(14)
        .frame(maxWidth: .infinity, alignment: .leading)
        .background(theme.primaryFaint)
        .clipShape(RoundedRectangle(cornerRadius: 13))
    }

    private var getSuggestionsButton: some View {
        Button { Task { await viewModel.loadSuggestions() } } label: {
            HStack {
                Image(systemName: "sparkles")
                Text("获取小步建议")
            }
            .font(.system(size: 14))
            .foregroundStyle(theme.primaryDeep)
            .frame(maxWidth: .infinity)
            .padding(.vertical, 12)
            .background(theme.primaryFaint)
            .clipShape(RoundedRectangle(cornerRadius: 12))
        }
    }

    private var suggestionsSection: some View {
        VStack(alignment: .leading, spacing: 10) {
            Text("温和的选项").font(.system(size: 11, weight: .medium)).foregroundStyle(theme.textLight).textCase(.uppercase).kerning(1)
            Text("以下都是可选的。你可以试一个，也可以什么都不做。")
                .font(.system(size: 12)).foregroundStyle(theme.textLight)
            ForEach(viewModel.suggestions, id: \.description) { s in
                Button { Task { await viewModel.addExperiment(description: s.description) } } label: {
                    HStack(alignment: .top, spacing: 10) {
                        Image(systemName: "plus.circle").font(.system(size: 14)).foregroundStyle(theme.primary).padding(.top, 1)
                        Text(s.description).font(.system(size: 14)).foregroundStyle(theme.textPrimary).multilineTextAlignment(.leading)
                        Spacer()
                    }
                    .padding(12)
                    .background(theme.cardBg)
                    .clipShape(RoundedRectangle(cornerRadius: 12))
                    .overlay(RoundedRectangle(cornerRadius: 12).stroke(theme.border, lineWidth: 1))
                }
                .buttonStyle(.plain)
            }
        }
    }

    private var experimentsSection: some View {
        VStack(alignment: .leading, spacing: 10) {
            Text("我的实验").font(.system(size: 11, weight: .medium)).foregroundStyle(theme.textLight).textCase(.uppercase).kerning(1)
            ForEach(viewModel.experiments) { exp in
                experimentCard(exp)
            }
        }
    }

    private func experimentCard(_ exp: PlanwiseExperiment) -> some View {
        VStack(alignment: .leading, spacing: 8) {
            HStack(alignment: .top) {
                statusIcon(exp.status)
                Text(exp.description).font(.system(size: 14)).foregroundStyle(theme.textPrimary).fixedSize(horizontal: false, vertical: true)
                Spacer()
            }
            if let r = exp.reflection {
                Text("「\(r)」").font(.system(size: 12)).foregroundStyle(theme.textMid).italic().padding(.leading, 22)
            }
            if exp.status == "not_started" {
                HStack(spacing: 8) {
                    Button { showReflection = exp } label: {
                        Text("完成了").font(.system(size: 12)).foregroundStyle(theme.primaryDeep)
                            .padding(.horizontal, 10).padding(.vertical, 5).background(theme.primaryFaint).clipShape(Capsule())
                    }
                    Button { Task { await viewModel.skip(exp) } } label: {
                        Text("跳过").font(.system(size: 12)).foregroundStyle(theme.textLight)
                            .padding(.horizontal, 10).padding(.vertical, 5).background(theme.cardBg).clipShape(Capsule())
                            .overlay(Capsule().stroke(theme.border, lineWidth: 1))
                    }
                }
                .padding(.leading, 22)
            }
        }
        .padding(12)
        .background(theme.cardBg)
        .clipShape(RoundedRectangle(cornerRadius: 12))
        .overlay(RoundedRectangle(cornerRadius: 12).stroke(theme.border, lineWidth: 1))
    }

    private func statusIcon(_ status: String) -> some View {
        let (icon, color): (String, Color) = {
            switch status {
            case "done":       return ("checkmark.circle.fill", theme.primary)
            case "skipped":    return ("minus.circle", theme.textLight)
            case "in_progress": return ("circle.dotted", theme.primaryDeep)
            default:           return ("circle", theme.border)
            }
        }()
        return Image(systemName: icon).font(.system(size: 15)).foregroundStyle(color)
    }
}

// MARK: - Reflection after experiment

private struct ReflectionAfterExperimentSheet: View {
    let experiment: PlanwiseExperiment
    let theme: ThemeOption
    let onDone: (String) -> Void
    @Environment(\.dismiss) private var dismiss
    @State private var text = ""

    var body: some View {
        NavigationStack {
            VStack(alignment: .leading, spacing: 16) {
                Text("这个实验感觉怎么样？")
                    .font(.system(size: 16, design: .serif)).foregroundStyle(theme.textPrimary)
                Text(experiment.description)
                    .font(.system(size: 13)).foregroundStyle(theme.textMid).italic()
                TextField("随手记一句（可选）", text: $text, axis: .vertical)
                    .lineLimit(2...6).font(.system(size: 14)).foregroundStyle(theme.textPrimary)
                    .padding(12).background(theme.cardBg).clipShape(RoundedRectangle(cornerRadius: 12))
                    .overlay(RoundedRectangle(cornerRadius: 12).stroke(theme.border, lineWidth: 1))
                Spacer()
                Button {
                    onDone(text)
                    dismiss()
                } label: {
                    Text("标记完成")
                        .frame(maxWidth: .infinity).font(.system(size: 15, weight: .medium)).foregroundStyle(.white)
                        .padding(.vertical, 13).background(theme.primary).clipShape(RoundedRectangle(cornerRadius: 13))
                }
            }
            .padding(16)
            .background(theme.bg.ignoresSafeArea())
            .navigationTitle("完成实验").navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .topBarLeading) {
                    Button("取消") { dismiss() }.foregroundStyle(theme.textMid)
                }
            }
        }
    }
}

#Preview {
    PlanwiseView()
}
