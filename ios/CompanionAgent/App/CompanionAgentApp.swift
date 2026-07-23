import SwiftUI

@main
struct CompanionAgentApp: App {
    @AppStorage("app_language") private var appLanguage = ""
    @State private var isSignedIn = KeychainSession.isSignedIn

    var body: some Scene {
        WindowGroup {
            if !isSignedIn {
                SignInView {
                    isSignedIn = true
                }
            } else if appLanguage.isEmpty {
                LanguagePickerView()
            } else {
                ContentView()
            }
        }
    }
}
