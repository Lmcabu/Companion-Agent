import SwiftUI

// MARK: - Theme option

enum ThemeOption: String, CaseIterable {
    case blush, sage, ink

    static let storageKey = "app_theme"

    var displayName: String {
        switch self {
        case .blush: return "雾粉"
        case .sage:  return "鼠尾草"
        case .ink:   return "深夜墨"
        }
    }

    // MARK: Colors

    var bg: Color {
        switch self {
        case .blush: return Color(hex: 0xF5F0EF)
        case .sage:  return Color(hex: 0xF4F8F6)
        case .ink:   return Color(hex: 0x16141A)
        }
    }

    var inputBarBg: Color {
        switch self {
        case .blush: return Color(hex: 0xEDE6E4)
        case .sage:  return Color(hex: 0xEBF0EE)
        case .ink:   return Color(hex: 0x110F16)
        }
    }

    var petalColor: Color {
        switch self {
        case .blush: return Color(hex: 0xF0B8C4)
        case .sage:  return Color(hex: 0xB8D4CC)
        case .ink:   return Color(hex: 0x4A4465)
        }
    }

    var cardBg: Color {
        switch self {
        case .blush, .sage: return .white
        case .ink:          return Color(hex: 0x22202B)
        }
    }

    var primary: Color {
        switch self {
        case .blush: return Color(hex: 0xE8A4B0)
        case .sage:  return Color(hex: 0x7BB5A0)
        case .ink:   return Color(hex: 0x8B8499)
        }
    }

    var primaryDeep: Color {
        switch self {
        case .blush: return Color(hex: 0xC97A8A)
        case .sage:  return Color(hex: 0x4A7C6B)
        case .ink:   return Color(hex: 0xC4BFCF)
        }
    }

    var primaryFaint: Color {
        switch self {
        case .blush: return Color(hex: 0xFAF0F2)
        case .sage:  return Color(hex: 0xEAF3EF)
        case .ink:   return Color(hex: 0x201E27)
        }
    }

    var userBubble: Color {
        switch self {
        case .blush: return Color(hex: 0xC97A8A)
        case .sage:  return Color(hex: 0x4A7C6B)
        case .ink:   return Color(hex: 0x4E4862)
        }
    }

    var textPrimary: Color {
        switch self {
        case .blush: return Color(hex: 0x2E2328)
        case .sage:  return Color(hex: 0x2C3D38)
        case .ink:   return Color(hex: 0xEDE9F4)
        }
    }

    var textMid: Color {
        switch self {
        case .blush: return Color(hex: 0x7A6870)
        case .sage:  return Color(hex: 0x627A72)
        case .ink:   return Color(hex: 0xA49DB8)
        }
    }

    var textLight: Color {
        switch self {
        case .blush: return Color(hex: 0xB0A0A5)
        case .sage:  return Color(hex: 0xA0B5AE)
        case .ink:   return Color(hex: 0x6A6480)
        }
    }

    var border: Color {
        switch self {
        case .blush: return Color(hex: 0xC88C9B).opacity(0.18)
        case .sage:  return Color(hex: 0x4A7C6B).opacity(0.22)
        case .ink:   return Color(hex: 0xC8C3D7).opacity(0.15)
        }
    }

    var borderMid: Color {
        switch self {
        case .blush: return Color(hex: 0xC88C9B).opacity(0.32)
        case .sage:  return Color(hex: 0x4A7C6B).opacity(0.35)
        case .ink:   return Color(hex: 0xC8C3D7).opacity(0.25)
        }
    }

    // MARK: Dot gradient for picker

    var dotGradient: LinearGradient {
        switch self {
        case .blush:
            return LinearGradient(
                colors: [Color(hex: 0xF4D8D3), Color(hex: 0xE8AFA6)],
                startPoint: .topLeading, endPoint: .bottomTrailing
            )
        case .sage:
            return LinearGradient(
                colors: [Color(hex: 0xC5DED7), Color(hex: 0x4A7C6B)],
                startPoint: .topLeading, endPoint: .bottomTrailing
            )
        case .ink:
            return LinearGradient(
                colors: [Color(hex: 0x3A3646), Color(hex: 0x1A1820)],
                startPoint: .topLeading, endPoint: .bottomTrailing
            )
        }
    }
}

// MARK: - Bubble shape

struct BubbleShape: Shape {
    let isUser: Bool
    let radius: CGFloat

    func path(in rect: CGRect) -> Path {
        let small: CGFloat = 4
        let r = radius
        let tl: CGFloat = isUser ? r     : small
        let tr: CGFloat = isUser ? small : r
        let br: CGFloat = r
        let bl: CGFloat = r
        return UnevenRoundedRectangle(
            topLeadingRadius: tl,
            bottomLeadingRadius: bl,
            bottomTrailingRadius: br,
            topTrailingRadius: tr
        ).path(in: rect)
    }
}

// MARK: - Color hex init

extension Color {
    init(hex: UInt32) {
        let r = Double((hex >> 16) & 0xFF) / 255
        let g = Double((hex >> 8)  & 0xFF) / 255
        let b = Double(hex         & 0xFF) / 255
        self.init(red: r, green: g, blue: b)
    }
}
