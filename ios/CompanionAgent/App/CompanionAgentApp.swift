import SwiftUI

@main
struct CompanionAgentApp: App {
    @AppStorage("app_language") private var appLanguage = ""

    var body: some Scene {
        WindowGroup {
            if appLanguage.isEmpty {
                LanguagePickerView()
            } else {
                ContentView()
            }
        }
    }
}
