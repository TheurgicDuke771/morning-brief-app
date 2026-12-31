// Generated from spec/constants.yaml by `mb codegen`. Do not edit.

public enum SpecConstants {
    public enum Issue {
        public static let readingMinutes: Int = 20
        public static let wordsPerMinute: Int = 230
        public static let fullArticles: Int = 4
        public static let longWords: Int = 2300
        public static let openingWords: Int = 450
        public static let maxWords: Int = 1800
        public static let savedDays: Int = 10
        public static let imagesPerArticle: Int = 1
        public static let editionBoundary: String = "04:00"
    }

    public enum Reading {
        public static let articleFontOptions: [String] = ["paper", "system"]
        public static let articleFontDefault: String = "paper"
    }

    public enum Retention {
        public static let optionsDays: [Int?] = [7, 30, 90, nil]
        public static let defaultDays: Int = 30
    }

    public enum Dedup {
        public static let sameStoryWindowHours: Int = 36
    }

    public enum Random {
        public static let algorithm: String = "splitmix64"
        public static let seed: String = "issue_date_yyyymmdd"
    }

    public static let sortTieBreak: [String] = ["score_desc", "published_desc", "id_asc"]
    public static let topics: [String] = ["world", "regional", "politics", "business", "tech", "science", "health", "culture", "sport"]
    public static let junkPatterns: [String] = ["deals", "coupons", "promo codes", "sponsored", "puzzles", "horoscopes"]
}
