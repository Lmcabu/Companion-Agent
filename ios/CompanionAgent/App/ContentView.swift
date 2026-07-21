import SwiftUI

struct ContentView: View {
    @AppStorage(ThemeOption.storageKey) private var themeRaw = ThemeOption.blush.rawValue
    private var theme: ThemeOption { ThemeOption(rawValue: themeRaw) ?? .blush }

    var body: some View {
        TabView {
            ChatView()
                .tabItem {
                    Label(Brand.Module.companion, systemImage: "bubble.left.and.heart.fill")
                }

            MoodJournalView()
                .tabItem {
                    Label(Brand.Module.journal, systemImage: "heart.text.square")
                }

            ReflectionView()
                .tabItem {
                    Label(Brand.Module.reflect, systemImage: "sparkles")
                }

            PlanwiseView()
                .tabItem {
                    Label(Brand.Module.plan, systemImage: "map")
                }
        }
        .tint(theme.primary)
    }
}

#Preview {
    ContentView()
}
