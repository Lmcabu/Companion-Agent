import Foundation

enum APIError: LocalizedError {
    case invalidURL
    case invalidResponse
    case serverError(statusCode: Int, message: String)

    var errorDescription: String? {
        switch self {
        case .invalidURL:
            return "无效的 API 地址"
        case .invalidResponse:
            return "服务器响应无效"
        case .serverError(let statusCode, let message):
            return "服务器错误 (\(statusCode)): \(message)"
        }
    }
}

struct APIClient {
    private let session: URLSession
    private let decoder: JSONDecoder
    private let encoder: JSONEncoder

    init(session: URLSession = .shared) {
        self.session = session
        let decoder = JSONDecoder()
        decoder.dateDecodingStrategy = .custom { decoder in
            let container = try decoder.singleValueContainer()
            let raw = try container.decode(String.self)
            let formatter = ISO8601DateFormatter()
            formatter.formatOptions = [.withInternetDateTime, .withFractionalSeconds]
            if let date = formatter.date(from: raw) { return date }
            formatter.formatOptions = [.withInternetDateTime]
            if let date = formatter.date(from: raw) { return date }
            throw DecodingError.dataCorruptedError(
                in: container,
                debugDescription: "Unrecognized date: \(raw)"
            )
        }
        self.decoder = decoder

        let encoder = JSONEncoder()
        encoder.dateEncodingStrategy = .iso8601
        self.encoder = encoder
    }

    func get<T: Decodable>(
        _ path: String,
        query: [String: String] = [:],
        as type: T.Type
    ) async throws -> T {
        try await request(path: path, query: query, method: "GET", body: Optional<String>.none, as: type)
    }

    func post<Body: Encodable, T: Decodable>(
        _ path: String,
        query: [String: String] = [:],
        body: Body,
        as type: T.Type
    ) async throws -> T {
        try await request(path: path, query: query, method: "POST", body: body, as: type)
    }

    func patch<Body: Encodable, T: Decodable>(
        _ path: String,
        query: [String: String] = [:],
        body: Body,
        as type: T.Type
    ) async throws -> T {
        try await request(path: path, query: query, method: "PATCH", body: body, as: type)
    }

    func stream<Body: Encodable>(_ path: String, body: Body) -> AsyncThrowingStream<String, Error> {
        AsyncThrowingStream { continuation in
            Task {
                do {
                    let url = try buildURL(path: path, query: [:])
                    var request = URLRequest(url: url)
                    request.httpMethod = "POST"
                    request.setValue("application/json", forHTTPHeaderField: "Content-Type")
                    request.setValue("text/event-stream", forHTTPHeaderField: "Accept")
                    if let token = KeychainSession.token {
                        request.setValue("Bearer \(token)", forHTTPHeaderField: "Authorization")
                    }
                    request.httpBody = try encoder.encode(body)

                    let (bytes, response) = try await session.bytes(for: request)
                    guard let http = response as? HTTPURLResponse else {
                        throw APIError.invalidResponse
                    }
                    guard (200...299).contains(http.statusCode) else {
                        throw APIError.serverError(statusCode: http.statusCode, message: "stream failed")
                    }

                    for try await line in bytes.lines {
                        if line.hasPrefix("data: ") {
                            continuation.yield(String(line.dropFirst(6)))
                        }
                    }
                    continuation.finish()
                } catch {
                    continuation.finish(throwing: error)
                }
            }
        }
    }

    func delete(_ path: String, query: [String: String] = [:]) async throws {
        let url = try buildURL(path: path, query: query)
        var req = URLRequest(url: url)
        req.httpMethod = "DELETE"
        let (_, response) = try await session.data(for: req)
        guard let http = response as? HTTPURLResponse else { throw APIError.invalidResponse }
        guard (200...299).contains(http.statusCode) else {
            throw APIError.serverError(statusCode: http.statusCode, message: "delete failed")
        }
    }

    private func request<Body: Encodable, T: Decodable>(
        path: String,
        query: [String: String],
        method: String,
        body: Body?,
        as type: T.Type
    ) async throws -> T {
        let url = try buildURL(path: path, query: query)

        var request = URLRequest(url: url)
        request.httpMethod = method
        request.setValue("application/json", forHTTPHeaderField: "Content-Type")
        if let token = KeychainSession.token {
            request.setValue("Bearer \(token)", forHTTPHeaderField: "Authorization")
        }

        if let body {
            request.httpBody = try encoder.encode(body)
        }

        let (data, response) = try await session.data(for: request)
        guard let http = response as? HTTPURLResponse else {
            throw APIError.invalidResponse
        }

        guard (200 ... 299).contains(http.statusCode) else {
            let message = parseErrorMessage(from: data) ?? String(data: data, encoding: .utf8) ?? "Unknown error"
            throw APIError.serverError(statusCode: http.statusCode, message: message)
        }

        return try decoder.decode(type, from: data)
    }

    private func buildURL(path: String, query: [String: String]) throws -> URL {
        let normalizedPath = path.hasPrefix("/") ? path : "/\(path)"
        guard var components = URLComponents(
            url: APIConfig.baseURL.appending(path: normalizedPath),
            resolvingAgainstBaseURL: false
        ) else {
            throw APIError.invalidURL
        }
        if !query.isEmpty {
            components.queryItems = query
                .sorted { $0.key < $1.key }
                .map { URLQueryItem(name: $0.key, value: $0.value) }
        }
        guard let url = components.url else {
            throw APIError.invalidURL
        }
        return url
    }

    private func parseErrorMessage(from data: Data) -> String? {
        struct ErrorBody: Decodable {
            let detail: String?
        }
        return (try? decoder.decode(ErrorBody.self, from: data))?.detail
    }
}
