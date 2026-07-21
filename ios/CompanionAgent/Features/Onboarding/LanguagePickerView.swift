import SwiftUI

struct LanguagePickerView: View {
    @AppStorage("app_language") private var appLanguage = ""
    @AppStorage(ThemeOption.storageKey) private var themeRaw = ThemeOption.blush.rawValue
    private var theme: ThemeOption { ThemeOption(rawValue: themeRaw) ?? .blush }

    var body: some View {
        ZStack {
            theme.bg.ignoresSafeArea()

            VStack(spacing: 0) {
                Spacer()

                VStack(spacing: 8) {
                    Text(Brand.name)
                        .font(.system(size: 36, weight: .light, design: .serif))
                        .foregroundStyle(theme.textPrimary)
                        .kerning(2)
                    Text(Brand.tagline)
                        .font(.system(size: 14, design: .serif))
                        .foregroundStyle(theme.textLight)
                        .italic()
                }

                Spacer()

                VStack(spacing: 12) {
                    languageButton(label: "Continue in English", value: "en")
                    languageButton(label: "以中文继续", value: "zh")
                }
                .padding(.horizontal, 40)
                .padding(.bottom, 60)
            }
        }
    }

    private func languageButton(label: String, value: String) -> some View {
        Button {
            appLanguage = value
        } label: {
            Text(label)
                .font(.system(size: 16))
                .foregroundStyle(theme.primaryDeep)
                .frame(maxWidth: .infinity)
                .padding(.vertical, 15)
                .background(theme.primaryFaint)
                .clipShape(RoundedRectangle(cornerRadius: 14))
                .overlay(RoundedRectangle(cornerRadius: 14).stroke(theme.primary.opacity(0.3), lineWidth: 1))
        }
        .buttonStyle(.plain)
    }
}

#Preview {
    LanguagePickerView()
}
