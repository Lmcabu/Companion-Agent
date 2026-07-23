import SwiftUI

struct CorrectionSheet: View {
    let bubbleText: String
    @Binding var correctionText: String
    let onSubmit: () -> Void

    @Environment(\.dismiss) private var dismiss
    @AppStorage(ThemeOption.storageKey) private var themeRaw = ThemeOption.blush.rawValue
    private var theme: ThemeOption { ThemeOption(rawValue: themeRaw) ?? .blush }

    var body: some View {
        NavigationStack {
            VStack(alignment: .leading, spacing: 20) {
                VStack(alignment: .leading, spacing: 6) {
                    Text("Original response")
                        .font(.caption)
                        .foregroundStyle(theme.textLight)
                    Text(bubbleText)
                        .font(.system(size: 14))
                        .foregroundStyle(theme.textPrimary)
                        .padding(12)
                        .frame(maxWidth: .infinity, alignment: .leading)
                        .background(theme.cardBg)
                        .clipShape(RoundedRectangle(cornerRadius: 12))
                        .overlay(RoundedRectangle(cornerRadius: 12).stroke(theme.border, lineWidth: 1))
                }

                VStack(alignment: .leading, spacing: 6) {
                    Text("What should it have said?")
                        .font(.caption)
                        .foregroundStyle(theme.textLight)
                    TextField("Better response…", text: $correctionText, axis: .vertical)
                        .lineLimit(3...8)
                        .font(.system(size: 14))
                        .foregroundStyle(theme.textPrimary)
                        .padding(12)
                        .background(theme.cardBg)
                        .clipShape(RoundedRectangle(cornerRadius: 12))
                        .overlay(RoundedRectangle(cornerRadius: 12).stroke(theme.borderMid, lineWidth: 1))
                }

                Button {
                    onSubmit()
                    dismiss()
                } label: {
                    Text("Submit correction")
                        .font(.system(size: 15, weight: .medium))
                        .foregroundStyle(.white)
                        .frame(maxWidth: .infinity)
                        .padding(.vertical, 13)
                        .background(correctionText.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty
                            ? theme.primary.opacity(0.4)
                            : theme.primary)
                        .clipShape(RoundedRectangle(cornerRadius: 14))
                }
                .disabled(correctionText.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty)

                Spacer()
            }
            .padding(20)
            .background(theme.bg.ignoresSafeArea())
            .navigationTitle("Improve this response")
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .cancellationAction) {
                    Button("Cancel") { dismiss() }
                        .foregroundStyle(theme.primary)
                }
            }
        }
        .presentationDragIndicator(.visible)
        .presentationDetents([.medium, .large])
    }
}
