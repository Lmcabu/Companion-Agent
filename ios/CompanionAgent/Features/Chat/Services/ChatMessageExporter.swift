import Foundation

enum ChatMessageExporter {
    struct Options {
        var companionName: String = "Sky"
        var userLabel: String = "你"
        var userID: String = ""
    }

    static func exportableMessages(from messages: [Message]) -> [Message] {
        messages
            .filter { $0.role != .typing }
            .sorted { $0.timestamp < $1.timestamp }
    }

    static func makePlainText(messages: [Message], options: Options = Options()) -> String {
        let exportable = exportableMessages(from: messages)
        let formatter = exportDateFormatter

        var lines = [
            "Companion Agent — 聊天记录",
            "导出时间：\(formatter.string(from: Date()))",
            "消息数量：\(exportable.count)",
            "",
        ]

        for message in exportable {
            let speaker = message.role == .user ? options.userLabel : options.companionName
            let time = formatter.string(from: message.timestamp)
            var line = "[\(time)] \(speaker): \(message.text)"
            if message.role == .assistant, let mode = message.mode, !mode.isEmpty {
                line += " [\(mode)]"
            }
            lines.append(line)
        }

        return lines.joined(separator: "\n")
    }

    static func makeJSON(messages: [Message], options: Options = Options()) throws -> Data {
        struct ExportRecord: Encodable {
            let id: UUID
            let role: String
            let content: String
            let mode: String?
            let createdAt: Date

            enum CodingKeys: String, CodingKey {
                case id, role, content, mode
                case createdAt = "created_at"
            }
        }

        struct ExportPayload: Encodable {
            let exportedAt: Date
            let userID: String
            let messageCount: Int
            let messages: [ExportRecord]

            enum CodingKeys: String, CodingKey {
                case exportedAt = "exported_at"
                case userID = "user_id"
                case messageCount = "message_count"
                case messages
            }
        }

        let exportable = exportableMessages(from: messages)
        let payload = ExportPayload(
            exportedAt: Date(),
            userID: options.userID,
            messageCount: exportable.count,
            messages: exportable.map {
                ExportRecord(
                    id: $0.id,
                    role: $0.role.rawValue,
                    content: $0.text,
                    mode: $0.mode,
                    createdAt: $0.timestamp
                )
            }
        )

        let encoder = JSONEncoder()
        encoder.outputFormatting = [.prettyPrinted, .sortedKeys]
        encoder.dateEncodingStrategy = .iso8601
        return try encoder.encode(payload)
    }

    static func makeExportFiles(
        messages: [Message],
        options: Options = Options()
    ) throws -> [URL] {
        let exportable = exportableMessages(from: messages)
        guard !exportable.isEmpty else {
            throw ChatExportError.noMessages
        }

        let stamp = fileStampFormatter.string(from: Date())
        let textURL = try writeTemporaryFile(
            named: "chat-export-\(stamp).txt",
            content: makePlainText(messages: messages, options: options)
        )
        let jsonURL = try writeTemporaryFile(
            named: "chat-export-\(stamp).json",
            data: makeJSON(messages: messages, options: options)
        )
        return [textURL, jsonURL]
    }

    static func writeTemporaryFile(named filename: String, content: String) throws -> URL {
        let url = FileManager.default.temporaryDirectory.appendingPathComponent(filename)
        try content.write(to: url, atomically: true, encoding: .utf8)
        return url
    }

    static func writeTemporaryFile(named filename: String, data: Data) throws -> URL {
        let url = FileManager.default.temporaryDirectory.appendingPathComponent(filename)
        try data.write(to: url, options: .atomic)
        return url
    }

    private static let exportDateFormatter: DateFormatter = {
        let formatter = DateFormatter()
        formatter.locale = Locale(identifier: "zh_CN")
        formatter.dateFormat = "yyyy-MM-dd HH:mm"
        return formatter
    }()

    private static let fileStampFormatter: DateFormatter = {
        let formatter = DateFormatter()
        formatter.locale = Locale(identifier: "en_US_POSIX")
        formatter.dateFormat = "yyyyMMdd-HHmmss"
        return formatter
    }()
}

enum ChatExportError: LocalizedError {
    case noMessages

    var errorDescription: String? {
        switch self {
        case .noMessages:
            return "没有可导出的聊天记录"
        }
    }
}
