import SwiftUI

struct ProfileView: View {
    @State private var vm = ProfileViewModel()
    @Environment(\.dismiss) private var dismiss
    @AppStorage(ThemeOption.storageKey) private var themeRaw = ThemeOption.blush.rawValue
    private var theme: ThemeOption { ThemeOption(rawValue: themeRaw) ?? .blush }

    var body: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 0) {
                sheetHeader

                sectionHeader("称呼与身份", icon: "person.circle")
                card {
                    fieldRow(label: "AI 叫你", placeholder: "例：老婆", hint: "主称呼；平时会换成宝宝、宝贝等甜甜叫法轮换", text: $vm.preferredAddress)
                    cardDivider
                    fieldRow(label: "语言偏好", placeholder: "例：中文优先，技术内容用英文", hint: nil, text: $vm.languagePreference)
                }

                sectionHeader("AI 对话风格", icon: "sparkles")
                card {
                    editorRow(label: "默认语气", hint: "AI 说话的基本态度和风格", text: $vm.defaultStyle)
                    cardDivider
                    editorRow(label: "回复长度", hint: "AI 回复的长短偏好", text: $vm.responseLengthDefault)
                }

                sectionHeader("情感支持", icon: "heart")
                card {
                    editorRow(label: "支持方式", hint: "情绪低落时 AI 优先怎么回应你", text: $vm.emotionalPrimaryNeed)
                }

                sectionHeader("编程助手", icon: "chevron.left.forwardslash.chevron.right")
                card {
                    editorRow(label: "教学风格", hint: "AI 帮你学编程时的方式", text: $vm.codingStyle)
                }

                saveButton
                    .padding(.horizontal, 16)
                    .padding(.top, 16)

                Spacer(minLength: 40)
            }
        }
        .background(theme.bg.ignoresSafeArea())
        .task { await vm.load() }
        .overlay {
            if vm.isLoading {
                ProgressView()
                    .tint(theme.primary)
                    .padding(20)
                    .background(theme.cardBg, in: RoundedRectangle(cornerRadius: 14))
                    .shadow(color: .black.opacity(0.08), radius: 12)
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

    // MARK: - Sheet header

    private var sheetHeader: some View {
        HStack {
            VStack(alignment: .leading, spacing: 2) {
                Text("档案")
                    .font(.system(size: 22, weight: .medium, design: .serif))
                    .foregroundStyle(theme.textPrimary)
                Text("AI 会记住这些，每次对话都生效")
                    .font(.system(size: 12))
                    .foregroundStyle(theme.textLight)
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

    // MARK: - Section header

    private func sectionHeader(_ title: String, icon: String) -> some View {
        Label(title, systemImage: icon)
            .font(.system(size: 11, weight: .medium))
            .foregroundStyle(theme.textLight)
            .textCase(.uppercase)
            .kerning(0.5)
            .padding(.horizontal, 16)
            .padding(.top, 18)
            .padding(.bottom, 6)
    }

    // MARK: - Card wrapper

    @ViewBuilder
    private func card<Content: View>(@ViewBuilder content: () -> Content) -> some View {
        VStack(spacing: 0) {
            content()
        }
        .background(theme.cardBg)
        .clipShape(RoundedRectangle(cornerRadius: 14))
        .overlay(RoundedRectangle(cornerRadius: 14).stroke(theme.border, lineWidth: 1))
        .padding(.horizontal, 16)
    }

    private var cardDivider: some View {
        Rectangle().fill(theme.border).frame(height: 0.5).padding(.leading, 14)
    }

    // MARK: - Field rows

    @ViewBuilder
    private func fieldRow(label: String, placeholder: String, hint: String?, text: Binding<String>) -> some View {
        VStack(alignment: .leading, spacing: 5) {
            Text(label)
                .font(.system(size: 12, weight: .medium))
                .foregroundStyle(theme.textLight)
                .textCase(.uppercase)
                .kerning(0.4)
            TextField(placeholder, text: text, axis: .vertical)
                .lineLimit(1...3)
                .font(.system(size: 14))
                .foregroundStyle(theme.textPrimary)
            if let hint {
                Text(hint)
                    .font(.system(size: 11))
                    .foregroundStyle(theme.textLight.opacity(0.8))
            }
        }
        .padding(14)
    }

    @ViewBuilder
    private func editorRow(label: String, hint: String, text: Binding<String>) -> some View {
        VStack(alignment: .leading, spacing: 5) {
            Text(label)
                .font(.system(size: 12, weight: .medium))
                .foregroundStyle(theme.textLight)
                .textCase(.uppercase)
                .kerning(0.4)
            TextEditor(text: text)
                .frame(minHeight: 64)
                .font(.system(size: 14))
                .foregroundStyle(theme.textPrimary)
                .scrollContentBackground(.hidden)
            Text(hint)
                .font(.system(size: 11))
                .foregroundStyle(theme.textLight.opacity(0.8))
        }
        .padding(14)
    }

    // MARK: - Save button

    private var saveButton: some View {
        Button { Task { await vm.save() } } label: {
            HStack {
                Spacer()
                if vm.isSaving {
                    ProgressView().tint(.white)
                } else if vm.savedConfirmation {
                    Label("已保存", systemImage: "checkmark.circle.fill").foregroundStyle(.white)
                } else {
                    Text("保存").foregroundStyle(.white).fontWeight(.medium)
                }
                Spacer()
            }
            .font(.system(size: 15))
            .padding(.vertical, 13)
            .background(vm.savedConfirmation ? theme.primaryDeep : theme.primary)
            .clipShape(RoundedRectangle(cornerRadius: 13))
        }
        .disabled(vm.isSaving)
        .animation(.easeInOut(duration: 0.2), value: vm.savedConfirmation)
    }
}

#Preview {
    ProfileView()
}
