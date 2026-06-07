import SwiftUI

struct ProfileView: View {
    @State private var vm = ProfileViewModel()

    var body: some View {
        NavigationStack {
            Form {
                identitySection
                styleSection
                emotionalSection
                codingSection

                Section {
                    Button(action: { Task { await vm.save() } }) {
                        HStack {
                            Spacer()
                            if vm.isSaving {
                                ProgressView()
                            } else if vm.savedConfirmation {
                                Label("已保存", systemImage: "checkmark.circle.fill")
                                    .foregroundStyle(.green)
                            } else {
                                Text("保存")
                                    .fontWeight(.semibold)
                            }
                            Spacer()
                        }
                    }
                    .disabled(vm.isSaving)
                }
            }
            .navigationTitle("我的档案")
            .task { await vm.load() }
            .overlay {
                if vm.isLoading {
                    ProgressView("加载中…")
                        .padding()
                        .background(.regularMaterial, in: RoundedRectangle(cornerRadius: 12))
                }
            }
            .alert("出错了", isPresented: Binding(
                get: { vm.errorMessage != nil },
                set: { if !$0 { vm.errorMessage = nil } }
            )) {
                Button("好") { vm.errorMessage = nil }
            } message: {
                Text(vm.errorMessage ?? "")
            }
        }
    }

    // MARK: - Sections

    private var identitySection: some View {
        Section {
            memoryField(
                label: "主称呼",
                placeholder: "例：老婆、宝贝、Daisy",
                text: $vm.preferredAddress,
                hint: "AI 在每次对话中默认用这个称呼你"
            )
            memoryField(
                label: "称呼列表",
                placeholder: "例：老婆, 宝宝, 老公的人",
                text: $vm.preferredNames,
                hint: "多个称呼用逗号分隔，开启「AI 自由切换」后生效"
            )
            Toggle(isOn: $vm.useDynamicName) {
                VStack(alignment: .leading, spacing: 2) {
                    Text("AI 自由切换称呼")
                        .font(.subheadline)
                    Text("开启后 AI 会在称呼列表中自然变换，关闭则固定用主称呼")
                        .font(.caption)
                        .foregroundStyle(.secondary)
                }
            }
            .disabled(vm.preferredNames.trimmingCharacters(in: .whitespaces).isEmpty)
            memoryField(
                label: "语言偏好",
                placeholder: "例：中文优先，英文用于技术场景",
                text: $vm.languagePreference,
                hint: "AI 默认使用的语言风格"
            )
        } header: {
            Label("称呼与身份", systemImage: "person.circle")
        }
    }

    private var styleSection: some View {
        Section {
            memoryEditor(
                label: "默认风格",
                text: $vm.defaultStyle,
                hint: "AI 说话的基本语气和态度"
            )
            memoryEditor(
                label: "回复长度",
                text: $vm.responseLengthDefault,
                hint: "AI 回复的长短偏好，例：简短 2-3 句 / 可以展开说"
            )
        } header: {
            Label("AI 对话风格", systemImage: "sparkles")
        }
    }

    private var emotionalSection: some View {
        Section {
            memoryEditor(
                label: "优先方式",
                text: $vm.emotionalPrimaryNeed,
                hint: "当你情绪低落时，AI 应该怎么回应你"
            )
        } header: {
            Label("情感支持", systemImage: "heart")
        }
    }

    private var codingSection: some View {
        Section {
            memoryEditor(
                label: "教学风格",
                text: $vm.codingStyle,
                hint: "AI 帮你学编程时的方式，例：先给答案再解释 / 引导我自己想"
            )
        } header: {
            Label("编程助手", systemImage: "chevron.left.forwardslash.chevron.right")
        }
    }

    // MARK: - Reusable components

    @ViewBuilder
    private func memoryField(
        label: String,
        placeholder: String,
        text: Binding<String>,
        hint: String
    ) -> some View {
        VStack(alignment: .leading, spacing: 4) {
            Text(label)
                .font(.subheadline)
                .foregroundStyle(.secondary)
            TextField(placeholder, text: text, axis: .vertical)
                .lineLimit(1...3)
            Text(hint)
                .font(.caption)
                .foregroundStyle(.tertiary)
        }
        .padding(.vertical, 2)
    }

    @ViewBuilder
    private func memoryEditor(
        label: String,
        text: Binding<String>,
        hint: String
    ) -> some View {
        VStack(alignment: .leading, spacing: 4) {
            Text(label)
                .font(.subheadline)
                .foregroundStyle(.secondary)
            TextEditor(text: text)
                .frame(minHeight: 72)
                .font(.body)
            Text(hint)
                .font(.caption)
                .foregroundStyle(.tertiary)
        }
        .padding(.vertical, 2)
    }
}

#Preview {
    ProfileView()
}
