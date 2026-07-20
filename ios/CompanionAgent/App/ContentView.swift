import SwiftUI

struct ContentView: View {
    @AppStorage(ThemeOption.storageKey) private var themeRaw = ThemeOption.blush.rawValue
    private var theme: ThemeOption { ThemeOption(rawValue: themeRaw) ?? .blush }

    var body: some View {
        TabView {
            ChatView()
                .tabItem {
                    Label("陪伴", systemImage: "bubble.left.and.heart.fill")
                }

            MoodJournalView()
                .tabItem {
                    Label("日记", systemImage: "heart.text.square")
                }

            ReflectionView()
                .tabItem {
                    Label("探索", systemImage: "sparkles")
                }

            PlanwiseView()
                .tabItem {
                    Label("导航", systemImage: "map")
                }
        }
        .tint(theme.primary)
    }
}

#Preview {
    ContentView()
}
