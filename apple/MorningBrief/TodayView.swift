import SwiftUI

/// Today's issue. Only the masthead's name for now.
struct TodayView: View {
    var body: some View {
        Text(verbatim: "Morning Brief")
            .font(.system(.largeTitle, design: .serif, weight: .bold))
            .accessibilityAddTraits(.isHeader)
            .frame(maxWidth: .infinity, maxHeight: .infinity)
    }
}

#Preview {
    TodayView()
}
