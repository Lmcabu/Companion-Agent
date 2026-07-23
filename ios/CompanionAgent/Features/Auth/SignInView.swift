import AuthenticationServices
import SwiftUI

struct SignInView: View {
    let onSignedIn: () -> Void

    @State private var isLoading = false
    @State private var errorMessage: String?

    var body: some View {
        ZStack {
            Color(hex: 0xF5F0EF).ignoresSafeArea()

            VStack(spacing: 0) {
                Spacer()

                // Logo + wordmark
                VStack(spacing: 20) {
                    Image("BellisLogo")
                        .resizable()
                        .scaledToFit()
                        .frame(width: 110, height: 110)
                        .clipShape(Circle())
                        .shadow(color: Color(hex: 0x8C5F6B).opacity(0.12), radius: 16, x: 0, y: 6)

                    VStack(spacing: 6) {
                        Text(Brand.name)
                            .font(.system(size: 38, weight: .light, design: .serif))
                            .foregroundStyle(Color(hex: 0x8C5F6B))
                        Text(Brand.tagline)
                            .font(.system(size: 14, design: .serif))
                            .foregroundStyle(Color(hex: 0xB08090))
                            .italic()
                            .multilineTextAlignment(.center)
                            .padding(.horizontal, 48)
                    }
                }

                Spacer()

                // Sign-in area
                VStack(spacing: 16) {
                    SignInWithAppleButton(.signIn) { request in
                        request.requestedScopes = [.fullName, .email]
                    } onCompletion: { result in
                        handle(result)
                    }
                    .signInWithAppleButtonStyle(.black)
                    .frame(height: 50)
                    .cornerRadius(14)

                    if isLoading {
                        ProgressView()
                            .tint(Color(hex: 0x8C5F6B))
                            .padding(.top, 4)
                    }

                    if let error = errorMessage {
                        Text(error)
                            .font(.caption)
                            .foregroundStyle(.red)
                            .multilineTextAlignment(.center)
                    }

                    Text("登录即代表你同意 Bellis 在本设备上保存你的对话和记忆。")
                        .font(.system(size: 11))
                        .foregroundStyle(Color(hex: 0xB08090).opacity(0.7))
                        .multilineTextAlignment(.center)
                        .padding(.top, 4)
                }
                .padding(.horizontal, 32)
                .padding(.bottom, 52)
            }
        }
    }

    // MARK: - Handlers

    private func handle(_ result: Result<ASAuthorization, Error>) {
        switch result {
        case .success(let auth):
            guard
                let credential = auth.credential as? ASAuthorizationAppleIDCredential,
                let tokenData = credential.identityToken,
                let identityToken = String(data: tokenData, encoding: .utf8)
            else {
                errorMessage = "验证失败，请重试。"
                return
            }
            let components = [
                credential.fullName?.givenName,
                credential.fullName?.familyName,
            ]
            let fullName = components.compactMap { $0 }.joined(separator: " ")
            isLoading = true
            errorMessage = nil
            Task { await signInWithBackend(identityToken: identityToken, fullName: fullName.isEmpty ? nil : fullName) }

        case .failure(let error):
            let nsError = error as NSError
            // Code 1001 = user cancelled — not an error worth showing
            if nsError.code != ASAuthorizationError.canceled.rawValue {
                errorMessage = "登录失败，请重试。"
            }
        }
    }

    private func signInWithBackend(identityToken: String, fullName: String?) async {
        struct Body: Encodable {
            let identity_token: String
            let full_name: String?
        }
        struct Response: Decodable {
            let user_id: String
            let session_token: String
            let is_new_user: Bool
        }
        do {
            let resp: Response = try await APIClient().post(
                "/auth/apple",
                body: Body(identity_token: identityToken, full_name: fullName),
                as: Response.self
            )
            KeychainSession.save(token: resp.session_token, userID: resp.user_id)
            await MainActor.run {
                isLoading = false
                onSignedIn()
            }
        } catch {
            await MainActor.run {
                isLoading = false
                errorMessage = "登录失败，请重试。"
            }
        }
    }
}
