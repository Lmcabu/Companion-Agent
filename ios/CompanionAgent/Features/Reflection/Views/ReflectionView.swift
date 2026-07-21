import SwiftUI

struct ReflectionView: View {
    @AppStorage(ThemeOption.storageKey) private var themeRaw = ThemeOption.blush.rawValue
    private var theme: ThemeOption { ThemeOption(rawValue: themeRaw) ?? .blush }

    @State private var selectedJourney: ReflectionJourneyType?

    var body: some View {
        NavigationStack {
            ScrollView {
                VStack(alignment: .leading, spacing: 20) {
                    header
                    journeyCards
                }
                .padding()
            }
            .navigationTitle(Brand.Module.reflect)
            .navigationBarTitleDisplayMode(.large)
            .background(theme.bg.ignoresSafeArea())
            .navigationDestination(item: $selectedJourney) { journey in
                ReflectionSessionView(journey: journey)
            }
        }
    }

    private var header: some View {
        VStack(alignment: .leading, spacing: 6) {
            Text("了解自己是成长的起点。")
                .font(.system(size: 15, design: .serif))
                .foregroundStyle(theme.textMid)
                .italic()
            Text("选择一个方向，慢慢探索。不需要完成，随时可以暂停。")
                .font(.system(size: 13))
                .foregroundStyle(theme.textLight)
        }
    }

    private var journeyCards: some View {
        VStack(spacing: 12) {
            ForEach(ReflectionJourneyType.allCases) { journey in
                Button {
                    selectedJourney = journey
                } label: {
                    JourneyCard(journey: journey, theme: theme)
                }
                .buttonStyle(.plain)
            }
        }
    }
}

private struct JourneyCard: View {
    let journey: ReflectionJourneyType
    let theme: ThemeOption

    var body: some View {
        HStack(spacing: 14) {
            Image(systemName: journey.icon)
                .font(.system(size: 20))
                .foregroundStyle(theme.primary)
                .frame(width: 36, height: 36)
                .background(theme.primaryFaint)
                .clipShape(RoundedRectangle(cornerRadius: 10))

            VStack(alignment: .leading, spacing: 3) {
                Text(journey.displayName)
                    .font(.system(size: 15, weight: .medium, design: .serif))
                    .foregroundStyle(theme.textPrimary)
                Text(journey.description)
                    .font(.system(size: 12))
                    .foregroundStyle(theme.textLight)
                    .multilineTextAlignment(.leading)
            }
            Spacer()
            Image(systemName: "chevron.right")
                .font(.system(size: 12, weight: .medium))
                .foregroundStyle(theme.textLight)
        }
        .padding(14)
        .background(theme.cardBg)
        .clipShape(RoundedRectangle(cornerRadius: 14))
        .overlay(RoundedRectangle(cornerRadius: 14).stroke(theme.border, lineWidth: 1))
    }
}

#Preview {
    ReflectionView()
}
