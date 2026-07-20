import SwiftUI

struct ReflectionSummaryView: View {
    let hypothesis: ReflectionHypothesis
    let theme: ThemeOption
    let onConfirm: () -> Void
    let onPartlyConfirm: () -> Void
    let onReject: () -> Void

    var body: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 20) {
                header
                statementCard
                if !hypothesis.evidence.isEmpty { evidenceCard }
                if !hypothesis.counterEvidence.isEmpty { counterCard }
                if !hypothesis.alternativeExplanations.isEmpty { alternativeCard }
                confidenceNote
                responseButtons
            }
            .padding(16)
        }
        .background(theme.bg.ignoresSafeArea())
    }

    private var header: some View {
        VStack(alignment: .leading, spacing: 4) {
            Text("一个暂时的想法")
                .font(.system(size: 11, weight: .medium))
                .foregroundStyle(theme.textLight)
                .textCase(.uppercase)
                .kerning(1)
            Text("这只是一个可能性，不是结论。你可以接受、部分接受，或否认它。")
                .font(.system(size: 13))
                .foregroundStyle(theme.textMid)
        }
    }

    private var statementCard: some View {
        VStack(alignment: .leading, spacing: 8) {
            label("可能的模式")
            Text(hypothesis.statement)
                .font(.system(size: 16, design: .serif))
                .foregroundStyle(theme.textPrimary)
                .fixedSize(horizontal: false, vertical: true)
        }
        .padding(14)
        .frame(maxWidth: .infinity, alignment: .leading)
        .background(theme.primaryFaint)
        .clipShape(RoundedRectangle(cornerRadius: 14))
    }

    private var evidenceCard: some View {
        evidenceSection("支持这个想法的", items: hypothesis.evidence, color: theme.primary)
    }

    private var counterCard: some View {
        evidenceSection("挑战这个想法的", items: hypothesis.counterEvidence, color: theme.textMid)
    }

    private var alternativeCard: some View {
        evidenceSection("另一种可能的解释", items: hypothesis.alternativeExplanations, color: theme.textLight)
    }

    private func evidenceSection(_ title: String, items: [String], color: Color) -> some View {
        VStack(alignment: .leading, spacing: 8) {
            label(title)
            ForEach(items, id: \.self) { item in
                HStack(alignment: .top, spacing: 8) {
                    Circle().fill(color).frame(width: 5, height: 5).padding(.top, 6)
                    Text(item)
                        .font(.system(size: 14))
                        .foregroundStyle(theme.textPrimary)
                        .fixedSize(horizontal: false, vertical: true)
                }
            }
        }
        .padding(14)
        .frame(maxWidth: .infinity, alignment: .leading)
        .background(theme.cardBg)
        .clipShape(RoundedRectangle(cornerRadius: 14))
        .overlay(RoundedRectangle(cornerRadius: 14).stroke(theme.border, lineWidth: 1))
    }

    private var confidenceNote: some View {
        HStack(spacing: 6) {
            Image(systemName: "info.circle")
                .font(.system(size: 12))
            Text("置信度：\(confidenceLabel) · 这是基于对话的初步观察，不是事实。")
                .font(.system(size: 12))
        }
        .foregroundStyle(theme.textLight)
    }

    private var confidenceLabel: String {
        switch hypothesis.confidence {
        case "low":    return "较低"
        case "high":   return "较高"
        default:       return "中等"
        }
    }

    private var responseButtons: some View {
        VStack(spacing: 10) {
            Button(action: onConfirm) {
                Text("这说得通，保存这个洞察")
                    .frame(maxWidth: .infinity)
                    .font(.system(size: 15, weight: .medium))
                    .foregroundStyle(.white)
                    .padding(.vertical, 13)
                    .background(theme.primary)
                    .clipShape(RoundedRectangle(cornerRadius: 13))
            }

            Button(action: onPartlyConfirm) {
                Text("部分说得通")
                    .frame(maxWidth: .infinity)
                    .font(.system(size: 15))
                    .foregroundStyle(theme.primaryDeep)
                    .padding(.vertical, 13)
                    .background(theme.primaryFaint)
                    .clipShape(RoundedRectangle(cornerRadius: 13))
            }

            Button(action: onReject) {
                Text("不太对，继续探索")
                    .frame(maxWidth: .infinity)
                    .font(.system(size: 15))
                    .foregroundStyle(theme.textMid)
                    .padding(.vertical, 13)
                    .background(theme.cardBg)
                    .clipShape(RoundedRectangle(cornerRadius: 13))
                    .overlay(RoundedRectangle(cornerRadius: 13).stroke(theme.border, lineWidth: 1))
            }
        }
        .padding(.top, 4)
    }

    private func label(_ text: String) -> some View {
        Text(text)
            .font(.system(size: 10, weight: .medium))
            .foregroundStyle(theme.textLight)
            .textCase(.uppercase)
            .kerning(1)
    }
}
