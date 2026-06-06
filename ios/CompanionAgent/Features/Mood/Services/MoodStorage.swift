import Foundation

enum MoodStorage {
    private static let key = "companion_agent.mood_entries"

    static func load() -> [MoodEntry] {
        guard let data = UserDefaults.standard.data(forKey: key) else { return [] }
        let decoder = JSONDecoder()
        decoder.dateDecodingStrategy = .iso8601
        return (try? decoder.decode([MoodEntry].self, from: data)) ?? []
    }

    static func save(_ entries: [MoodEntry]) {
        let encoder = JSONEncoder()
        encoder.dateEncodingStrategy = .iso8601
        guard let data = try? encoder.encode(entries) else { return }
        UserDefaults.standard.set(data, forKey: key)
    }

    static func append(_ entry: MoodEntry) {
        var entries = load()
        entries.insert(entry, at: 0)
        save(entries)
    }
}
