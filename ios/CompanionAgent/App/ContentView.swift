import SwiftUI

struct ContentView: View {
    var body: some View {
        TabView {
            ChatView()
                .tabItem {
                    Label("聊天", systemImage: "bubble.left.and.bubble.right")
                }

            MoodView()
                .tabItem {
                    Label("心情", systemImage: "heart.text.square")
                }

            ProfileView()
                .tabItem {
                    Label("档案", systemImage: "person.circle")
                }

            SettingsView()
                .tabItem {
                    Label("设置", systemImage: "gearshape")
                }
        }
    }
}

#Preview {
    ContentView()
}
